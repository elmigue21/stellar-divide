"""Sculpts smooth, textured models from distance fields and writes .glb files.

Every part is a function giving the distance to its surface. It is meshed finely, simplified and
unwrapped (tools/simplify_unwrap.gd), and then each texel looks the full detail up again to get its
normal, creases, edges and painted colour.

Needs numpy, scipy, torch, numba, Pillow and Godot (path in the GODOT variable, or "godot" on the PATH).
Axes and units are the same as in meshkit.
"""
import io
import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numba
import numpy as np
import torch
from PIL import Image
from scipy.ndimage import distance_transform_edt

from .meshkit import BUILDERS, rotation

UNWRAP = Path(__file__).resolve().parent.parent / "simplify_unwrap.gd"
SIZE = 1024
SMOOTHING = int(os.environ.get("SCULPT_SAMPLES", 2))  # texels are baked at this many times the size


def T(*v):
    return torch.tensor(v, dtype=torch.float32)


def sculpture(fn):
    """Registers a function that sculpts the model of the same name."""
    BUILDERS[fn.__name__] = fn, None
    return fn


# --- distance functions -------------------------------------------------------------------------

def length(v):
    return torch.linalg.norm(v, dim=-1)


def smin(a, b, k):
    return torch.minimum(a, b) - (k - (a - b).abs()).clamp(min=0) ** 2 / (4 * k)


def smax(a, b, k):
    return -smin(-a, -b, k)


def step(lo, hi, x):
    t = ((x - lo) / (hi - lo)).clamp(0, 1)
    return t * t * (3 - 2 * t)


def leaf(q, long, wide, thick=0.008, curl=0.0, cup=0.0, tip=0.75):
    """A pointed leaf or petal growing along +y from the origin, facing +x."""
    t = (q[:, 1] / long).clamp(0, 1)
    half = wide * (3.1416 * t ** tip).sin().clamp(min=0) ** 0.8 + 0.12 * wide * (1 - t)
    sheet = (q[:, 0] - curl * q[:, 1] ** 2 - cup * q[:, 2] ** 2).abs() - thick * (1.15 - t)
    return smax(smax(sheet, q[:, 2].abs() - half, 0.006), smax(-q[:, 1], q[:, 1] - long, 0.004), 0.004) * 0.75


def cape(p, top, low, wide, back, wrap=0.1, folds=11.0, deep=0.018, hem=None):
    """A sheet of cloth hanging behind (or, turned round, in front). wide and back give the half width
    and the x position at the top and the bottom."""
    t = ((top - p[:, 1]) / (top - low)).clamp(0, 1)
    half = wide[0] + (wide[1] - wide[0]) * t
    u = p[:, 2] / half
    x = back[0] + (back[1] - back[0]) * t ** 1.3 + wrap * u ** 2 + deep * (0.25 + t) * torch.sin(u * folds + 1.6 * torch.sin(u * 3 + 1))
    end = low + (hem(u) if hem else 0) - p[:, 1]
    return smax((p[:, 0] - x).abs() * 0.7 - 0.0095, smax(p[:, 2].abs() - half, smax(p[:, 1] - top, end, 0.005), 0.005), 0.006) * 0.8


def drape(top, low, wide, back, wrap=0.1, folds=11.0, deep=0.018, hem=None, front=False, rows=8, cols=12):
    """A cape as a loose part: its shape, how freely each point swings, where it hangs from, and an even mesh that
    bends well. front hangs it before the body instead of behind."""
    flip = T(-1 if front else 1, 1, 1)

    def across(p):
        return p[:, 2] / (wide[0] + (wide[1] - wide[0]) * ((top - p[:, 1]) / (top - low)).clamp(0, 1))

    def sway(p):
        u = across(p).clamp(-1, 1)
        end = low + (hem(u) if hem else 0)
        return u / 2 + 0.5, ((top - 0.006 - p[:, 1]) / (top - 0.006 - end)).clamp(0, 1)

    def sheet():
        down, u = (v.reshape(-1) for v in torch.meshgrid(torch.linspace(0, 1, rows + 1), torch.linspace(-1, 1, cols + 1), indexing="ij"))
        y = top - 0.004 + (low + (hem(u) if hem else 0) + 0.004 - top) * down
        t = ((top - y) / (top - low)).clamp(0, 1)
        half = wide[0] + (wide[1] - wide[0]) * t
        x = back[0] + (back[1] - back[0]) * t ** 1.3 + wrap * u ** 2 + deep * (0.25 + t) * torch.sin(u * folds + 1.6 * torch.sin(u * 3 + 1))
        verts = torch.cat([torch.stack([x + side, y, u * half], 1) for side in (0.0125, -0.0125)]) * flip
        n, w = (rows + 1) * (cols + 1), cols + 1
        quads = []
        for r in range(rows):
            for k in range(cols):
                a = r * w + k
                quads += [(a, a + 1, a + w + 1, a + w), (n + a, n + a + w, n + a + w + 1, n + a + 1)]
        rim = [k for k in range(w)] + [r * w + cols for r in range(1, rows + 1)] + [rows * w + k for k in range(cols - 1, -1, -1)] + [r * w for r in range(rows - 1, 0, -1)]
        quads += [(b, a, n + a, n + b) for a, b in zip(rim, rim[1:] + rim[:1])]
        faces = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))], np.int32)
        verts = verts.numpy().astype(np.float32)
        a, b, c = (verts[faces[:, k]] for k in range(3))
        return verts, faces if (np.cross(a, b) * c).sum() > 0 else faces[:, ::-1].copy()
    return SimpleNamespace(shape=lambda p: cape(p * flip, top, low, wide, back, wrap, folds, deep, hem), sway=sway, sheet=sheet,
                           pivot=(back[0] * (-1 if front else 1), top - 0.006, 0))


def hanging(a, b, side=(0, 0, 1), wide=0.2):
    """How freely points swing on something that hangs from a and ends at b: across from 0 to 1, and along from 0 to 1."""
    a, way, side = T(*a), T(*b) - T(*a), T(*side)
    return lambda p: (((p - a) @ side / wide + 0.5).clamp(0, 1), ((p - a) @ way / (way @ way)).clamp(0, 1))


def veins(q, long, spread=26):
    """The midrib and side veins of a leaf, 0 to 1."""
    side = torch.sin((q[:, 1] - 0.9 * q[:, 2].abs()) / long * spread * 3.1416)
    return torch.maximum(bump(q[:, 2], 0.0045), step(0.90, 1.0, side) * 0.7)


def bump(x, width):
    """1 where x is 0, fading out over the width."""
    return torch.exp(-(x / width) ** 2)


def ellipsoid(p, centre, radii):
    q, r = p - T(*centre), T(*radii)
    a, b = length(q / r), length(q / (r * r))
    return a * (a - 1) / b.clamp(min=1e-6)


def rbox(p, centre, half, radius):
    q = (p - T(*centre)).abs() - T(*half) + radius
    return length(q.clamp(min=0)) + q.amax(-1).clamp(max=0) - radius


def cylinder(p, centre, axis, radius, half, bevel=0.01):
    q = p - T(*centre)
    axis = T(*axis) / length(T(*axis))
    along = q @ axis
    out = length(q - along[:, None] * axis)
    return smax(out - radius, along.abs() - half, bevel)


