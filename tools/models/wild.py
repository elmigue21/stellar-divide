"""What was on the planet first: crystal deposits, and the creatures that grew up around them.

The aliens belong to nobody: chitin the colour of bruises, translucent sacs, no eyes, no metal and no
symmetry you would trust. Nothing on them says fantasy or machine."""
from math import cos, pi, sin

import torch

from .sculpt import (T, bump, cells, ellipsoid, hanging, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned)

CRYSTAL = hexa("2f7dff")
SHELL, UNDER, SAC = hexa("4a2b5e"), hexa("b98a93"), hexa("c8ff3a")


def rock(c, colour=hexa("7c7468")):
    grain = noise(c.p, 11 / c.model.reach, 4)
    c.albedo = colour * (0.42 + 0.95 * grain)[:, None]
    crack = bump(noise(c.p * T(1, 0.6, 1), 7 / c.model.reach, 2) - 0.5, 0.02)
    c.albedo = c.albedo * (1 - 0.55 * crack)[:, None]
    c.albedo = mix(c.albedo, colour * 0.5 + 0.42, step(0.25, 0.7, c.edge) * 0.55)
    c.albedo = mix(c.albedo, hexa("5d6b3a") * (0.6 + 0.6 * grain)[:, None], step(0.70, 0.95, c.n[:, 1]) * step(0.45, 0.6, noise(c.p, 6, 2)) * 0.7)
    c.rough = torch.full((len(c.p),), 0.95)


def dimmed(m, share):
    """Takes away light from everything on a model."""
    for part in m.parts:
        def paint(c, before=part.paint):
            before(c)
            c.glow = c.glow * share
        part.paint = paint


# What is left of each crystal when a deposit has been dug at. Below 0.6 its top has been broken off; 0 is gone.
LEFT = {
    3: [1] * 15,
    2: [0.55, 1, 0.42, 1, 0.38, 1, 0.45, 1, 0, 1, 1, 0, 1, 1, 0],
    1: [0.27, 0.32, 0.25, 0.30, 0.75, 0.40, 1, 0.35, 0, 0, 1, 0, 0, 1, 0],
    0: [0.14, 0.18, 0, 0.17, 0.20, 0.26, 0, 0, 0.24, 0, 0, 0, 0, 0, 0],
}


