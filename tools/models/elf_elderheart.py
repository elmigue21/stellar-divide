"""The elves' ancient tree: a trunk of twining roots around a glowing heart, standing in a ring of
carved, overgrown stones under a great crown of leaves and lit blossoms."""
from math import cos, pi, sin

import numpy as np
import torch

from .elf_thornling import painted
from .sculpt import (SIZE, SMOOTHING, T, bump, cells, cylinder, ellipsoid, finish, hanging, hexa, length, mix, noise, over, rbox, sculpture,
                     shine, smax, smin, spline, step, tubes, turned)

BARK, STONE, MOSS, GLOW, GOLDEN = hexa("a5713f"), hexa("c9c3ad"), hexa("7fb03a"), hexa("8dff7a"), hexa("ffd98a")
CROWN = [((-0.14, 3.55, 0.0), (0.95, 0.62, 0.95))] + [
    ((-0.14 + 0.82 * cos(a), y, 0.82 * sin(a)), (r, 0.74 * r, r)) for a, y, r in
    ((0.55, 3.02, 0.66), (1.45, 2.78, 0.74), (2.40, 3.00, 0.70), (3.30, 2.72, 0.72), (4.20, 3.05, 0.70), (5.05, 2.75, 0.74), (5.85, 3.00, 0.64))]


def sprig(count, seed, tone, k):
    """A painted bunch of leaves, 512 texels square: its maps and which samples are covered."""
    size = 512 * k
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    maps, filled = np.zeros((size, size, 12), np.float32), np.zeros((size, size), bool)
    maps[..., 5:7], maps[..., 7] = 1, 0.75
    for n in range(count):
        layer = n / count
        way = rng.uniform(0, 2 * pi)
        far = (1 - layer) * 0.50 + rng.uniform(-0.05, 0.05)
        long, wide = rng.uniform(0.40, 0.52), rng.uniform(0.105, 0.145)
        turn = way + rng.uniform(-0.6, 0.6)
        u = ((x - cos(way) * far) * cos(turn) + (y - sin(way) * far) * sin(turn)) / long + 0.35
        v = (-(x - cos(way) * far) * sin(turn) + (y - sin(way) * far) * cos(turn)) / wide
        v = v - 0.45 * (u - 0.4) ** 2 * rng.choice([-1, 1])
        half = np.sin(pi * np.clip(u, 0, 1) ** 0.72) ** 0.85
        here = (np.abs(v) < half) & (u > 0) & (u < 1) & (np.hypot(x, y) < 0.985)
        ribs = np.maximum(np.exp(-(v / 0.08) ** 2), (np.sin((u * 5 - np.abs(v) * 0.8) * 2 * pi) > 0.88) * 0.5)
        light = tone * (0.50 + 0.50 * layer) * rng.uniform(0.90, 1.08)
        shade = light * (0.68 + 0.38 * u) * np.where(v > 0, 1.0, 0.82) * (1 + 0.22 * ribs)
        shade = np.where(np.abs(v) > half - 0.12, shade * 1.16, shade)
        tilt = np.sign(v) * 0.32 * (1 - np.exp(-(v / 0.2) ** 2)) + v * 0.25
        nx, ny = -sin(turn) * tilt + 0.28 * cos(way), cos(turn) * tilt + 0.28 * sin(way)
        normal = np.stack([nx, -ny, np.ones_like(nx)], -1)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        maps[here, :3] = np.clip(shade[here][:, None] * [1.0, 1.0, 0.93], 0, 1)
        maps[here, 3:6] = normal[here] * 0.5 + 0.5
        maps[here, 6] = 0.55 + 0.45 * layer
        filled |= here
    return maps, filled