def turned(p, centre, rx=0.0, ry=0.0, rz=0.0):
    """Points in the frame of something placed at centre and rotated."""
    return (p - T(*centre)) @ torch.tensor(rotation(rx, ry, rz), dtype=torch.float32)


def along(a, b, front=(1, 0, 0)):
    """Gives a function to the frame of a limb: origin halfway, y from b up to a, x towards front."""
    a, b = T(*a), T(*b)
    y = (a - b) / length(a - b)
    x = T(*front) - y * (T(*front) @ y)
    x = x / length(x)
    axes = torch.stack([x, y, torch.linalg.cross(x, y)], 1)
    return lambda p: (p - (a + b) / 2) @ axes


def block(q, half, cut=0.02, taper=(0, 0), shear=0.0, bevel=0.003):
    """Angular armour: a box with its edges cut off. Taper narrows x and z per unit of height,
    shear leans x."""
    x, y, z = (q[:, 0] - shear * q[:, 1]).abs() + taper[0] * q[:, 1], q[:, 1].abs(), q[:, 2].abs() + taper[1] * q[:, 1]
    hx, hy, hz = half
    faces = [x - hx, y - hy, z - hz, (x + z - hx - hz + cut) * 0.7071, (y + z - hy - hz + cut) * 0.7071,
             (x + y - hx - hy + cut) * 0.7071]
    out = faces[0]
    for face in faces[1:]:
        out = smax(out, face, bevel)
    return out


def scatter(*v):
    """A random number from 0 to 1 for each whole-number cell."""
    total = sum(x * k for x, k in zip(v, (12.9898, 78.233, 37.719)))
    return (torch.sin(total) * 4375.8545) % 1.0


def panels(q, half, size, seed=0.0, uneven=False):
    """Splits the faces of a block into riveted plates. Gives the seams, a random number per plate and the rivets."""
    near = (q.abs() / T(*half)).argmax(1)
    u = torch.where(near == 0, q[:, 2], q[:, 0])
    v = torch.where(near == 1, q[:, 2], q[:, 1])
    if uneven:  # plates of all heights, some running the whole width
        v = v + 0.42 * size * torch.sin(v / size * 2.3 + seed + near)
    row = torch.floor(v / size + 0.5)
    wide = size * (1.2 + 1.3 * scatter(row, near + seed)) * (1 + uneven * 2.5 * (scatter(row + 3, near + seed) > 0.45))
    slide = u / wide + scatter(row + 7, near + seed)
    column = torch.floor(slide)
    du = (0.5 - (slide - column - 0.5).abs()) * wide
    dv = (0.5 - (v / size + 0.5 - row - 0.5).abs()) * size
    chance = scatter(row, column, near + seed)
    seam = bump(torch.minimum(du, dv), 0.0032)
    rivet = step(0.0062, 0.0042, length(torch.stack([du - 0.013, dv - 0.013], 1))) * (chance > 0.45)
    return seam, chance, rivet


def mirrored(f):
    flip = T(1, 1, -1)
    return lambda p: f(p * flip)


@numba.njit(parallel=True, fastmath=True, cache=True)
def _tubes(p, seg, k):
    n = len(p)
    out = np.empty(n, np.float32)
    grain = np.empty((n, 3), np.float32)
    for i in numba.prange(n):
        total = 1e9
        best = 1e9
        for j in range(len(seg)):
            s = seg[j]
            dx, dy, dz = s[4] - s[0], s[5] - s[1], s[6] - s[2]
            x, y, z = p[i, 0] - s[0], p[i, 1] - s[1], p[i, 2] - s[2]
            ll = dx * dx + dy * dy + dz * dz
            t = min(1.0, max(0.0, (x * dx + y * dy + z * dz) / ll))
            x -= t * dx
            y -= t * dy
            z -= t * dz
            d = np.sqrt(x * x + y * y + z * z) - (s[3] + t * (s[7] - s[3]))
            h = max(0.0, k - abs(total - d))
            total = min(total, d) - h * h / (4 * k)
            if d < best:
                best = d
                grain[i, 0] = x + s[9]
                grain[i, 1] = y + (s[8] + t * np.sqrt(ll)) * 0.09
                grain[i, 2] = z
        out[i] = total
    return out, grain


def tubes(paths, k=0.01):
    """Smoothly joined tapering tubes; each path is a list of (x, y, z, radius).
    With grain=True also gives coordinates stretched along the tubes, for bark and fur."""
    seg = []
    for n, path in enumerate(paths):
        run = 0.0
        for a, b in zip(path, path[1:]):
            seg.append([*a, *b, run, n * 3.7])
            run += float(np.linalg.norm(np.subtract(b[:3], a[:3])))
    seg = np.array(seg, np.float32)

    def f(p, grain=False):
        d, g = _tubes(p.contiguous().numpy(), seg, k)
        return (torch.from_numpy(d), torch.from_numpy(g)) if grain else torch.from_numpy(d)
    return f


def spline(points, steps=4):
    """Catmull-Rom curve through points of any dimension."""
    pts = np.array([points[0], *points, points[-1]], float)
    out = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(v) for v in out + [pts[-2]]]


@numba.njit(parallel=True, cache=True)
def _noise(p):
    out = np.empty(len(p), np.float32)
    for i in numba.prange(len(p)):
        bx, by, bz = np.floor(p[i, 0]), np.floor(p[i, 1]), np.floor(p[i, 2])
        fx, fy, fz = p[i, 0] - bx, p[i, 1] - by, p[i, 2] - bz
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        fz = fz * fz * (3 - 2 * fz)
        v = 0.0
        for c in range(8):
            a, b, d = c & 1, c >> 1 & 1, c >> 2
            h = (np.int64(bx) + a) * 374761393 + (np.int64(by) + b) * 668265263 + (np.int64(bz) + d) * 1274126177
            h &= 0xffffffff
            h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
            h = (h ^ (h >> 16)) & 0xffff
            v += h / 65535 * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if d else 1 - fz)
        out[i] = v
    return out


def noise(p, scale, octaves=1):
    """Smooth noise from 0 to 1, with features about 1/scale in size."""
    total = 0
    for o in range(octaves):
        total = total + torch.from_numpy(_noise((p * scale * 2 ** o + 17.3 * o).contiguous().numpy())) * 0.5 ** o
    return total / (2 - 0.5 ** (octaves - 1))


@numba.njit(parallel=True, cache=True)
def _cells(p):
    out = np.empty((len(p), 3), np.float32)
    for i in numba.prange(len(p)):
        bx, by, bz = np.floor(p[i, 0]), np.floor(p[i, 1]), np.floor(p[i, 2])
        first, second, name = 9.0, 9.0, 0.0
        for k in range(27):
            cx, cy, cz = bx + k % 3 - 1, by + k // 3 % 3 - 1, bz + k // 9 - 1
            h = np.int64(cx) * 374761393 + np.int64(cy) * 668265263 + np.int64(cz) * 1274126177
            h = (((h & 0xffffffff) ^ ((h & 0xffffffff) >> 13)) * 1103515245) & 0xffffffff
            h ^= h >> 15
            x, y, z = cx + (h & 1023) / 1023 - p[i, 0], cy + (h >> 10 & 1023) / 1023 - p[i, 1], cz + (h >> 20 & 1023) / 1023 - p[i, 2]
            d = np.sqrt(x * x + y * y + z * z)
            if d < first:
                first, second, name = d, first, (h >> 5 & 1023) / 1023
            elif d < second:
                second = d
        out[i, 0], out[i, 1], out[i, 2] = first, second, name
    return out