def crystals(m, left):
    """Crystals that broke through the rock, brightest at the roots. The fewer are left, the deeper the hole."""
    m.scale = 3.0, 3.0, 3.0
    m.reach = 1.2
    ring = lambda p: length(p[:, [0, 2]])
    lumps = [(0.24, 0.05, 0.10, 0.125), (-0.10, 0.05, 0.26, 0.135), (-0.27, 0.04, -0.02, 0.120), (-0.05, 0.05, -0.26, 0.135), (0.22, 0.03, -0.20, 0.110), (0.32, 0.0, -0.03, 0.085), (0.12, 0.0, 0.34, 0.080), (-0.30, 0.0, 0.22, 0.085), (-0.28, 0.0, -0.25, 0.080), (0.0, 0.03, 0.0, 0.17)]

    def stones(p):
        d = None
        for k, (x, y, z, r) in enumerate(lumps):
            q = turned(p, (x, y, z), 17 * k, 40 * k, 23 * k)
            cut = torch.stack([q[:, 0].abs(), q[:, 1].abs() * 1.25, q[:, 2].abs(), (q.abs() @ T(0.62, 0.62, 0.62))], 1).amax(1) - r
            d = cut if d is None else smin(d, cut, 0.025)
        if left < 3:
            d = smax(d, (0.13, 0.18, 0.21)[2 - left] - length((p - T(0, 0.20, 0)) * T(1, 1.15, 1)) + 0.03 * noise(p, 16, 2), 0.012)
        return smax(d - 0.03 * noise(p, 7, 3) + 0.012, -p[:, 1], 0.006) * 0.85
    m.part("Body", "Rock", stones, lambda c: (rock(c), over(c, step(0.60, 0.72, noise(c.p, 13, 3)) * step(0.10, 0.03, c.p[:, 1]) * step(0.36, 0.22, ring(c.p)) * 0.9, shine, CRYSTAL * 0.8)), 760, lambda p: 0.016 * noise(p, 18, 4), 150)

    def crystal(x, z, high, r, rx, rz, turn, share, tris=60):
        broken = share < 0.6
        high = high * share
        gem = lambda p: turned(p, (x, 0.0, z), rx, turn, rz)

        def side(q):
            a = q[:, 0], q[:, 0] * 0.5 + q[:, 2] * 0.866, q[:, 0] * 0.5 - q[:, 2] * 0.866
            return torch.stack([a[0].abs(), a[1].abs() * 1.07, a[2].abs() * 0.94], 1).amax(1)

        def shape(p):
            q = gem(p)
            s = side(q)
            if broken:
                rough = 0.05 * (cells(q * T(1, 0.2, 1), 22)[2] - 0.5) + 0.35 * q[:, 0]
                return smax(smax(s - r * 0.86, (q[:, 1] - high + rough) * 0.8, 0.0015), -q[:, 1], 0.002)
            taper = r * (0.80 + 0.22 * (q[:, 1] / high).clamp(0, 1))
            return smax(smax(s - taper, (s * 1.0 + (q[:, 1] - high + 0.35 * q[:, 0]) * 0.55) * 0.86, 0.0015), -q[:, 1], 0.002)

        def paint(c):
            q = gem(c.p)
            t = (q[:, 1] / high).clamp(0, 1)
            first, second, tone = cells(q * T(1, 0.32, 1), 15)
            vein = step(0.10, 0.02, second - first)
            c.albedo = mix(hexa("1648c8").expand(len(c.p), 3), hexa("8cc4ff").expand(len(c.p), 3), 0.65 * t + 0.35 * tone)
            c.albedo = mix(c.albedo, hexa("ffffff").expand(len(c.p), 3), step(0.2, 0.6, c.edge) * 0.6)
            c.rough = 0.12 + 0.25 * noise(c.p, 40, 2)
            c.glow = CRYSTAL * (0.10 + 0.45 * (1 - t) ** 2 + 0.55 * vein + 0.12 * tone)[:, None]
        m.part("Body", "Crystal", shape, paint, tris, lambda p: 0.0035 * cells(gem(p) * T(1, 0.32, 1), 15)[2] + 0.002 * noise(p, 50, 2), density=1.1)
    for k, (x, z, high, r, rx, rz) in enumerate(((0.00, 0.00, 0.520, 0.082, 4, -5), (0.105, 0.075, 0.400, 0.064, 17, -20), (-0.105, 0.070, 0.430, 0.066, 15, 17), (0.075, -0.120, 0.375, 0.062, -20, -14), (-0.095, -0.095, 0.355, 0.056, -19, 20),
                                                    (0.235, -0.020, 0.265, 0.046, -4, -36), (0.02, 0.210, 0.285, 0.048, 32, -3), (-0.235, -0.010, 0.250, 0.044, 0, 34), (-0.02, -0.235, 0.245, 0.044, -35, 5), (0.205, 0.190, 0.190, 0.036, 32, -30), (-0.200, 0.200, 0.180, 0.034, 32, 31), (0.215, -0.215, 0.170, 0.032, -34, -31), (-0.215, -0.190, 0.165, 0.032, -30, 33), (0.335, 0.090, 0.120, 0.025, 10, -30), (-0.10, 0.345, 0.115, 0.024, 26, 12))):
        if LEFT[left][k]:
            crystal(x, z, high, r, rx, rz, 25 * k, LEFT[left][k])
    # Splinters that nobody picked up
    for k in range((5, 9, 7, 0)[left]):
        a, r, size = 0.5 + 2.4 * k, 0.30 + 0.035 * (k % 4), 0.022 + 0.006 * (k * 5 % 3)
        chip = lambda p, a=a, r=r, k=k: turned(p, (r * cos(a), 0.016, r * sin(a)), 35 * k, 67 * k, 80 + 20 * k)

        def glassy(c):
            c.albedo = mix(hexa("1648c8").expand(len(c.p), 3), hexa("8cc4ff").expand(len(c.p), 3), noise(c.p, 30, 2))
            c.rough = torch.full((len(c.p),), 0.15)
            c.glow = CRYSTAL * (0.15 + 0.25 * noise(c.p, 24, 2))[:, None]
        m.part("Body", "Crystal", lambda p, f=chip, s=size: (lambda q: ((q[:, 0].abs() + q[:, 1].abs() * 0.45 + q[:, 2].abs()) - s) * 0.68)(f(p)), glassy, 24)
    if left == 0:
        for part in m.parts:
            def spent(c, before=part.paint, gem=part.material == "Crystal"):
                before(c)
                if gem:  # What is still in there is cloudy and worthless.
                    c.albedo = mix(c.albedo, hexa("6f7176").expand(len(c.p), 3) * (0.7 + 0.6 * noise(c.p, 26, 3))[:, None], torch.full((len(c.p),), 0.93))
                    c.rough = torch.full((len(c.p),), 0.6)
            part.paint = spent
    if left < 3:
        dimmed(m, (0.0, 0.75, 0.9)[left])