def flower(k):
    """A blossom that gives off light."""
    size = 256 * k
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    maps, filled = np.zeros((size, size, 12), np.float32), np.zeros((size, size), bool)
    maps[..., 3:5], maps[..., 5:7], maps[..., 7] = 0.5, 1, 0.6
    for ring, (reach, petals, tone) in enumerate(((0.97, 6, 0.80), (0.70, 6, 1.0), (0.42, 5, 1.1))):
        b = (a + ring * pi / 6) % (2 * pi / petals) - pi / petals
        edge = reach * np.cos(b * petals / 2.4) ** 0.55
        here = r < edge
        t = np.clip(r / reach, 0, 1)[..., None]
        colour = (1 - t) * np.array([1.0, 0.93, 0.66]) + t * np.array([0.98, 0.52, 0.80])
        vein = 1 - 0.18 * (np.sin(b * 60) > 0.7)
        colour = colour * (tone * vein * (0.72 + 0.4 * r / reach) * np.where(edge - r < 0.05, 1.12, 1))[..., None]
        maps[here, :3], maps[here, 9:12] = np.clip(colour[here], 0, 1) * 0.6, np.clip(colour[here] * 0.62, 0, 1)
        filled |= here
    here = r < 0.15
    maps[here, :3], maps[here, 9:12] = [0.8, 0.7, 0.4], [1.0, 0.95, 0.62]
    return maps, filled