def cells(p, scale):
    """Irregular cells: distance to the middle of the nearest, to the next, and a random number for it."""
    return torch.from_numpy(_cells((p * scale).contiguous().numpy())).unbind(1)


# --- meshing ------------------------------------------------------------------------------------

def gradient(f, p, e):
    k = T([1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1])
    g = sum(k[i] * f(p + e * k[i])[:, None] for i in range(4))
    return g / length(g)[:, None].clamp(min=1e-9)


def _grid(lo, hi, cell):
    axes = [torch.arange(float(a), float(b) + float(cell), float(cell)) for a, b in zip(lo, hi)]
    return torch.stack(torch.meshgrid(*axes, indexing="ij"), -1), [len(a) for a in axes]


def _surface(f, lo, hi, detail):
    """Triangle mesh of f = 0 by surface nets, wound anticlockwise seen from outside."""
    cell = float(max(np.subtract(hi, lo))) / 70
    pts, _ = _grid(lo, hi, cell)
    pts = pts.reshape(-1, 3)
    near = pts[f(pts).abs() < cell * 1.5]
    lo, hi = near.amin(0) - cell, near.amax(0) + cell
    cell = float((hi - lo).max()) / detail
    pts, shape = _grid(lo, hi, cell)
    d = f(pts.reshape(-1, 3)).reshape(shape).numpy()
    inside = d < 0
    corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]

    def cut(a, o):
        return a[tuple(slice(k, s - 1 + k) for k, s in zip(o, a.shape))]
    votes = sum(cut(inside, o).astype(np.int8) for o in corners)
    active = (votes > 0) & (votes < 8)
    total, weight = np.zeros((*active.shape, 3)), np.zeros(active.shape)
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(1 if k == axis else v for k, v in enumerate(a))
            da, db = cut(d, a), cut(d, b)
            cross = (da < 0) != (db < 0)
            t = np.where(cross, da / np.where(cross, da - db, 1), 0)
            at = np.zeros((*active.shape, 3)) + a
            at[..., axis] += t
            total += at * cross[..., None]
            weight += cross
    ids = np.full(active.shape, -1)
    ids[active] = np.arange(active.sum())
    verts = lo.numpy() + (np.argwhere(active) + total[active] / weight[active][:, None]) * cell
    faces = []
    for axis in range(3):
        order = (axis, (axis + 1) % 3, (axis + 2) % 3)
        a, n = inside.transpose(order), ids.transpose(order)
        i, j, k = np.nonzero(a[:-1, 1:-1, 1:-1] != a[1:, 1:-1, 1:-1])
        q = np.stack([n[i, j, k], n[i, j + 1, k], n[i, j + 1, k + 1], n[i, j, k + 1]], 1)
        q = np.where(a[:-1, 1:-1, 1:-1][i, j, k][:, None], q, q[:, ::-1])
        faces += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    p = torch.tensor(verts, dtype=torch.float32)
    for _ in range(3):
        p = p - gradient(f, p, cell * 0.3) * f(p)[:, None].clamp(-cell, cell)
    return p.numpy(), np.concatenate(faces).astype(np.int32)


def _godot(job, meshes, *args):
    with tempfile.TemporaryDirectory() as folder:
        src, dst = Path(folder, "in"), Path(folder, "out")
        with open(src, "wb") as out:
            out.write(struct.pack("<I", len(meshes)))
            for verts, normals, faces, goal in meshes:
                out.write(struct.pack("<I", goal))
                for data, width in (verts, 3), (normals, 3), (faces, 1):
                    data = np.ascontiguousarray(data).reshape(-1, width)
                    out.write(struct.pack("<I", len(data)) + data.tobytes())
        subprocess.run([os.environ.get("GODOT", "godot"), "--headless", "--path", str(UNWRAP.parent.parent), "-s",
                        str(UNWRAP), "--", job, str(src), str(dst), *map(str, args)],
                       check=True, timeout=300, capture_output=True)
        return io.BytesIO(dst.read_bytes())


def _read(src, kind, width):
    data = np.frombuffer(src.read(struct.unpack("<I", src.read(4))[0] * width * 4), kind)
    return data.reshape(-1, width) if width > 1 else data


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)


def _normals(verts, faces):
    """Smooth normals, shared by vertices that lie in the same place."""
    _, same = np.unique(np.round(verts, 5), axis=0, return_inverse=True)
    same = same.reshape(-1)
    a, b, c = (verts[faces[:, k]].astype(float) for k in range(3))
    total = np.zeros((same.max() + 1, 3))
    face = _unit(np.cross(b - a, c - a))
    for k, (o, p, q) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
        angle = np.arccos(np.clip((_unit(p - o) * _unit(q - o)).sum(1), -1, 1))
        np.add.at(total, same[faces[:, k]], face * angle[:, None])
    return _unit(total)[same].astype(np.float32)


def _supple(part, rows=5):
    """Halves the edges that would keep a loose part from bending in at least this many places."""
    verts, faces = part.verts, part.faces
    for _ in range(4):
        free = part.sway(torch.tensor(verts))[1].numpy()
        edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
        edges, which = np.unique(edges, axis=0, return_inverse=True)
        which = which.reshape(3, -1).T
        long = np.abs(free[edges[:, 0]] - free[edges[:, 1]]) > 1.35 / rows
        if not long.any():
            break
        middle = torch.tensor(verts[edges[long]].mean(1))
        for _ in range(2):
            middle = middle - gradient(part.shape, middle, 0.002) * part.shape(middle)[:, None].clamp(-0.01, 0.01)
        new = np.full(len(edges), -1)
        new[long] = len(verts) + np.arange(long.sum())
        verts, out = np.concatenate([verts, middle.numpy()]), []
        for (a, b, c), (ab, bc, ca) in zip(faces.tolist(), new[which].tolist()):
            for _ in range(3):  # turn it until the pattern of halved edges is one of those below
                if ab >= 0 and (ca < 0 or bc >= 0):
                    break
                a, b, c, ab, bc, ca = b, c, a, bc, ca, ab
            if ab < 0:
                out.append((a, b, c))
            elif bc < 0:
                out += [(a, ab, c), (ab, b, c)]
            elif ca < 0:
                out += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
            else:
                out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        faces = np.array(out, np.int32)
    return verts.astype(np.float32), faces


def _split_edges(verts, normals, uv, faces):
    """Triangles on a knife edge, that face away from their smooth normals or have none, get corners and a normal of their own."""
    a, b, c = (verts[faces[:, k]] for k in range(3))
    face = _unit(np.cross(b - a, c - a))
    lost = (np.linalg.norm(normals[faces], axis=2) < 0.5).any(1)
    bad = np.flatnonzero(lost | ((face * normals[faces].sum(1)).sum(1) <= 0))
    old = faces[bad].reshape(-1)
    faces = faces.copy()
    faces[bad] = len(verts) + np.arange(len(old)).reshape(-1, 3)
    own = np.repeat(face[bad], 3, 0).astype(np.float32)
    return np.concatenate([verts, verts[old]]), np.concatenate([normals, own]), np.concatenate([uv, uv[old]]), faces


