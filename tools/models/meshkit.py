"""Small low-poly modelling kit that writes .glb files. Needs only numpy.

Axes: +X front, +Y up, +Z the model's right-hand side. Units are metres.
Every primitive is a closed solid, so its winding is fixed from its signed volume.
"""
import json
import struct
from contextlib import contextmanager
from math import cos, pi, radians, sin

import numpy as np


BUILDERS = {}


def race(materials):
    """Gives a decorator that registers a function as the model of the same name."""
    def register(fn):
        BUILDERS[fn.__name__] = fn, materials
        return fn
    return register


def rotation(rx=0.0, ry=0.0, rz=0.0):
    """Degrees. Roll about X first, then pitch about Z (+ is nose up), then yaw about Y."""
    a, b, c = radians(rx), radians(ry), radians(rz)
    x = np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
    y = np.array([[cos(b), 0, sin(b)], [0, 1, 0], [-sin(b), 0, cos(b)]])
    z = np.array([[cos(c), -sin(c), 0], [sin(c), cos(c), 0], [0, 0, 1]])
    return y @ z @ x


def _ear_clip(poly):
    """Triangle indices for a simple 2D polygon, concave allowed."""
    idx = list(range(len(poly)))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in idx)
    if area < 0:
        idx.reverse()
    out = []
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i], poly[j], poly[l]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(min(cross(a, b, poly[p]), cross(b, c, poly[p]), cross(c, a, poly[p])) >= 0
                   for p in idx if p not in (i, j, l)):
                continue
            out.append((i, j, l))
            idx.pop(k)
            break
        else:
            raise ValueError("polygon crosses itself")
    out.append(tuple(idx))
    return out


def curve(p0, bend, p1, steps=4):
    """Points along a curve from p0 to p1 that is pulled towards `bend`."""
    a, b, c = (np.array(p, float) for p in (p0, bend, p1))
    return [a * (1 - t) ** 2 + 2 * b * t * (1 - t) + c * t * t for t in (i / steps for i in range(steps + 1))]