def cut_out(maps, filled):
    out, k = finish(maps, filled), SMOOTHING
    alpha = filled.reshape(len(filled) // k, k, -1, k).mean((1, 3))
    out["albedo"] = np.concatenate([out["albedo"], alpha[..., None]], -1)
    return out


def card(at, out, size, roll, box, lean=(0, 0, 0)):
    """A square facing out, showing the part of the texture given by box, shaded as if it were round."""
    n = np.add(out, lean)
    n = n / np.linalg.norm(n)
    side = np.cross([sin(roll), cos(roll), 0.31], n)
    side /= np.linalg.norm(side)
    up = np.cross(n, side)
    verts = np.array([at + (side * x + up * y) * size / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    normals = np.asarray(out) * 1.4 + n * 0.6 + (verts - at) / size * 0.7
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    u0, v0, u1, v1 = box
    return (verts.astype(np.float32), normals.astype(np.float32), np.array([(u0, v1), (u1, v1), (u1, v0), (u0, v0)], np.float32),
            np.array([(0, 1, 2), (0, 2, 3)], np.int32))


def on_crown(total, seed, crown=CROWN):
    """Evenly spread points on the outside of the crown, and which way is out."""
    area = [r[0] * r[1] for _, r in crown]
    for n, (c, r) in enumerate(crown):
        count = round(total * area[n] / sum(area))
        for i in range(count):
            y = 1 - 2 * (i + 0.5) / count
            a, flat = i * 2.39996 + seed + n, max(1 - y * y, 0) ** 0.5
            way = np.array([flat * cos(a), y, flat * sin(a)])
            at, out = way * r + c, way / np.array(r)
            if all(np.linalg.norm((at - c2) / r2) > 0.97 for j, (c2, r2) in enumerate(crown) if j != n):
                yield at, out / np.linalg.norm(out)


def leaf_sheet(m):
    """Four painted sprigs as the Team texture, from sunlit to deep in the shade."""
    k = SMOOTHING
    maps, filled = np.zeros((SIZE * k, SIZE * k, 12), np.float32), np.zeros((SIZE * k, SIZE * k), bool)
    half = SIZE * k // 2
    for n, tone in enumerate((1.14, 1.02, 0.84, 0.60)):
        spot = np.s_[n // 2 * half:(n // 2 + 1) * half, n % 2 * half:(n % 2 + 1) * half]
        maps[spot], filled[spot] = sprig(46, n + 3, tone, k)
    m.painted["Team"], m.painted["Blossom"] = cut_out(maps, filled), cut_out(*flower(k))


@sculpture
def elf_elderheart(m):
    m.bounds = (-2, -0.3, -2), (2, 4.5, 2)
    m.reach = 2.6
    m.small = ()
    rng = np.random.default_rng(7)

    def mossy(c, amount=1.0):
        """Moss wherever something faces up."""
        grow = (step(0.42, 0.62, c.n[:, 1] + 0.9 * (noise(c.p, 5, 3) - 0.5)) * amount).clamp(0, 1)
        c.albedo = mix(c.albedo, mix(MOSS * 0.62, hexa("c9de62"), noise(c.p, 26, 2)), grow)
        c.rough = c.rough + (0.95 - c.rough) * grow
        c.albedo = mix(c.albedo, hexa("fff3d0").expand(len(c.p), 3), step(0.80, 0.86, noise(c.p, 20)) * grow * 0.8)

    # Trunk: strands that rise from the roots, twine round each other and spread into limbs
    strands = []
    for k in range(10):
        a = k * 2 * pi / 10 + 0.31
        wild = rng.uniform(-1, 1, 6)
        ring = lambda r, turn, y, w: (r * cos(a + turn), y, r * sin(a + turn), w)
        long = 1.62 + 0.10 * wild[0] if abs(((a + pi) % (2 * pi)) - pi) > 0.6 else 1.15
        strands.append(spline([ring(long, -0.75 + 0.25 * wild[1], 0.05, 0.040), ring(0.78 * long, -0.50 + 0.15 * wild[2], 0.16, 0.090), ring(0.86, -0.28, 0.20, 0.135),
                               ring(0.58, -0.08, 0.45, 0.165), ring(0.42, 0.25, 0.95, 0.150), ring(0.33, 0.70, 1.50, 0.140), ring(0.36, 1.15, 2.0, 0.125),
                               ring(0.62, 1.45, 2.42, 0.100), ring(1.00, 1.60 + 0.2 * wild[3], 2.72, 0.070), ring(1.28, 1.75, 2.98, 0.030)]))
        strands.append(spline([ring(0.62, 1.45, 2.42, 0.080), ring(0.62, 1.75, 2.85, 0.060), ring(0.50, 2.0 + 0.3 * wild[4], 3.35, 0.028)]))
        if k % 2:
            strands.append(spline([ring(0.86, -0.28, 0.20, 0.09), ring(1.10, 0.05, 0.18, 0.070), ring(1.42, 0.12 + 0.2 * wild[5], 0.06, 0.025)]))
    wood = tubes(strands, 0.085)
    core = tubes([[(0, 0.2, 0, 0.44), (0, 1.0, 0, 0.30), (0, 1.9, 0, 0.30), (-0.1, 2.6, 0, 0.18)]], 0.05)
    hollow = lambda p: smin(ellipsoid(p, (0.44, 0.92, 0.0), (0.40, 0.52, 0.27)), ellipsoid(p, (0.20, 0.95, 0), (0.26, 0.42, 0.24)), 0.1)

    def ridges(g):
        return 1 - (noise(g, 17, 2) - 0.5).abs() * 2

    def bark(c):
        g = wood(c.p, True)[1]
        ridge = ridges(g)
        painted(c, BARK, hexa("4b2f33"), hexa("e6bd7c"), 0.85)
        c.albedo = c.albedo * (0.35 + 0.80 * step(0.35, 0.95, ridge) + 0.15 * noise(g, 60))[:, None]
        mossy(c)
        inside = step(0.10, -0.03, hollow(c.p))
        c.albedo = mix(c.albedo, hexa("f0dd9a") * (0.55 + 0.6 * noise(g, 17, 2))[:, None], inside * 0.75)
        near = step(0.9, 0.2, length(c.p - T(0.22, 0.92, 0)) / 0.6)
        # Sap glows in the deepest cracks
        sap = step(0.45, 0.25, ridge) * step(0.50, 0.70, noise(c.p, 2.2, 2)) * step(2.3, 1.2, c.p[:, 1])
        over(c, sap * 0.9, shine, GLOW)
        c.glow = c.glow + GOLDEN * 0.45 * (inside * near)[:, None]
    m.part("Body", "Main", lambda p: smax(smin(wood(p), core(p), 0.08), -hollow(p), 0.07), bark, 4300,
           lambda p: 0.035 * ridges(wood(p, True)[1]) + 0.008 * noise(p, 40, 2), 200)

    # The heart: a seed of light held in a cage of roots
    def heart(c):
        shine(c, GLOW)
        c.glow = mix(GLOW.expand(len(c.p), 3), hexa("fffbd0").expand(len(c.p), 3), step(0.35, 0.7, noise(c.p, 14, 2)))
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.30, 0.93, 0), (0.155, 0.27, 0.155)), heart, 160, lambda p: 0.02 * noise(p, 16, 2))
    cage = [spline([(0.36, 0.42, z * 0.4, 0.035), (0.47, 0.70, z, 0.030), (0.47, 1.05, z * 1.05, 0.026), (0.36, 1.36, z * 0.3, 0.032)]) for z in (-0.19, 0.19)]
    m.part("Body", "Main", tubes(cage, 0.03), bark, 160, lambda p: 0.012 * noise(p * T(1, 0.3, 1), 40, 2))

    # Paved ring, broken at the edge and grown over
    def stone(c):
        painted(c, STONE, hexa("6d6a86"), hexa("f7eed0"), 0.9)
        c.albedo = c.albedo * (0.80 + 0.35 * noise(c.p, 24, 3))[:, None]

    def paving(p):
        r, around = length(p[:, [0, 2]]), torch.atan2(p[:, 2], p[:, 0])
        row = torch.floor(r / 0.29)
        slide = around * (row + 0.5) * 0.29 / 0.42 + 0.37 * row
        joint = torch.minimum((0.5 - (slide % 1 - 0.5).abs()) * 0.42, (0.5 - ((r / 0.29) % 1 - 0.5).abs()) * 0.29)
        return joint, torch.sin(row * 7.3 + torch.floor(slide) * 3.1)

    def dais_paint(c):
        joint, tone = paving(c.p)
        stone(c)
        c.albedo = c.albedo * (0.86 + 0.12 * tone)[:, None]
        c.albedo = mix(c.albedo, MOSS * (0.4 + 0.6 * noise(c.p, 50, 2))[:, None], step(0.030, 0.008, joint - 0.03 * noise(c.p, 9, 2)))
        rune = bump(length(c.p[:, [0, 2]]) - 1.45 - 0.030 * torch.sin(torch.atan2(c.p[:, 2], c.p[:, 0]) * 24), 0.013) * (c.n[:, 1] > 0.5)
        over(c, step(0.4, 0.7, rune), shine, GLOW)
        mossy(c, 0.45)
    m.part("Body", "Main", lambda p: smax(cylinder(p, (0, -0.03, 0), (0, 1, 0), 1.80, 0.105, 0.03) + 0.05 * noise(p, 4, 2) - 0.02, -p[:, 1] - 0.02, 0.01),
           dais_paint, 420, lambda p: 0.012 * step(0.004, 0.022, paving(p)[0]) + 0.006 * noise(p, 14, 3), 170)

    # Standing stones, the tallest two as a gateway, carved with spirals
    def spiral(u, v, size):
        r, a = torch.sqrt(u * u + v * v), torch.atan2(v, u)
        return step(0.45, 0.8, torch.cos(a * 2 - r / size * 13)) * step(size, size * 0.93, r)

    def menhir(x, z, tall, wide, yaw, tilt, tris):
        place = lambda p: turned(p, (x, 0, z), 0, yaw, tilt)

        def carving(p):
            q = place(p)
            v = q[:, 1]
            braid = bump(q[:, 2].abs() - wide * 0.80 - 0.02 * torch.sin(v * 26), 0.012) * step(0.1, 0.15, v) * step(tall * 0.92, tall * 0.88, v)
            lines = spiral(q[:, 2], v - tall * 0.70, wide * 0.66) + spiral(q[:, 2], v - tall * 0.36, wide * 0.50)
            return torch.maximum(lines, braid) * (q[:, 0].abs() > 0.05)

        def paint(c):
            stone(c)
            cut = carving(c.p)
            c.albedo = c.albedo * (1 - 0.45 * cut)[:, None]
            over(c, step(0.5, 0.9, cut) * step(0.45, 0.57, noise(c.p, 3.5, 2)), shine, GLOW * 0.9)
            mossy(c, 1.1)

        def shape(p):
            q = place(p)
            return rbox(q, (0, tall / 2, 0), (0.105, tall / 2, wide), 0.07) + 0.035 * noise(p, 5, 2) + 0.12 * wide * (q[:, 1] / tall) ** 3
        m.part("Body", "Main", shape, paint, tris, lambda p: 0.012 * noise(p, 13, 3) - 0.016 * carving(p))
    menhir(1.36, 0.78, 1.55, 0.20, 0, 5, 260)
    menhir(1.36, -0.78, 1.55, 0.20, 0, 5, 260)
    for a, tall, wide in ((1.35, 0.95, 0.17), (2.25, 1.15, 0.19), (3.35, 0.80, 0.18), (4.15, 1.10, 0.18), (5.0, 0.70, 0.16)):
        menhir(1.55 * cos(a), 1.55 * sin(a), tall, wide, -a * 180 / pi, 6, 170)

    # Under the leaves: a dark mass that fills the gaps, and hanging vines
    def thicket(c):
        first, second, tone = cells(c.p * T(1, 1.4, 1), 9)
        c.albedo = hexa("2f5a3a") * (0.35 + 0.9 * tone + 0.5 * step(0.05, 0.4, second - first))[:, None]
        c.rough = torch.full((len(c.p),), 0.95)
    m.part("Body", "Main", lambda p: torch.stack([ellipsoid(p, c, [v * 0.84 for v in r]) for c, r in CROWN], 1).amin(1) + 0.10 * noise(p, 4, 2),
           thicket, 900, lambda p: 0.05 * cells(p * T(1, 1.4, 1), 9)[0], 130, density=0.45)
    vines = []
    for k in range(13):
        a, r = k * 2.4 + 0.5, 1.10 + 0.35 * ((k * 5) % 7) / 7
        x, z, low = -0.2 + r * cos(a), r * sin(a), 1.55 + 0.5 * ((k * 3) % 5) / 5
        vines.append(spline([(x, 2.75, z, 0.016), (x + 0.04 * sin(k), 2.35, z + 0.03, 0.014), (x - 0.03, 0.5 * (low + 2.35), z, 0.012), (x + 0.02, low, z + 0.02, 0.005)], 3))
    swing = hanging((-0.2, 2.35, 0), (-0.2, 1.55, 0), wide=3.0)
    m.hang("Loose_Vine_1", (-0.2, 2.35, 0))
    m.swings["Loose_Vine_1"] = swing
    m.part("Loose_Vine_1", "Main", tubes(vines, 0.004), lambda c: painted(c, MOSS), 420, grid=190, sway=swing)

    # Leaves: hundreds of painted sprigs on the crown; the lower ones are painted darker
    leaf_sheet(m)
    rng = np.random.default_rng(3)
    for at, out in on_crown(1500, 0):
        bright = out[1] + 0.5 * (at[1] - 2.9) + rng.uniform(-0.35, 0.35)
        pick = 0 if bright > 0.95 else 1 if bright > 0.45 else 2 if bright > -0.15 else 3
        size = rng.uniform(0.40, 0.56)
        at = at + out * rng.uniform(-0.04, 0.05)
        inwards = min(1, (1.88 - size * 0.70) / max(abs(at[0]), abs(at[2])))
        box = (pick % 2 / 2, pick // 2 / 2, pick % 2 / 2 + 0.5, pick // 2 / 2 + 0.5)
        m.cards.append(("Body", "Team", *card(at * [inwards, 1, inwards], out, size, rng.uniform(0, 2 * pi), box, rng.normal(0, 0.27, 3) + [0, -0.12, 0])))
    whole = (0, 0, 1, 1)
    for at, out in on_crown(270, 1.0):
        if out[1] > -0.35 and max(abs(at[0]), abs(at[2])) < 1.62:
            m.cards.append(("Body", "Blossom", *card(at + out * 0.10, out, rng.uniform(0.15, 0.25), rng.uniform(0, 6), whole, rng.normal(0, 0.2, 3))))
    for vine in vines:
        for x, y, z, _ in vine[4::3]:
            away = np.array([x + 0.2, 0.15, z]) / np.hypot(x + 0.2, z)
            m.cards.append(("Loose_Vine_1", "Blossom", *card(np.array([x, y, z]) + away * 0.03, away, 0.15, y * 9, whole)))
    for a, r, y in ((0.30, 1.30, 0.14), (0.95, 1.62, 0.12), (1.9, 1.35, 0.15), (2.8, 1.60, 0.12), (3.7, 1.35, 0.15), (4.6, 1.6, 0.12), (5.6, 1.30, 0.14)):
        for j in range(4):
            at = np.array([r * cos(a) + 0.13 * cos(j * 1.9), y + 0.012 * j, r * sin(a) + 0.13 * sin(j * 1.9)])
            m.cards.append(("Body", "Blossom", *card(at, (0.15 * cos(a), 1, 0.15 * sin(a)), 0.15 + 0.02 * j, j, whole)))