def _tangents(verts, normals, uvs, faces):
    a, b, c = (verts[faces[:, k]] for k in range(3))
    ua, ub, uc = (uvs[faces[:, k]] for k in range(3))
    (e1, e2), (d1, d2) = (b - a, c - a), (ub - ua, uc - ua)
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    along = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(det)[:, None]
    total, side = np.zeros(verts.shape), np.zeros(len(verts))
    for k in range(3):
        np.add.at(total, faces[:, k], along)
        np.add.at(side, faces[:, k], det)
    total += np.cross(normals, [0.31, 0.47, 0.83]) * 1e-9
    total = _unit(total - normals * (total * normals).sum(1, keepdims=True))
    # The image's v axis points down, so the sign is the other way round.
    return np.c_[total, np.where(side > 0, -1, 1)].astype(np.float32)


@numba.njit(cache=True)
def _raster(uv, faces, size, tri, bary):
    for t in range(len(faces)):
        a, b, c = uv[faces[t, 0]] * size - 0.5, uv[faces[t, 1]] * size - 0.5, uv[faces[t, 2]] * size - 0.5
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        for y in range(max(0, int(min(a[1], b[1], c[1]))), min(size - 1, int(max(a[1], b[1], c[1])) + 1) + 1):
            for x in range(max(0, int(min(a[0], b[0], c[0]))), min(size - 1, int(max(a[0], b[0], c[0])) + 1) + 1):
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / area
                v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / area
                w = 1 - u - v
                if min(u, v, w) >= -1e-4:
                    tri[y, x] = t
                    bary[y, x, 0], bary[y, x, 1], bary[y, x, 2] = u, v, w


# --- models -------------------------------------------------------------------------------------