@sculpture
def deposit(m):
    crystals(m, 3)


@sculpture
def deposit_2(m):
    crystals(m, 2)


@sculpture
def deposit_1(m):
    crystals(m, 1)


@sculpture
def deposit_0(m):
    crystals(m, 0)


def chitin(c):
    """Banded shell with a wet sheen, going pale and thin towards its rim."""
    r = c.model.reach
    c.albedo = mix(SHELL.expand(len(c.p), 3) * 0.55, hexa("8a4f86").expand(len(c.p), 3), noise(c.p * T(2.2, 1, 1), 13 / r, 3))
    first, second, tone = cells(c.p, 24 / r)
    c.albedo = c.albedo * (0.72 + 0.45 * tone)[:, None]
    c.albedo = c.albedo * (1 - 0.55 * step(0.14, 0.03, second - first))[:, None]
    c.albedo = mix(c.albedo, hexa("d8a6a0").expand(len(c.p), 3), step(0.15, 0.65, c.edge) * 0.75)
    c.rough = 0.22 + 0.35 * noise(c.p, 40 / r, 2)


def shell_relief(p, r=1.0):
    first, second, _ = cells(p, 24 / r)
    return r * (0.007 * step(0.02, 0.22, second - first) + 0.006 * noise(p, 34 / r, 3))


def soft(c):
    """Pale, veined underside."""
    r = c.model.reach
    c.albedo = UNDER * (0.55 + 0.65 * noise(c.p, 17 / r, 3))[:, None]
    c.albedo = mix(c.albedo, hexa("6a2a55").expand(len(c.p), 3), bump(noise(c.p, 9 / r, 2) - 0.5, 0.025) * 0.8)
    c.rough = torch.full((len(c.p),), 0.35)


def sac(c):
    """Something lit, moving under a skin."""
    r = c.model.reach
    inner = noise(c.p, 12 / r, 3)
    c.albedo = mix(hexa("56702a").expand(len(c.p), 3), hexa("e0ff9a").expand(len(c.p), 3), inner)
    c.rough = torch.full((len(c.p),), 0.10)
    c.glow = SAC * (0.12 + 0.80 * step(0.42, 0.72, inner) * (1 - bump(noise(c.p, 9 / r, 2) - 0.5, 0.03)))[:, None]


def claw(c):
    c.albedo = mix(hexa("1d1420").expand(len(c.p), 3), hexa("e8d6b8").expand(len(c.p), 3), step(0.35, 0.75, noise(c.p * T(1, 0.3, 1), 12 / c.model.reach, 2)) * 0.6)
    c.rough = torch.full((len(c.p),), 0.18)