class Model:
    def __init__(self, name, materials):
        self.name = name
        self.materials = materials
        self.nodes = {}
        self.node_name = "Body"
        self.pivot = np.zeros(3)
        self._basis = np.eye(3)
        self._origin = np.zeros(3)

    # -- placement ---------------------------------------------------------

    @contextmanager
    def node(self, name, pivot):
        """Puts what follows in its own node, turning about `pivot`."""
        before = self.node_name, self.pivot
        self.node_name, self.pivot = name, self._basis @ np.array(pivot, float) + self._origin
        yield
        self.node_name, self.pivot = before

    @contextmanager
    def at(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        before = self._basis, self._origin
        self._origin = self._basis @ np.array(pos, float) + self._origin
        self._basis = self._basis @ rotation(*rot) * scale
        yield
        self._basis, self._origin = before

    # -- primitives --------------------------------------------------------

    def solid(self, mat, verts, tris):
        assert mat in self.materials, mat
        v = np.array(verts, float) @ self._basis.T + self._origin
        t = np.array(tris)
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        if np.einsum("ij,ij->i", a - v.mean(0), np.cross(b - v.mean(0), c - v.mean(0))).sum() < 0:
            b, c = c, b
        keep = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-8
        part = np.stack([a, b, c], 1)[keep]
        slot = self.nodes.setdefault(self.node_name, {"pivot": self.pivot, "mats": {}})
        slot["mats"].setdefault(mat, []).append(part)

    def loft(self, mat, rings):
        """Skins convex rings of equal length and caps both ends."""
        n = len(rings[0])
        verts = [p for ring in rings for p in ring]
        tris = []
        for r in range(len(rings) - 1):
            for i in range(n):
                a, b = r * n + i, r * n + (i + 1) % n
                tris += [(a, b, b + n), (a, b + n, a + n)]
        last = (len(rings) - 1) * n
        for i in range(1, n - 1):
            tris += [(0, i + 1, i), (last, last + i, last + i + 1)]
        self.solid(mat, verts, tris)

    def box(self, mat, c, s, top=(1, 1), shift=(0, 0), rot=(0, 0, 0)):
        """`top` scales the upper face in x and z, `shift` slides it."""
        x, y, z = (k / 2 for k in s)
        lower = [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)]
        upper = [(p[0] * top[0] + shift[0], y, p[2] * top[1] + shift[1]) for p in lower]
        with self.at(c, rot):
            self.loft(mat, [lower, upper])

    def plate(self, mat, c, s, bev=0.05, top=(1, 1), shift=(0, 0), rot=(0, 0, 0), cap=None):
        """A box with cut corners and a sloped rim around its top."""
        x, y, z = (k / 2 for k in s)
        cap = bev if cap is None else cap

        def ring(h, sx, sz, inset, dx=0.0, dz=0.0):
            a, b = x * sx - inset, z * sz - inset
            k = min(bev, a * 0.9, b * 0.9)
            return [(px + dx, h, pz + dz) for px, pz in
                    [(-a, -b + k), (-a + k, -b), (a - k, -b), (a, -b + k),
                     (a, b - k), (a - k, b), (-a + k, b), (-a, b - k)]]
        with self.at(c, rot):
            self.loft(mat, [ring(-y, 1, 1, 0),
                            ring(y - cap, *top, 0, *shift),
                            ring(y, *top, cap, *shift)])

    def rod(self, mat, p0, p1, r0, r1=None, n=6, turn=0.0):
        """A cylinder or cone between two points."""
        self.lathe(mat, p0, p1, [(0, r0), (1, r0 if r1 is None else r1)], n, turn)

    def lathe(self, mat, p0, p1, profile, n=8, turn=0.0):
        """Rings along a line. `profile` is (distance 0..1, radius)."""
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        side = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        self.loft(mat, [[p0 + (p1 - p0) * t + r * (cos(a) * side + sin(a) * up)
                         for a in (2 * pi * (i + 0.5) / n + radians(turn) for i in range(n))]
                        for t, r in profile])

    def dome(self, mat, c, r, h=None, n=8, steps=3, rot=(0, 0, 0)):
        h = r if h is None else h
        rings = [(sin(pi / 2 * k / steps), max(cos(pi / 2 * k / steps), 0.02)) for k in range(steps + 1)]
        with self.at(c, rot):
            self.lathe(mat, (0, 0, 0), (0, h, 0), [(t, r * w) for t, w in rings], n)

    def slab(self, mat, outline, thick, c=(0, 0, 0), rot=(0, 0, 0), taper=1.0):
        """Extrudes an (x, y) outline along z, centred. `taper` shrinks the +z face."""
        n = len(outline)
        mid = np.mean(outline, 0)
        verts = [(x, y, -thick / 2) for x, y in outline]
        verts += [(*(mid + (np.array(p) - mid) * taper), thick / 2) for p in outline]
        caps = _ear_clip(outline)
        tris = [(a, c_, b) for a, b, c_ in caps] + [(a + n, b + n, c_ + n) for a, b, c_ in caps]
        area = sum(outline[i - 1][0] * outline[i][1] - outline[i][0] * outline[i - 1][1] for i in range(n))
        for i in range(n):
            a, b = (i, (i + 1) % n) if area > 0 else ((i + 1) % n, i)
            tris += [(a, b, b + n), (a, b + n, a + n)]
        with self.at(c, rot):
            self.solid(mat, verts, tris)

    def _frames(self, points, up):
        pts = [np.array(p, float) for p in points]
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            side = np.cross(d, up)
            if np.linalg.norm(side) < 1e-3 * np.linalg.norm(d):
                side = np.cross(d, (1, 0, 0.01))
            side /= np.linalg.norm(side)
            over = np.cross(side, d)
            yield i / (len(pts) - 1), p, side, over / np.linalg.norm(over)

    def tube(self, mat, points, r0, r1, n=5, up=(0.05, 0.1, 1), mid=None):
        """A bent limb through `points`, thickness going from r0 to r1 (by way of `mid` if given)."""
        def radius(t):
            if mid is None:
                return r0 + (r1 - r0) * t
            return r0 + (mid - r0) * t * 2 if t < 0.5 else mid + (r1 - mid) * (t * 2 - 1)
        self.loft(mat, [[p + radius(t) * (cos(a) * side + sin(a) * over) for a in (2 * pi * (i + 0.5) / n for i in range(n))]
                        for t, p, side, over in self._frames(points, up)])

    def leaf(self, mat, points, width, thick=0.03, up=(0, 1, 0), blunt=0.25, fold=1.5):
        """A creased leaf or petal along `points`, widest a little before the middle."""
        def half(t):
            return width / 2 * max(blunt * (1 - t) + (1 - blunt * (1 - t)) * sin(pi * min(t * 1.1 + 0.08, 1.0)) ** 0.8, 0.03)
        self.loft(mat, [[p - side * half(t), p - over * thick, p + side * half(t), p + over * thick * fold]
                        for t, p, side, over in self._frames(points, up)])

    # -- output ------------------------------------------------------------

    def save(self, path):
        blob, views, accessors, meshes, nodes = bytearray(), [], [], [], []
        used = [k for k in self.materials if any(k in n["mats"] for n in self.nodes.values())]

        def push(data, target, kind, component, bounds=False):
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": data.nbytes, "target": target})
            blob.extend(data.tobytes())
            blob.extend(b"\0" * (-len(blob) % 4))
            acc = {"bufferView": len(views) - 1, "componentType": component, "count": len(data), "type": kind}
            if bounds:
                acc["min"], acc["max"] = data.min(0).tolist(), data.max(0).tolist()
            accessors.append(acc)
            return len(accessors) - 1

        for name, node in self.nodes.items():
            prims = []
            for mat in (k for k in used if k in node["mats"]):
                tri = np.concatenate(node["mats"][mat])
                tri[:, :, 1] = tri[:, :, 1].clip(0)  # nothing sticks out under the ground
                normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                keep = np.linalg.norm(normal, axis=1) > 1e-8
                tri, normal = tri[keep] - node["pivot"], normal[keep]
                normal /= np.linalg.norm(normal, axis=1)[:, None]
                rows = np.concatenate([tri.reshape(-1, 3), np.repeat(normal, 3, 0)], 1).round(5) + 0.0
                rows, index = np.unique(rows, axis=0, return_inverse=True)
                rows = rows.astype("<f4")
                prims.append({
                    "attributes": {"POSITION": push(rows[:, :3].copy(), 34962, "VEC3", 5126, True),
                                   "NORMAL": push(rows[:, 3:].copy(), 34962, "VEC3", 5126)},
                    "indices": push(index.reshape(-1).astype("<u2"), 34963, "SCALAR", 5123),
                    "material": used.index(mat)})
            meshes.append({"name": name, "primitives": prims})
            nodes.append({"name": name, "mesh": len(meshes) - 1, "translation": node["pivot"].tolist()})

        doc = {"asset": {"version": "2.0", "generator": "stellar-divide tools/build_models.py"},
               "scene": 0, "scenes": [{"name": self.name, "nodes": list(range(len(nodes)))}],
               "nodes": nodes, "meshes": meshes, "materials": [self._material(k) for k in used],
               "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)))
            f.write(struct.pack("<I4s", len(text), b"JSON") + text)
            f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)

    def _material(self, key):
        color, metal, rough, glow = self.materials[key]
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        out = {"name": key, "pbrMetallicRoughness": {
            "baseColorFactor": [*rgb, 1.0], "metallicFactor": metal, "roughnessFactor": rough}}
        if glow:
            out["emissiveFactor"] = [c * glow for c in rgb]
        return out