class Sculpture:
    bounds = (-0.9, -0.15, -0.9), (1.2, 2.2, 0.9)
    scale = 1, 1, 1  # stretches the finished model
    thrift = 1.0  # share of the triangles asked for that the model gets
    small = "Team",  # materials that make do with half the texture size
    reach = 1.0  # scale of the soft shadows; more for buildings

    def __init__(self, name):
        self.name = name
        self.nodes = {"Body": (0, 0, 0)}
        self.parents = {}  # loose node: the rigid node it hangs from
        self.joints = {}  # rigid node that hangs from another: that other node
        self.swings = {}  # loose node: sway(p) for its cards
        self.parts = []
        self.cards = []  # flat pieces (node, material, verts, normals, uvs, faces) with a painted texture
        self.painted = {}  # material: maps for its cards

    def node(self, name, pivot, parent=None):
        """A rigid node. One without any parts comes out empty, to mark a place."""
        self.nodes[name] = pivot
        if parent:
            self.joints[name] = parent

    def hang(self, name, pivot, parent="Body"):
        """Adds a loose node, like Loose_Cape_1, that the game swings. The pivot is where it is attached.
        Its parts need sway(p): how far across (0 to 1) and how free (0 where attached, 1 at the loose end)."""
        self.nodes[name] = pivot
        self.parents[name] = parent

    def part(self, node, material, shape, paint, tris, detail=None, grid=110, density=1.0, sway=None, sheet=None):
        """shape(p) is the distance to the surface, detail(p) the height of fine relief on it, and
        paint(c) sets c.albedo, c.rough, c.metal and c.glow for the texels at c.p. sheet() gives a ready-made mesh."""
        if (node in self.parents) != (sway is not None):
            raise ValueError(f"{self.name}: loose parts, and only those, need sway ({node})")
        self.parts.append(SimpleNamespace(node=node, material=material, shape=shape, paint=paint, tris=tris, sway=sway, sheet=sheet,
                                          detail=detail or (lambda p: 0.0), grid=grid, density=density))

    def save(self, path):
        lo, hi = self.bounds
        for part in self.parts:
            part.verts, part.faces = part.sheet() if part.sheet else _surface(part.shape, lo, hi, part.grid)
            if not len(part.faces):
                raise ValueError(f"{self.name}: part {self.parts.index(part)} has no surface")
        carved = [p for p in self.parts if not p.sheet]
        done = _godot("simplify", [(p.verts, _normals(p.verts, p.faces), p.faces[:, ::-1], round(p.tris * self.thrift)) for p in carved])
        for part in carved:
            faces = _read(done, np.int32, 1).reshape(-1, 3)[:, ::-1]
            faces = faces[self._visible(part, faces)]
            used, faces = np.unique(faces, return_inverse=True)
            part.verts, part.faces = part.verts[used], faces.reshape(-1, 3).astype(np.int32)
            if part.sway and len(part.faces):
                part.verts, part.faces = _supple(part)
        self.parts = [part for part in self.parts if len(part.faces)]  # some may be hidden altogether
        self._measure_space(lo, hi)
        surfaces, maps = {}, {}
        for material in dict.fromkeys(p.material for p in self.parts):
            maps[material] = self._bake(material, [p for p in self.parts if p.material == material], surfaces)
        self._check_clearance()
        maps |= self.painted
        for node, material, *card in self.cards:
            free = np.stack(self.swings[node](torch.tensor(card[0], dtype=torch.float32)), 1).astype(np.float32) if node in self.parents else None
            surfaces.setdefault((node, material), []).append([*card, free])
        # The colours carry most of the detail, so the other maps are half their size.
        maps = {name: {kind: _shrink(pixels, (name in self.small) + (kind != "albedo")) for kind, pixels in slots.items()}
                for name, slots in maps.items()}
        scale = np.array(self.scale, np.float32)
        surfaces = {key: [(v * scale, _unit(n / scale).astype(np.float32), uv, f, free) for v, n, uv, f, free in pieces] for key, pieces in surfaces.items()}
        _write_glb(path, {name: np.multiply(pivot, scale) for name, pivot in self.nodes.items()}, surfaces, maps, self.parents | self.joints)
        print("  %d triangles, %.1f MB" % (sum(len(m[3]) for s in surfaces.values() for m in s), path.stat().st_size / 1e6))

    def _check_clearance(self):
        """Tells how close each loose part's free half hangs to the solid ones, so that it can be moved off them."""
        for node in self.parents:
            verts = torch.tensor(np.concatenate([p.verts for p in self.parts if p.node == node]))
            free = torch.cat([p.sway(torch.tensor(p.verts))[1] for p in self.parts if p.node == node])
            verts = verts[free > 0.4]
            gap = torch.stack([p.shape(verts) for p in self.parts if p.node not in self.parents], 1).amin(1)
            k = int(gap.argmin())
            print("  %s: %.3f clear at %s, %d%% closer than 0.01" % (node, gap[k], [round(v, 2) for v in verts[k].tolist()], 100 * (gap < 0.01).float().mean()))

    def _visible(self, part, faces):
        """Leaves out triangles well inside another part of the same node, or under the ground."""
        def buried(v):
            hidden = v[:, 1] < -0.004
            for other in self.parts:
                if other is not part and other.node == part.node:
                    hidden |= other.shape(v) < -0.006 * self.reach
            return hidden.numpy()
        hidden = buried(torch.tensor(part.verts))[faces].all(1)
        for x in range(7):  # all over the ones whose corners are hidden
            for y in range(7 - x):
                left = np.flatnonzero(hidden)
                hidden[left] = buried(torch.tensor(np.einsum("fcx,c->fx", part.verts[faces[left]], np.float32((x / 6, y / 6, 1 - (x + y) / 6)))))
        return ~hidden

    def _measure_space(self, lo, hi):
        """Distance to the nearest part on a grid, for soft shadows in and around everything."""
        self.lo, span = T(*lo) - 0.1, float(max(np.subtract(hi, lo))) + 0.2
        pts, shape = _grid(self.lo, self.lo + span, span / 150)
        self.span = span / 150 * (shape[0] - 1)
        p = pts.reshape(-1, 3)
        self.space = p[:, 1].clone()
        for part in self.parts:
            self.space = torch.minimum(self.space, part.shape(p))
        self.space = self.space.reshape(1, 1, *shape)

    def _light(self, p, n):
        """How open each point is, 0 to 1."""
        total = 0
        spread = _unit(np.random.default_rng(1).normal(size=(14, 3)))
        for ray in spread:
            way = n + T(*ray) * 0.9
            way = way / length(way)[:, None]
            clear = torch.ones(len(p))
            for far in (0.03, 0.06, 0.12, 0.22):
                far = far * self.reach
                at = (p + n * 0.01 + way * far - self.lo) / self.span * 2 - 1
                d = torch.nn.functional.grid_sample(self.space, at.flip(-1)[None, None, None], align_corners=True,
                                                    padding_mode="border")[0, 0, 0, 0]
                clear = torch.minimum(clear, d / far * 1.6 + 0.15)
            total = total + clear.clamp(0, 1)
        return total / len(spread)

    def _bake(self, material, parts, surfaces):
        area = sum(np.linalg.norm(np.cross(p.verts[p.faces[:, 1]] - p.verts[p.faces[:, 0]],
                                           p.verts[p.faces[:, 2]] - p.verts[p.faces[:, 0]]), axis=1).sum() / 2
                   * p.density ** 2 for p in parts)
        # Unwrapped at half size, so that pieces end up two texels apart.
        texel = (area / 0.66) ** 0.5 / (SIZE / 2)
        for _ in range(32):
            done = _godot("unwrap", [(p.verts * p.density, _normals(p.verts, p.faces), p.faces[:, ::-1], 0) for p in parts], texel)
            width, height = struct.unpack("<II", done.read(8))
            if max(width, height) <= SIZE / 2:
                break
            texel *= 1.06
        else:
            raise ValueError(f"{self.name}: {material} doesn't fit its texture")
        meshes = []
        for part in parts:
            verts, uv, faces = _read(done, np.float32, 3) / part.density, _read(done, np.float32, 2), _read(done, np.int32, 1)
            faces = faces.reshape(-1, 3)[:, ::-1].copy()
            uv = (uv * [width, height] / (SIZE / 2)).astype(np.float32)
            meshes.append(_split_edges(verts.astype(np.float32), _normals(verts, faces), uv, faces))
            free = part.sway and torch.stack(part.sway(torch.tensor(meshes[-1][0])), 1).numpy().astype(np.float32)
            surfaces.setdefault((part.node, material), []).append((*meshes[-1], free))

        size = SIZE * SMOOTHING
        maps = np.zeros((size, size, 12), np.float32)  # colour, normal, occlusion, roughness, metal, glow
        filled = np.zeros((size, size), bool)
        for part, (verts, normals, uv, faces) in zip(parts, meshes):
            tri, bary = np.full((size, size), -1, np.int32), np.zeros((size, size, 3), np.float32)
            _raster(uv, faces, size, tri, bary)
            here = tri >= 0
            corner, weight = faces[tri[here]], bary[here][..., None]
            tangents = _tangents(verts, normals, uv, faces)
            p, flat, tan = (torch.tensor((v[corner] * weight).sum(1), dtype=torch.float32) for v in (verts, normals, tangents))
            maps[here] = self._texels(part, p, flat / length(flat)[:, None], tan, texel / 2 / part.density)
            filled |= here
        filled &= np.isfinite(maps).all(2)
        maps[~filled] = 0
        return finish(maps, filled)

    def _texels(self, part, p, flat, tan, texel):
        def full(q):
            return part.shape(q) - part.detail(q)
        for _ in range(3):
            p = p - gradient(part.shape, p, texel) * part.shape(p)[:, None].clamp(-0.01, 0.01) * 0.9
        n = gradient(full, p, texel * 0.8)
        n = torch.where(((n * flat).sum(1) > 0.05)[:, None], n, flat)
        side = torch.linalg.cross(n, T(0.3, 0.5, 0.81).expand_as(n))
        side = side / length(side)[:, None]
        other = torch.linalg.cross(n, side)
        base = full(p)

        def bend(h):
            return sum(full(p + s * h) - base for s in (side, -side, other, -other)) / (4 * h)
        c = SimpleNamespace(p=p, n=n, texel=texel, model=self, light=self._light(p, flat))
        c.edge = (bend(texel * 2.5) * 4).clamp(-1, 1)  # + on edges, - in creases
        c.rough, c.metal, c.glow = torch.full((len(p),), 0.7), torch.zeros(len(p)), torch.zeros(len(p), 3)
        part.paint(c)
        textured(c)
        n = c.n
        shade = 0.42 + 0.58 * step(0.1, 0.85, c.light)[:, None]
        cool = T(0.80, 0.86, 1.0)
        albedo = c.albedo * shade * (cool + (1 - cool) * shade)
        albedo = albedo * (1 + 0.45 * c.edge.clamp(max=0))[:, None]
        lift = c.edge.clamp(min=0)[:, None] * 0.28 * shade
        albedo = albedo + (1 - albedo) * lift * (0.4 + albedo.amax(1, keepdim=True))
        t = tan[:, :3] / length(tan[:, :3])[:, None]
        out = torch.linalg.cross(flat, t) * tan[:, 3:].sign()
        normal = torch.stack([(n * t).sum(1), (n * out).sum(1), (n * flat).sum(1).clamp(min=0.05)], 1)
        normal = normal / length(normal)[:, None] * 0.5 + 0.5
        return torch.cat([albedo.clamp(0, 1), normal, c.light[:, None], c.rough[:, None].clamp(0.05, 1),
                          c.metal[:, None].clamp(0, 1), c.glow.clamp(0, 1)], 1).numpy()


def finish(maps, filled):
    """Averages the samples of each texel and spreads the colours out past the pieces' borders."""
    k = SMOOTHING
    size = len(maps) // k
    count = filled.reshape(size, k, size, k).sum((1, 3))
    maps = maps.reshape(size, k, size, k, -1).sum((1, 3)) / np.maximum(count, 1)[..., None]
    if not count.all():
        near = distance_transform_edt(count == 0, return_distances=False, return_indices=True)
        maps = maps[near[0], near[1]]
    out = {"albedo": maps[..., :3], "normal": maps[..., 3:6], "orm": maps[..., 6:9]}
    if maps[..., 9:].max() > 0.02:
        out["glow"] = maps[..., 9:]
    return out