@sculpture
def alien_small(m):
    """Blind, fast, mostly front legs; it runs on four and cuts with two."""
    m.scale = 1.18, 1.25, 1.18
    body = tubes([spline([(-0.30, 0.56, 0, 0.050), (-0.16, 0.60, 0, 0.115), (0.02, 0.62, 0, 0.125), (0.15, 0.70, 0, 0.090), (0.24, 0.80, 0, 0.070)])], 0.04)
    m.part("Body", "Main", body, soft, 320, lambda p: 0.007 * noise(p, 30, 3))
    # Overlapping plates down the back
    for k, (x, y, w, tilt) in enumerate(((0.155, 0.775, 0.125, 38), (0.035, 0.720, 0.165, 14), (-0.095, 0.690, 0.155, -4), (-0.215, 0.640, 0.115, -20))):
        q = lambda p, x=x, y=y, t=tilt: turned(p, (x, y, 0), rz=t)
        lid = lambda p, w=w, q=q: smax(smax(ellipsoid(q(p), (0, -0.05, 0), (0.125, 0.105, w)), -ellipsoid(q(p), (0, -0.080, 0), (0.120, 0.100, w * 0.93)), 0.004), -0.055 - q(p)[:, 1], 0.004)
        m.part("Body", "Main", lid, chitin, 190, shell_relief, 120)
    m.part("Body", "Main", tubes([[(0.09 - 0.115 * k, 0.775 - 0.030 * k, 0, 0.026), (0.00 - 0.125 * k, 0.930 - 0.045 * k, 0, 0.002)] for k in range(4)]), claw, 110, lambda p: 0.004 * torch.sin(p[:, 1] * 180))
    for s in (1, -1):
        m.part("Body", "Main", tubes([[(-0.13, 0.555, s * 0.115, 0.058), (-0.05, 0.560, s * 0.120, 0.050)]]), sac, 70, lambda p: 0.006 * noise(p, 24, 2))
    tail = tubes([spline([(-0.28, 0.57, 0, 0.048), (-0.40, 0.66, 0.02, 0.034), (-0.42, 0.83, 0.03, 0.024), (-0.33, 0.95, 0.02, 0.015)])])
    lash = hanging((-0.29, 0.58, 0), (-0.33, 0.98, 0.02), wide=0.12)
    m.hang("Loose_Tail_1", (-0.29, 0.58, 0))
    m.part("Loose_Tail_1", "Main", tail, chitin, 150, lambda p: 0.007 * torch.sin((p[:, 1] - p[:, 0]) * 110), sway=lash)
    m.part("Loose_Tail_1", "Main", tubes([spline([(-0.345, 0.935, 0.02, 0.026), (-0.27, 0.985, 0.02, 0.022), (-0.18, 0.955, 0.02, 0.002)])]), claw, 50, sway=lash)
    # Head: a long blind shield that splits into three jaws
    crest = lambda p: turned(p, (0.265, 0.900, 0), rz=-18)
    hood = lambda p: smax(ellipsoid(crest(p), (-0.02, 0, 0), (0.225, 0.070, 0.098)), -0.012 - crest(p)[:, 1], 0.006)
    m.part("Body", "Main", hood, chitin, 230, shell_relief, 120, density=1.4)
    m.part("Body", "Main", tubes([[(0.20, 0.880, 0, 0.066), (0.34, 0.840, 0, 0.050)]]), lambda c: (soft(c), over(c, step(0.33, 0.35, c.p[:, 0]), sac)), 90)
    jaws = [spline([(0.30, 0.845, s * 0.045, 0.030), (0.395, 0.800, s * 0.095, 0.024), (0.465, 0.755, s * 0.060, 0.004)]) for s in (1, -1)] + [spline([(0.29, 0.800, 0, 0.030), (0.385, 0.735, 0, 0.022), (0.455, 0.725, 0, 0.003)])]
    m.part("Body", "Main", tubes(jaws, 0.004), claw, 190, lambda p: 0.004 * noise(p, 50, 2), density=1.2)
    pits = [[(0.27 + 0.045 * k, 0.955 - 0.018 * k, s * (0.052 - 0.006 * k), 0.013), (0.275 + 0.045 * k, 0.957 - 0.018 * k, s * (0.052 - 0.006 * k), 0.012)] for k in range(3) for s in (1, -1)]
    m.part("Body", "Main", tubes(pits, 0.001), lambda c: shine(c, SAC), 100, density=1.3)
    # Scythes
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.13, 0.70, s * 0.10))
        arm = tubes([[(0.13, 0.70, s * 0.10, 0.050), (0.09, 0.90, s * 0.235, 0.034)], [(0.09, 0.90, s * 0.235, 0.040), (0.27, 1.02, s * 0.265, 0.030)]], 0.015)
        m.part(node, "Main", arm, chitin, 170, shell_relief)
        blade = spline([(0.25, 1.01, s * 0.265, 0.034), (0.40, 1.02, s * 0.250, 0.034), (0.49, 0.90, s * 0.215, 0.024), (0.50, 0.70, s * 0.175, 0.002)])
        b = tubes([blade])
        m.part(node, "Main", lambda p, b=b, s=s: smax(b(p), (p[:, 2] - s * (0.265 - 0.28 * (1.02 - p[:, 1]).clamp(min=0))).abs() - 0.013, 0.004), claw, 150, lambda p: 0.004 * noise(p, 40, 2), density=1.2)
    # Four legs on two nodes: left and right
    for node, s in (("LegL", -1), ("LegR", 1)):
        m.node(node, (-0.04, 0.58, s * 0.08))
        limbs, feet = [], []
        for x0, x1, x2 in ((0.07, 0.17, 0.215), (-0.16, -0.27, -0.335)):
            limbs += [[(x0, 0.58, s * 0.08, 0.048), (x1, 0.70, s * 0.225, 0.032)], spline([(x1, 0.70, s * 0.225, 0.036), (x1 * 1.08, 0.42, s * 0.285, 0.030), (x2, 0.17, s * 0.270, 0.020)])]
            feet += [[(x2, 0.19, s * 0.270, 0.024), (x2 * 1.05, 0.0, s * 0.285, 0.003)]]
        m.part(node, "Main", tubes(limbs, 0.012), chitin, 380, shell_relief, 120)
        m.part(node, "Main", tubes(feet), claw, 60)