def _shrink(pixels, times):
    for _ in range(times):
        pixels = (pixels[::2, ::2] + pixels[1::2, ::2] + pixels[::2, 1::2] + pixels[1::2, 1::2]) / 4
    return pixels


def _image(pixels):
    data = Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8))
    out = io.BytesIO()
    if data.mode == "RGBA":
        data.save(out, "PNG", optimize=True)
        return out.getvalue(), "image/png"
    data.save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue(), "image/jpeg"


def _write_glb(path, nodes, surfaces, maps, parents):
    blob, views, accessors = bytearray(), [], []

    def view(data, **more):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), **more})
        blob.extend(data)
        return len(views) - 1

    def accessor(data, kind, target):
        data = np.ascontiguousarray(data)
        entry = {"bufferView": view(data.tobytes(), target=target), "count": len(data), "type": kind,
                 "componentType": 5126 if data.dtype == np.float32 else 5125}
        if kind == "VEC3":
            entry |= {"min": data.min(0).tolist(), "max": data.max(0).tolist()}
        accessors.append(entry)
        return len(accessors) - 1

    materials, textures, images, order = [], [], [], list(maps)
    for name in order:
        slot = {}
        for kind, pixels in maps[name].items():
            data, mime = _image(pixels)
            images.append({"bufferView": view(data), "mimeType": mime, "name": f"{name.lower()}_{kind}"})
            textures.append({"source": len(images) - 1, "sampler": 0})
            slot[kind] = {"index": len(textures) - 1}
        entry = {"name": name, "normalTexture": slot["normal"], "occlusionTexture": slot["orm"],
                 "pbrMetallicRoughness": {"baseColorTexture": slot["albedo"], "metallicRoughnessTexture": slot["orm"]}}
        if "glow" in slot:
            entry |= {"emissiveTexture": slot["glow"], "emissiveFactor": [1, 1, 1]}
        if maps[name]["albedo"].shape[2] == 4:
            entry |= {"alphaMode": "MASK", "alphaCutoff": 0.5}
        materials.append(entry)

    meshes, places = [], []
    for name, pivot in nodes.items():
        primitives = []
        for (node, material), pieces in surfaces.items():
            if node != name:
                continue
            start = np.cumsum([0] + [len(m[0]) for m in pieces])
            verts, normals, uvs = (np.concatenate([m[k] for m in pieces]).astype(np.float32) for k in range(3))
            faces = np.concatenate([m[3] + s for m, s in zip(pieces, start)]).astype(np.uint32)
            verts[:, 1] = np.maximum(verts[:, 1], 0)
            primitives.append({"material": order.index(material), "indices": accessor(faces.reshape(-1), "SCALAR", 34963),
                               "attributes": {
                "POSITION": accessor(verts - np.array(pivot, np.float32), "VEC3", 34962),
                "NORMAL": accessor(normals, "VEC3", 34962),
                "TANGENT": accessor(_tangents(verts, normals, uvs, faces.astype(np.int64)), "VEC4", 34962),
                "TEXCOORD_0": accessor(uvs, "VEC2", 34962)}})
            if name.startswith("Loose_"):
                primitives[-1]["attributes"]["TEXCOORD_1"] = accessor(np.concatenate([m[4] for m in pieces]), "VEC2", 34962)
        if primitives:
            meshes.append({"name": name, "primitives": primitives})
        places.append({"name": name, **({"mesh": len(meshes) - 1} if primitives else {}), "translation": list(map(float, np.subtract(pivot, nodes.get(parents.get(name), (0, 0, 0)))))})
    names = list(nodes)
    for name, parent in parents.items():
        places[names.index(parent)].setdefault("children", []).append(names.index(name))
    blob.extend(b"\0" * (-len(blob) % 4))
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [k for k, name in enumerate(names) if name not in parents]}], "nodes": places,
           "meshes": meshes, "materials": materials, "textures": textures, "images": images,
           "samplers": [{"magFilter": 9729, "minFilter": 9987}], "accessors": accessors, "bufferViews": views,
           "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON")
                     + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


# --- paint --------------------------------------------------------------------------------------