@sculpture
def alien_large(m):
    """A walking hill with a mouth down its front. The small ones grow in the sacs on its back."""
    m.scale = 1.52, 1.66, 1.52
    m.reach = 1.35
    body = tubes([spline([(-0.27, 0.60, 0, 0.130), (-0.12, 0.72, 0, 0.215), (0.04, 0.80, 0, 0.225), (0.16, 0.78, 0, 0.165)]), [(0.03, 0.82, 0.17, 0.125), (0.03, 0.82, -0.17, 0.125)]], 0.06)
    # The mouth opens from chin to belly
    maw = lambda p: length(torch.stack([(p[:, 0] - 0.335) * 0.8, (p[:, 1] - 0.72) * 0.55, p[:, 2] * 1.25], 1)) - 0.125

    def paint(c):
        soft(c)
        inside = step(0.012, -0.004, maw(c.p))
        over(c, inside, lambda k: (setattr(k, "albedo", hexa("7a1640") * (0.4 + 0.9 * noise(k.p, 16, 3))[:, None]), setattr(k, "rough", torch.full((len(k.p),), 0.1))))
        over(c, step(-0.045, -0.065, maw(c.p)), sac)
    m.part("Body", "Main", lambda p: smax(body(p), -maw(p), 0.015), paint, 620, lambda p: 0.010 * noise(p, 22, 3) + 0.006 * torch.sin(p[:, 1] * 90) * step(0.7, 0.5, p[:, 1]), 140)
    fangs = [spline([(0.285, y, s * w, 0.024), (0.365, y - 0.01, s * w * 0.95, 0.018), (0.415, y - 0.03, s * w * 0.35, 0.002)]) for y, w in ((0.90, 0.075), (0.82, 0.115), (0.73, 0.125), (0.64, 0.115), (0.56, 0.080)) for s in (1, -1)]
    m.part("Body", "Main", tubes(fangs, 0.001), claw, 420, lambda p: 0.003 * noise(p, 60, 2), 130, density=1.2)
    # Shell: great overlapping plates, open where the sacs push through
    for k, (x, y, w, h, tilt) in enumerate(((0.120, 0.985, 0.235, 0.135, 26), (-0.015, 0.985, 0.310, 0.150, 4), (-0.175, 0.900, 0.285, 0.150, -20), (-0.300, 0.755, 0.205, 0.130, -44))):
        q = lambda p, x=x, y=y, t=tilt: turned(p, (x, y, 0), rz=t)
        lid = lambda p, w=w, h=h, q=q: smax(smax(ellipsoid(q(p), (0, -0.07, 0), (0.165, h, w)), -ellipsoid(q(p), (0, -0.105, 0), (0.160, h, w * 0.93)), 0.004), -0.085 - q(p)[:, 1] - 0.022 * torch.sin(q(p)[:, 2] * 42), 0.005)
        m.part("Body", "Main", lid, chitin, 260, lambda p: shell_relief(p, 1.35), 130)
    for x, y, z, r in ((-0.115, 1.055, 0.115, 0.082), (-0.10, 1.050, -0.135, 0.070), (-0.245, 0.930, 0.015, 0.088), (0.030, 1.085, -0.015, 0.066), (-0.225, 0.885, -0.180, 0.056), (-0.235, 0.880, 0.190, 0.060)):
        m.part("Body", "Main", lambda p, a=(x, y, z), r=r: ellipsoid(p, a, (r, r * 1.12, r)), sac, 90, lambda p: 0.010 * noise(p, 18, 3))
    horns = [spline([(0.17, 1.01, s * 0.08, 0.044), (0.29, 1.12, s * 0.15, 0.034), (0.43, 1.12, s * 0.17, 0.018), (0.52, 1.04, s * 0.15, 0.002)]) for s in (1, -1)] + [spline([(0.20, 1.00, 0, 0.036), (0.31, 1.045, 0, 0.026), (0.40, 1.010, 0, 0.002)])]
    m.part("Body", "Main", tubes(horns, 0.004), claw, 230, lambda p: 0.006 * torch.sin(p[:, 0] * 130))
    pits = [[(0.262 + 0.012 * k, 0.985 - 0.035 * k, s * (0.050 + 0.030 * k), 0.017), (0.268 + 0.012 * k, 0.985 - 0.035 * k, s * (0.050 + 0.030 * k), 0.015)] for k in range(3) for s in (1, -1)]
    m.part("Body", "Main", tubes(pits, 0.001), lambda c: shine(c, SAC), 90, density=1.3)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.05, 0.84, s * 0.27))
        limb = tubes([[(0.05, 0.84, s * 0.27, 0.105), (0.06, 0.70, s * 0.42, 0.082)], [(0.06, 0.70, s * 0.42, 0.086), (0.22, 0.46, s * 0.40, 0.092)], [(0.22, 0.46, s * 0.40, 0.092), (0.29, 0.34, s * 0.37, 0.088)]], 0.03)
        m.part(node, "Main", limb, soft, 240, lambda p: 0.009 * noise(p, 24, 3))
        guard = lambda p, s=s: turned(p, (0.13, 0.64, s * 0.455), rx=-s * 14, rz=-34)
        m.part(node, "Main", lambda p, g=guard: smax(ellipsoid(g(p), (0, 0, 0), (0.085, 0.215, 0.070)), -9 * torch.ones(len(p)), 0.001), chitin, 170, lambda p: shell_relief(p, 1.35))
        hooks = [spline([(0.30, 0.34, s * (0.37 + 0.055 * k), 0.040), (0.42, 0.29, s * (0.37 + 0.075 * k), 0.034), (0.47, 0.16, s * (0.36 + 0.070 * k), 0.020), (0.43, 0.05, s * (0.35 + 0.060 * k), 0.002)]) for k in (-1, 0, 1)]
        m.part(node, "Main", tubes(hooks, 0.004), claw, 260, lambda p: 0.005 * noise(p, 34, 2))
    for node, s in (("LegL", -1), ("LegR", 1)):
        m.node(node, (-0.10, 0.56, s * 0.16))
        limbs, feet = [], []
        for x0, x1, x2, z in ((-0.02, 0.05, 0.02, 0.235), (-0.22, -0.30, -0.33, 0.270)):
            limbs += [[(x0, 0.58, s * 0.15, 0.115), (x1, 0.36, s * z, 0.088)], [(x1, 0.34, s * z, 0.086), (x2, 0.08, s * z, 0.066)]]
            feet += [[(x2 + 0.03, 0.050, s * z + 0.045 * k, 0.036), (x2 + 0.125 - 0.02 * abs(k), 0.004, s * z + 0.075 * k, 0.003)] for k in (-1, 0, 1)]
        f = tubes(limbs, 0.03)
        m.part(node, "Main", lambda p, f=f: smax(f(p), 0.004 - p[:, 1], 0.006), lambda c: (chitin(c), over(c, step(0.36, 0.44, c.p[:, 1]), soft)), 330, lambda p: shell_relief(p, 1.35), 120)
        m.part(node, "Main", tubes(feet, 0.002), claw, 170)