def hexa(code):
    return T(*(int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def mix(a, b, t):
    return a + (b - a) * t[:, None]


METAL, HIDE, WEAVE, FIBRE = range(4)


def made_of(c, kind):
    """Notes what a finish is made of, so that it gets that surface's texture."""
    c.kinds = torch.zeros(len(c.p), 4)
    if kind is not None:
        c.kinds[:, kind] = 1


def scratches(p, axes, gap=0.034):
    """Thin, slightly wandering lines that start and stop."""
    q = p @ T(*axes)
    lane = q[:, 0] / gap
    n = torch.floor(lane)
    off = (lane - n - 0.3 - 0.4 * scatter(n)) * gap + 0.004 * torch.sin(q[:, 1] * 19 + n * 2)
    return bump(off, 0.0014) * step(0.60, 0.68, noise(torch.stack([n * 3.7, q[:, 1] * 8, q[:, 2] * 5], 1), 1.0))


def grain_of(kind, p, reach):
    """The height of a surface's texture, about 0 to 1: broad marks that carry from afar over fine ones for close by."""
    p = p / reach
    if kind == METAL:  # brushed and gently beaten, with a few long scratches
        first, _, _ = cells(p, 26)
        brushed = noise(p * T(1, 0.10, 1), 150, 2)
        lines = torch.maximum(scratches(p, ([0.8, 0.5, 0.33], [-0.6, 0.7, 0.4], [0.03, -0.5, 0.86])),
                              scratches(p, ([0.7, -0.6, 0.38], [0.6, 0.8, 0.1], [-0.36, 0.16, 0.92])))
        return 0.30 + 0.35 * first.clamp(max=0.8) ** 2 + 0.45 * brushed - 0.45 * lines
    if kind == HIDE:  # pebbled, with creases
        first, second, _ = cells(p, 105)
        folds = (noise(p * T(1, 1.8, 1), 17, 2) - 0.5).abs()
        return 0.40 * step(0.0, 0.45, second - first) + 0.30 * noise(p, 30, 2) + 0.35 * step(0.0, 0.07, folds)
    if kind == WEAVE:  # coarse threads, some thicker
        u, v = (p[:, 0] + p[:, 2]) * 430, p[:, 1] * 430
        slub = noise(p * T(1, 0.12, 1), 90, 2)
        return 0.30 + 0.30 * torch.sin(u) * torch.sin(v) + 0.55 * slub
    ridges = 1 - (noise(p * T(1, 0.22, 1), 42, 2) - 0.5).abs() * 5  # long fibres that split
    return 0.65 * ridges.clamp(0, 1) + 0.35 * noise(p * T(1, 0.3, 1), 110, 2)


# how high the texture stands, in metres, and how much it darkens the hollows
RELIEF = {METAL: (0.0040, 0.42), HIDE: (0.0020, 0.38), WEAVE: (0.0026, 0.50), FIBRE: (0.0042, 0.42)}


def textured(c):
    """Lays the texture of its materials over what was painted: bends the light and darkens the hollows."""
    kinds, reach, e = getattr(c, "kinds", None), c.model.reach, max(float(c.texel), 0.0012)
    if kinds is None:
        return
    lean, tone = torch.zeros_like(c.p), torch.zeros(len(c.p))
    for kind, (high, dark) in RELIEF.items():
        on = kinds[:, kind] > 0.02
        if not on.any():
            continue
        p, share = c.p[on], kinds[on, kind]
        h = grain_of(kind, p, reach)
        slope = torch.stack([grain_of(kind, p + T(*(e * (k == a) for k in range(3))), reach) - h for a in range(3)], 1) / e
        lean[on] += slope * (high * reach * share)[:, None]
        tone[on] += (h - h.mean()) * dark * share * 1.5
    lean = lean - c.n * (lean * c.n).sum(1, keepdim=True)
    lean = lean * (0.9 / length(lean).clamp(min=0.9))[:, None]
    c.n = c.n - lean
    c.n = c.n / length(c.n)[:, None]
    c.albedo = c.albedo * (1 + tone.clamp(-0.55, 0.45))[:, None]
    c.rough = c.rough - 0.25 * tone


def metal(c, colour, shine=0.5, wear=0.5):
    """Painted metal: the game has no sky to reflect, so the reflection is part of the paint."""
    up = c.n[:, 1] + 0.12 * (noise(c.p, 9) - 0.5)
    band = 0.80 + 0.34 * step(-0.1, 0.75, up) - 0.26 * bump(up + 0.12, 0.22) + 0.12 * bump(up + 0.75, 0.25)
    grain = noise(c.p * T(1, 0.25, 1), 160) * 0.5 + noise(c.p, 45, 2) * 0.5
    stains = step(0.5, 0.8, noise(c.p, 14 / c.model.reach, 3))
    c.albedo = colour * band[:, None] * (0.92 + 0.16 * grain * wear - 0.16 * stains * wear)[:, None]
    chips = step(0.35, 0.8, c.edge.clamp(min=0) + noise(c.p, 60, 2) * 0.5 - 0.15) * wear
    c.albedo = mix(c.albedo, colour * 0.5 + 0.5, chips * 0.6)
    c.metal = torch.full((len(c.p),), 0.25 * shine)
    c.rough = 0.62 - 0.35 * shine + 0.25 * stains * wear + 0.1 * grain
    made_of(c, METAL)


def weathered(c, colour, amount=1.0, under="4a4e55"):
    """Thick paint that has seen battle: chipped to bare metal at the edges, scratched, streaked and dirty."""
    metal(c, colour, 0.35, 0.8)
    scale = 1 / c.model.reach
    broad = noise(c.p, 7 * scale, 3) - 0.5
    streaks = noise(c.p * T(1, 0.12, 1), 75 * scale, 2)
    c.albedo = c.albedo * (1 + amount * (0.30 * broad + 0.22 * (streaks - 0.5)))[:, None]
    scratch = step(0.80, 0.86, noise(c.p @ T([0.8, 0.5, 0.33], [-0.6, 0.7, 0.4], [0.03, -0.5, 0.86]) * T(1, 0.07, 1), 130 * scale))
    worn = c.edge.clamp(min=0) * 0.9 + noise(c.p, 38 * scale, 3) - 0.10
    chips = step(0.80, 0.86, worn)
    halo = step(0.70, 0.80, worn) * (1 - chips)
    bare = torch.maximum(chips, scratch * 0.7) * amount
    c.albedo = mix(c.albedo, c.albedo * 0.5 + 0.45, halo * 0.5 * amount)
    c.albedo = mix(c.albedo, hexa(under) * (0.8 + 0.6 * noise(c.p, 90 * scale))[:, None], bare.clamp(0, 1))
    dirt = step(0.75, 0.25, c.light + 0.5 * broad) * 0.5 + step(0.25, 0.0, c.p[:, 1] * scale + 0.3 * broad) * 0.35
    c.albedo = mix(c.albedo, hexa("4b3f33"), (dirt * amount).clamp(0, 0.7))
    c.rough = (c.rough + 0.2 * dirt - 0.15 * bare)
    c.metal = c.metal + 0.35 * bare


def cloth(c, colour, wear=0.6):
    """Heavy woven cloth: threads, faded folds and stains."""
    q = c.p
    weave = torch.sin(q[:, 1] * 900) * torch.sin((q[:, 0] + q[:, 2]) * 900)
    fade = noise(q, 9 / c.model.reach, 3)
    fibre = noise(q * T(1, 0.15, 1), 170, 2)
    c.albedo = colour * (0.74 + 0.26 * fade + 0.10 * weave + 0.22 * (fibre - 0.5) + 0.14 * c.n[:, 1])[:, None]
    c.albedo = mix(c.albedo, hexa("54422f"), step(0.30, 0.0, q[:, 1] + 0.25 * (fade - 0.5)) * wear * 0.7)
    c.rough = torch.full((len(q),), 0.95)
    c.metal = torch.zeros(len(q))
    made_of(c, WEAVE)


def leather(c, colour):
    f, g, name = cells(c.p, 85)
    grain = step(0.0, 0.25, g - f)
    c.albedo = colour * (0.55 + 0.25 * grain + 0.25 * noise(c.p, 14, 3) + 0.2 * name)[:, None]
    c.albedo = mix(c.albedo, colour * 0.6 + 0.35, step(0.15, 0.7, c.edge) * 0.6)
    c.rough, c.metal = 0.75 - 0.15 * grain, torch.zeros(len(c.p))
    made_of(c, HIDE)


def hair(c, colour, grain):
    """Strands along the tubes whose grain coordinates are given."""
    strand = noise(grain, 230, 2)
    lock = noise(grain, 60)
    c.albedo = colour * (0.35 + 0.65 * strand + 0.55 * (lock - 0.4) + 0.18 * c.n[:, 1])[:, None]
    c.albedo = mix(c.albedo, colour * 0.5 + 0.5, step(0.68, 0.9, strand) * step(0, 0.7, c.n[:, 1]) * 0.6)
    c.rough, c.metal = torch.full((len(c.p),), 0.6), torch.zeros(len(c.p))
    made_of(c, None)


def skin(c, colour, blush, pores=150):
    """Uneven skin with pores, blotches and redder creases."""
    f, _, name = cells(c.p, pores)
    blotch = noise(c.p, 13, 3)
    c.albedo = mix(colour.expand(len(c.p), 3), blush.expand(len(c.p), 3), (step(0.40, 0.75, blotch) * 0.65 + (-c.edge).clamp(0, 1) * 0.35).clamp(0, 1))
    c.albedo = c.albedo * (0.80 + 0.20 * step(0.1, 0.45, f) + 0.12 * (name - 0.5) + 0.20 * c.n[:, 1])[:, None]
    c.rough, c.metal = 0.55 + 0.2 * f.clamp(0, 1), torch.zeros(len(c.p))
    made_of(c, HIDE)


def bone(c):
    crack = noise(c.p * T(1, 0.3, 1), 120, 3)
    c.albedo = hexa("d9c9a0") * (0.62 + 0.45 * crack)[:, None]
    c.albedo = mix(c.albedo, hexa("5a4226"), (step(0.5, 0.2, c.light) * 0.8 + step(0.62, 0.7, crack) * 0.15).clamp(0, 1))
    c.rough, c.metal = torch.full((len(c.p),), 0.7), torch.zeros(len(c.p))
    made_of(c, FIBRE)


def rust(c):
    """Scrap iron, pitted and rusted through."""
    pits = noise(c.p, 55, 4)
    where = noise(c.p, 11, 4) + 0.15 * (c.light < 0.5)
    weathered(c, hexa("6a6259"), 1.2)
    old = mix(hexa("8a3f17").expand(len(c.p), 3), hexa("3c1a0d").expand(len(c.p), 3), pits)
    c.albedo = mix(c.albedo, old * (0.6 + 0.8 * pits)[:, None], step(0.42, 0.55, where) * 0.92)
    c.rough = c.rough + 0.3 * step(0.42, 0.55, where)


def bloody(c, amount):
    """Wet blood, thickest where amount is high, running downwards."""
    splash = noise(c.p, 26, 3) * 0.6 + noise(c.p * T(1, 0.18, 1), 95) * 0.5
    wet = step(0.02, 0.10, amount - splash)
    thick = step(0.05, 0.35, amount - splash)
    c.albedo = mix(c.albedo, mix(hexa("7d0a08").expand(len(c.p), 3), hexa("2e0303").expand(len(c.p), 3), thick), wet * 0.93)
    c.rough, c.metal = c.rough + (0.18 - c.rough) * wet, c.metal * (1 - wet)


def over(c, mask, paint, *args, **more):
    """Paints another finish where the mask is 1."""
    under = c.albedo, c.rough, c.metal, c.glow
    kinds = getattr(c, "kinds", torch.zeros(len(c.p), 4))
    c.kinds = kinds
    c.glow = torch.zeros_like(c.glow)
    paint(c, *args, **more)
    c.albedo, c.glow = mix(under[0], c.albedo, mask), mix(under[3], c.glow, mask)
    c.rough, c.metal = under[1] + (c.rough - under[1]) * mask, under[2] + (c.metal - under[2]) * mask
    c.kinds = mix(kinds, c.kinds, mask)


def shine(c, colour, strength=1.0):
    """Something that gives off light."""
    c.albedo = (colour * 0.5).expand(len(c.p), 3)
    c.glow = (colour * strength).expand(len(c.p), 3).clone()
    c.rough, c.metal = torch.full((len(c.p),), 0.3), torch.zeros(len(c.p))
    made_of(c, None)


def eye(m, centre, radius, gaze, iris, lid, s, slit=False, scowl=0.45, above=0.34, below=0.42, white="d9c79a", node="Body", tris=1.0):
    """An eye: a wet ball with a streaked iris, a pupil and a spark of light, between two lids.

    s is the side it's on, 1 or -1. lid paints the eyelids. scowl drops the upper lid towards the nose; above and below
    say how far the lids are open, out of 1."""
    middle, ahead = T(*centre), T(*gaze) / length(T(*gaze))
    nose = torch.linalg.cross(T(0, 1, 0), ahead)
    nose = nose / length(nose) * (1 if float(nose[2]) * s < 0 else -1)
    top = torch.linalg.cross(ahead, nose)
    top = top * (1 if float(top[1]) > 0 else -1)

    def frame(p):
        q = (p - middle) / radius
        return q @ ahead, q @ nose, q @ top

    def ball(c):
        f, u, v = frame(c.p)
        size = length(torch.stack([f, u, v], 1)).clamp(min=1e-6)
        f, u, v = f / size, u / size, v / size
        out = torch.stack([u, v], 1)
        r, turn = length(out), torch.atan2(v, u)
        streak = 0.5 + 0.5 * torch.sin(turn * 17 + 3 * torch.sin(turn * 5)) * torch.sin(turn * 11 + 1)
        c.albedo = hexa(white) * (1 - 0.65 * step(0.50, 1.0, r))[:, None]
        veins = bump(torch.sin(turn * 6 + 9 * r) * 0.2, 0.035) * step(0.55, 0.80, r)
        c.albedo = mix(c.albedo, hexa("7a2418").expand(len(c.p), 3), veins * 0.7)
        inside = step(0.56, 0.52, r) * (f > 0)
        glow = iris * (0.45 + 0.75 * step(0.50, 0.20, r) + 0.45 * (streak - 0.5))[:, None]
        c.albedo = mix(c.albedo, glow.clamp(0, 1), inside)
        rim = bump(r - 0.53, 0.055) * (f > 0)
        c.albedo = c.albedo * (1 - 0.90 * rim)[:, None]
        pupil = step(1.10, 0.90, torch.maximum(u.abs() / (0.115 * (1 - (v / 0.46) ** 2).clamp(min=0.02)), v.abs() / 0.46) if slit else r / 0.22) * (f > 0)
        c.albedo = c.albedo * (1 - 0.97 * pupil)[:, None]
        # The lid's shadow falls on the ball; the spark stays in the same corner of both eyes
        c.albedo = c.albedo * (1 - 0.55 * step(above - 0.22, above + 0.02, v + scowl * u))[:, None]
        spark = step(0.105, 0.075, length(torch.stack([u * -s - 0.20, v - 0.16], 1))) * (f > 0)
        c.albedo = mix(c.albedo, torch.ones(len(c.p), 3), spark)
        c.glow = c.albedo * (0.55 * inside * (1 - pupil) + 0.9 * spark)[:, None]
        c.rough, c.metal = torch.full((len(c.p),), 0.12), torch.zeros(len(c.p))
        made_of(c, None)
    m.part(node, "Main", lambda p: length(p - middle) - radius, ball, round(90 * tris), None, 70, 4.0)

    def lids(p):
        f, u, v = frame(p)
        gap = torch.maximum(v + scowl * u - above, -below - v + 0.35 * u ** 2) * radius  # below 0 between the lids
        shell = length(p - middle) - radius * (1.17 + 0.07 * step(0.20, 0.02, gap / radius))
        return smax(smax(shell, -gap, 0.10 * radius), -(f + 0.55) * radius, 0.05 * radius)

    def skin_of(c):
        lid(c)
        f, u, v = frame(c.p)
        gap = torch.maximum(v + scowl * u - above, -below - v + 0.35 * u ** 2)
        c.albedo = c.albedo * (1 - 0.70 * step(0.16, 0.0, gap))[:, None]  # a dark, wet edge
    m.part(node, "Main", lids, skin_of, round(110 * tris), None, 80, 2.5)


class Placed:
    """Adds parts to a model as if they were made somewhere else: moved, turned, resized or mirrored.

    local takes points of the model to where the parts are made; size is how much smaller they end up."""

    def __init__(self, m, local, size=1.0, node=None, share=1.0, density=1.0):
        self.m, self.local, self.size, self.into, self.share, self.density = m, local, size, node, share, density

    def node(self, name, pivot, parent=None):
        pass

    def hang(self, name, pivot, parent="Body"):
        pass

    def part(self, node, material, shape, paint, tris, detail=None, grid=110, density=1.0, sway=None, sheet=None):
        local, size = self.local, self.size

        def painted(c):
            outside, c.p = c.p, local(c.p)
            paint(c)
            c.p = outside
        self.m.part(self.into or ("Body" if node.startswith("Loose") else node), material, lambda p: shape(local(p)) * size, painted, max(24, round(tris * self.share)),
                    detail and (lambda p: detail(local(p)) * size), grid, density * self.density)
