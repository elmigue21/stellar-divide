"""Neutral things that belong to nobody: Corepower in the ground, the Worldcore, the beacons of a vanished people and a creature's nest."""
from math import cos, pi, sin

import torch

from .human_expansion import HOT, MAGENTA, VIOLET, gem
from .human_vanguard import TEAM, at
from .sculpt import (FIBRE, METAL, T, block, bump, cells, cylinder, ellipsoid, hexa, length, made_of, metal, mix, noise, over, sculpture, shine, smax, smin,
                     spline, step, tubes, turned, weathered)
from .wild import dimmed
from .wild_beasts import AMBER, blade, carapace, plated, resin

BASALT, STONE, BRONZE, SIGN = (hexa(c) for c in ("322d38", "566064", "a87a36", "ffeec0"))
flat = lambda p: length(p[:, [0, 2]])
way = lambda p: torch.atan2(p[:, 2], p[:, 0])


def charred(c, colour=BASALT):
    """Near-black rock with ashen edges."""
    grain = noise(c.p, 11 / c.model.reach, 4)
    c.albedo = colour * (0.45 + 0.95 * grain)[:, None]
    c.albedo = c.albedo * (1 - 0.6 * bump(noise(c.p * T(1, 0.6, 1), 7 / c.model.reach, 2) - 0.5, 0.02))[:, None]
    c.albedo = mix(c.albedo, hexa("8b8398").expand(len(c.p), 3), step(0.20, 0.7, c.edge) * 0.6)
    c.rough = torch.full((len(c.p),), 0.93)


def plasma(c, hot, scale=9.0):
    """Corepower: deep violet through magenta to nearly white where hot is 1."""
    swirl = noise(c.p + 0.10 * noise(c.p, scale, 2)[:, None], scale, 4)
    threads = bump(noise(c.p * T(1, 0.5, 1), scale * 1.7, 2) - 0.5, 0.022)
    heat = (hot + 0.75 * (swirl - 0.5) + 0.35 * threads).clamp(0, 1)
    shine(c, VIOLET)
    c.glow = mix(mix(hexa("4a08a8").expand(len(c.p), 3), hexa("c02cff").expand(len(c.p), 3), step(0.10, 0.50, heat)), HOT.expand(len(c.p), 3), step(0.55, 1.0, heat))


def crater(m, left):
    """A crater of cracked black rock with Corepower welling up through it, until it runs dry."""
    swell = (0, 0.66, 0.84, 1)[left]
    m.scale = 3.0, 3.0, 3.0
    m.reach = 1.2
    seams = lambda p: (lambda c: c[1] - c[0])(cells(torch.stack([p[:, 0], p[:, 1] * 0.15, p[:, 2]], 1) + 0.035 * noise(p, 9, 2)[:, None], 6.5))
    edge = lambda p: 0.425 + 0.030 * torch.sin(way(p) * 5 + 1) + 0.016 * torch.sin(way(p) * 11)

    def ground(p):
        r = flat(p)
        high = 0.105 * step(0.44, 0.24, r) - 0.060 * step(0.19, 0.10, r) + 0.030 * (noise(p * T(1, 0, 1), 8, 3) - 0.4)
        if left < 3:
            high = (high - 0.018 * (3 - left) * step(0.26, 0.12, r)).clamp(min=0.006)
        return smax(smax((p[:, 1] - high) * 0.80, r - edge(p), 0.03), -0.02 - p[:, 1], 0.004)

    def crust(c):
        charred(c)
        near = step(0.44, 0.14, flat(c.p))
        crack = step(0.030 + 0.075 * near, 0.012 + 0.030 * near, seams(c.p)) * step(0.02, 0.05, c.p[:, 1])
        c.glow = mix(hexa("7a18e8").expand(len(c.p), 3), hexa("f07cff").expand(len(c.p), 3), near) * (crack * (0.35 + 0.75 * near))[:, None]
        c.glow = c.glow + VIOLET * (0.28 * step(0.24, 0.12, flat(c.p)))[:, None]
    m.part("Body", "Rock", ground, crust, 1300, lambda p: 0.022 * step(0.0, 0.16, seams(p)) + 0.010 * noise(p, 22, 3), 170, 1.1)
    # The well: a swell of light that bulges and breaks
    blobs = [(0, 0.055, 0, 0.115), (0.055, 0.100, 0.030, 0.070), (-0.050, 0.095, 0.045, 0.062), (0.005, 0.130, -0.030, 0.066), (-0.055, 0.080, -0.060, 0.056), (0.085, 0.070, -0.055, 0.050), (0.012, 0.185, 0.004, 0.036)]

    def well(p):
        d = None
        for x, y, z, r in blobs:
            b = length(p - T(x * swell, y * swell - 0.060 * (1 - swell), z * swell)) - r * swell
            d = b if d is None else smin(d, b, 0.05)
        return d
    if left:
        m.part("Body", "Core", well, lambda c: plasma(c, step(0.02, 0.17, c.p[:, 1]) * 0.75 + 0.1, 12), 520, lambda p: 0.012 * noise(p, 16, 3), 140, 1.3)
    # Slabs heaved up round it
    for n, (a, r, high, wide, lean) in enumerate(((0.2, 0.235, 0.150, 0.085, 30), (0.95, 0.225, 0.105, 0.070, 38), (1.75, 0.240, 0.190, 0.080, 26), (2.55, 0.225, 0.120, 0.075, 40), (3.3, 0.245, 0.165, 0.090, 28), (4.05, 0.225, 0.100, 0.070, 42), (4.75, 0.240, 0.175, 0.078, 30), (5.55, 0.230, 0.115, 0.066, 36))):
        place = lambda p, a=a, r=r, l=lean: turned(turned(p, (r * cos(a), 0.030, r * sin(a)), 0, -a * 180 / pi, 0), (0, 0, 0), 0, 0, -l)

        def slab(p, f=place, high=high, wide=wide, n=n):
            q = f(p)
            top = high * (0.80 + 0.30 * torch.sin(q[:, 2] * 38 + n * 2)) + 0.4 * q[:, 0]
            return smax(smax(q[:, 0].abs() - 0.030 + 0.05 * q[:, 1], q[:, 2].abs() - wide + 0.16 * q[:, 1], 0.006), smax(q[:, 1] - top, -0.07 - q[:, 1], 0.006), 0.006) * 0.85

        def paint(c, f=place):
            charred(c, BASALT * 1.25)
            q = f(c.p)
            inside = step(-0.005, -0.024, q[:, 0])
            first, second, _ = cells(c.p, 11)
            c.glow = MAGENTA * (inside * (0.40 * step(0.13, 0.02, q[:, 1]) + 0.8 * step(0.10, 0.03, second - first)))[:, None]
        m.part("Body", "Rock", slab, paint, 110, lambda p: 0.014 * noise(p, 20, 4), 110)
    for n, (a, r, high, thick, lean) in enumerate(((0.58, 0.290, 0.150, 0.030, 26), (0.75, 0.330, 0.090, 0.021, 38), (2.15, 0.295, 0.165, 0.032, 22), (3.72, 0.300, 0.140, 0.029, 28), (3.95, 0.340, 0.085, 0.020, 40), (5.15, 0.300, 0.150, 0.030, 24), (5.30, 0.345, 0.080, 0.019, 40))):
        if left == 0 or n % 3 and left < 2 or n % 3 == 1 and left < 3:
            continue  # taken
        gem(m, r * cos(a), r * sin(a), high, thick, lean * sin(a), -lean * cos(a), 25 * n, 0.045)
    for n in range(9):
        a, r, size = 0.4 + 0.7 * n, 0.385 + 0.030 * (n * 7 % 3 - 1), 0.030 + 0.008 * (n * 5 % 3)
        stone = lambda p, a=a, r=r, s=size, n=n: turned(p, (r * cos(a), 0.012, r * sin(a)), 31 * n, 50 * n, 17 * n)
        m.part("Body", "Rock", lambda p, f=stone, s=size: smax(f(p).abs().amax(1) - s, f(p).abs() @ T(0.6, 0.6, 0.6) - s, 0.006), charred, 34, lambda p: 0.010 * noise(p, 24, 3))
    if left < 3:
        dimmed(m, (0.0, 0.50, 0.80)[left])


@sculpture
def core_deposit(m):
    crater(m, 3)


@sculpture
def core_deposit_2(m):
    crater(m, 2)


@sculpture
def core_deposit_1(m):
    crater(m, 1)


@sculpture
def core_deposit_0(m):
    crater(m, 0)


def old_stone(c, colour=STONE):
    """Stone worn by ages: blotched, streaked and pale along the edges."""
    broad, fine = noise(c.p, 6 / c.model.reach, 3), noise(c.p, 42 / c.model.reach, 3)
    c.albedo = colour * (0.50 + 0.55 * broad + 0.30 * fine)[:, None]
    c.albedo = mix(c.albedo, hexa("39483f") * (0.6 + 0.8 * fine)[:, None], step(0.52, 0.70, noise(c.p * T(1, 0.35, 1), 9 / c.model.reach, 3)) * 0.55)
    c.albedo = mix(c.albedo, hexa("c9cdc4").expand(len(c.p), 3), step(0.2, 0.7, c.edge) * 0.55)
    c.rough, c.metal = torch.full((len(c.p),), 0.9), torch.zeros(len(c.p))


def bronze(c):
    metal(c, BRONZE, 0.7, 0.9)
    c.albedo = mix(c.albedo, hexa("4f8a78") * (0.6 + 0.6 * noise(c.p, 60, 2))[:, None], step(0.55, 0.72, noise(c.p, 12 / c.model.reach, 3)) * 0.7)


def signs(u, v, size):
    """Letters nobody can read, in a row along u: 1 on their strokes. v runs across the row."""
    n = torch.floor(u / size)
    x, y = (u / size - n - 0.5), v / size
    from .sculpt import scatter
    a, b, d = scatter(n), scatter(n + 11), scatter(n + 23)
    inside = (x.abs() < 0.36) * (y.abs() < 0.62)
    lines = torch.stack([bump(x + 0.25 - 0.5 * (a > 0.5), 0.075), bump(y - 0.45 + 0.9 * b, 0.075), bump(x * 0.8 + (y - 0.2 + 0.4 * d) * (1 - 2.0 * (b > 0.5)), 0.080) * (d > 0.3)], 1).amax(1)
    return step(0.35, 0.65, lines) * inside


def broken_ring(m, left):
    """A violet sun in the ring its makers built for it, long since broken. It burns down to a cinder."""
    size = (0.42, 0.62, 0.82, 1)[left]
    m.scale = 3.0, 3.0, 3.0
    m.reach = 1.25
    heart = T(0, 0.700, 0)
    # Foot: two worn round steps, split by the light under them
    seams = lambda p: (lambda c: c[1] - c[0])(cells(torch.stack([p[:, 0], p[:, 1] * 0.10, p[:, 2]], 1) + 0.03 * noise(p, 7, 2)[:, None], 5.0))

    def foot(p):
        r = flat(p) + 0.018 * (noise(p, 9, 3) - 0.5)
        low = smax(r - 0.445, p[:, 1] - 0.055, 0.010)
        return smax(torch.minimum(low, smax(r - 0.300, p[:, 1] - 0.110, 0.010)), -smax(r - 0.150, 0.060 - p[:, 1], 0.006), 0.006)

    def paved(c):
        old_stone(c, STONE * 0.85)
        near = step(0.46, 0.12, flat(c.p))
        crack = step(0.055, 0.020, seams(c.p)) * step(0.28, 0.42, noise(c.p, 4, 2) + 0.25 * near)
        ring = bump(flat(c.p) - 0.225, 0.034) * (c.n[:, 1] > 0.6)
        over(c, step(0.028, 0.024, (flat(c.p) - 0.225).abs()) * step(0.5, 0.7, c.n[:, 1]), bronze)
        text = signs(way(c.p) * 0.225, flat(c.p) - 0.225, 0.0337) * (ring > 0.3)
        c.glow = MAGENTA * (crack * (0.35 + 0.7 * near) + 0.85 * text)[:, None] + VIOLET * (0.30 * step(0.18, 0.12, flat(c.p)))[:, None]
    m.part("Body", "Stone", foot, paved, 1100, lambda p: 0.016 * step(0.0, 0.10, seams(p)) + 0.005 * noise(p, 26, 3), 170, 1.1)
    m.part("Body", "Core", lambda p: ellipsoid(p, (0, 0.050, 0), (0.148, 0.050, 0.148)), lambda c: plasma(c, step(0.15, 0.0, flat(c.p)) * 0.8, 12), 160, None, 90)
    # The heart, with tongues of its own light reaching out
    def sun(p):
        q = p - heart
        d = length(q)
        u = q / d.clamp(min=0.01)[:, None]
        return (d - 0.142 * size - 0.040 * size * (noise(u, 2.6, 3) - 0.45) - 0.020 * size * noise(u, 7, 2)) * 0.75

    def burning(c):
        q = c.p - heart
        flares = bump(noise(q * T(1, 0.6, 1), 13, 3) - 0.5, 0.045)
        plasma(c, 0.62 + 0.45 * flares + 0.12 * c.n[:, 1], 9)
    m.part("Body", "Core", sun, burning, 700, None, 130, 1.5)
    # Splinters of the first crystal, circling
    for n in range(0, 11, (11, 4, 2, 1)[left]):
        a, tilt = 2 * pi * n / 11, (n * 5 % 7 - 3) / 3
        r, high = 0.232 + 0.022 * (n % 3), 0.034 + 0.014 * (n * 3 % 4)
        here = lambda p, a=a, r=r, t=tilt, n=n: turned(p, (r * cos(a), 0.700 + 0.105 * t, r * sin(a)), 40 * n, 70 * n, 20 + 55 * t)
        shard = lambda p, f=here, h=high: (lambda q: smax((q[:, 0].abs() * 1.1 + q[:, 1].abs() * 0.30 + q[:, 2].abs() * 0.55) * 0.82 - h * 0.27, (q[:, 0].abs() * 0.4 + q[:, 1].abs() * 0.30 + q[:, 2].abs() * 1.1) * 0.82 - h * 0.27, 0.001))(f(p))

        def dark(c):
            c.albedo = mix(hexa("2a1246").expand(len(c.p), 3), hexa("c79bff").expand(len(c.p), 3), step(0.2, 0.8, c.edge) * 0.8 + 0.25 * noise(c.p, 30, 2))
            c.rough = torch.full((len(c.p),), 0.15)
            c.glow = MAGENTA * (0.20 + 0.75 * step(0.15, 0.9, ((heart - c.p) / length(heart - c.p)[:, None] * c.n).sum(1)))[:, None]
        m.part("Body", "Core", shard, dark, 36, None, 100, 1.2)
    # The ring, in five pieces that have drifted apart
    big, wide, deep = 0.368, 0.034, 0.052
    for n, (a0, a1, slip) in enumerate(((0.10, 1.75, (0, 0, 0)), (1.98, 2.62, (-0.008, 0.026, 0.006)), (2.86, 4.10, (0, -0.010, 0)), (4.26, 4.62, (0.010, 0.030, -0.012)), (4.86, 6.08, (0.004, 0.006, 0)))):
        half, mid = (a1 - a0) / 2, (a0 + a1) / 2
        place = lambda p, s=slip, n=n: turned(p - T(*s), (0, 0.700, 0), 24 + (n % 2) * 5, 0, 13)

        def turnof(q, mid=mid):
            return torch.atan2(torch.sin(way(q) - mid), torch.cos(way(q) - mid))

        def piece(p, f=place, half=half, t=turnof):
            q = f(p)
            r = flat(q) - big
            ends = (t(q).abs() - half) * big + 0.030 * (noise(q, 30, 2) - 0.5) + 0.35 * r.abs() - 0.01
            box = smax(smax(r.abs() - wide, q[:, 1].abs() - deep, 0.004), (r.abs() + q[:, 1].abs() - wide - deep + 0.026) * 0.7071, 0.004)
            return smax(box, ends, 0.005)

        def paint(c, f=place, t=turnof):
            q = f(c.p)
            r, y = flat(q) - big, q[:, 1]
            old_stone(c, STONE * 1.05)
            rails = torch.maximum(step(0.008, 0.006, (y.abs() - 0.034).abs()) * step(0.018, 0.022, r.abs()), step(0.009, 0.007, (r.abs() - 0.014).abs()) * step(0.040, 0.044, y.abs()))
            over(c, rails, bronze)
            blocks = bump(torch.sin(way(q) * 9), 0.05)
            c.albedo = c.albedo * (1 - 0.6 * blocks)[:, None]
            text = signs(way(q) * big, y, 0.0420) * step(0.024, 0.028, r.abs())
            c.glow = mix(MAGENTA.expand(len(c.p), 3), HOT.expand(len(c.p), 3), text * 0.4) * (text * 1.0)[:, None]
            c.glow = c.glow + VIOLET * (0.35 * step(-0.020, -0.034, r) * noise(q, 12, 2))[:, None]
        m.part("Body", "Stone", piece, paint, round(120 + 330 * half), lambda p, f=place: 0.004 * noise(p, 34, 3) - 0.004 * bump(torch.sin(way(f(p)) * 9), 0.05), 150, 1.2)
    # Four pillars that lean in like the fingers of a hand
    for n in range(4):
        a = pi / 4 + pi / 2 * n
        f = lambda p, a=a: turned(p, (0, 0, 0), 0, -a * 180 / pi, 0)
        broken = 0.86 if n == 2 else 1.0
        horn = tubes([spline([(0.355, 0.030, 0, 0.060), (0.405, 0.170, 0, 0.050), (0.400, 0.320, 0, 0.039), (0.340 if n != 2 else 0.375, 0.460 * broken, 0, 0.020 if n != 2 else 0.032)], 5)], 0.004)
        square = lambda p, f=f: f(p) * T(1, 1, 1.0)

        def paint(c, f=f):
            old_stone(c, STONE * 0.95)
            y = c.p[:, 1]
            over(c, step(0.014, 0.011, torch.stack([(y - 0.115).abs(), (y - 0.290).abs()], 1).amin(1)), bronze)
            q = f(c.p)
            line = step(0.0075, 0.005, q[:, 2].abs()) * step(0.140, 0.145, y) * step(0.420, 0.410, y) * ((y - 0.290).abs() > 0.020)
            c.glow = MAGENTA * line[:, None]
        m.part("Body", "Stone", lambda p, h=horn, f=square: h(f(p)), paint, 210, lambda p, f=f: 0.007 * noise(p * T(1, 0.5, 1), 22, 3) - 0.005 * step(0.0075, 0.005, f(p)[:, 2].abs()), 130)
        m.part("Body", "Stone", lambda p, f=f: block(f(p) - T(0.355, 0.070, 0), (0.066, 0.055, 0.074), 0.024, (0.15, 0.15)), lambda c: old_stone(c, STONE * 0.8), 60, lambda p: 0.006 * noise(p, 26, 3))
    if left == 0:
        for part in m.parts:
            if part.material == "Core":
                part.paint = charred
    if left < 3:
        dimmed(m, (0.0, 0.45, 0.75)[left])


@sculpture
def worldcore(m):
    broken_ring(m, 3)


@sculpture
def worldcore_2(m):
    broken_ring(m, 2)


@sculpture
def worldcore_1(m):
    broken_ring(m, 1)


@sculpture
def worldcore_0(m):
    broken_ring(m, 0)


@sculpture
def ancient_beacon(m):
    """The obelisk of a vanished people, whose plates take the colour of whoever holds it."""
    m.scale = 3.0, 3.0, 3.0
    m.reach = 1.2
    # Three worn steps, a corner broken off here and there
    for n, (half, low, high) in enumerate(((0.420, -0.01, 0.045), (0.315, 0.035, 0.092), (0.220, 0.085, 0.145))):
        def stair(p, h=half, a=low, b=high, n=n):
            d = smax(smax(torch.maximum(p[:, 0].abs(), p[:, 2].abs()) - h, (p[:, 0].abs() + p[:, 2].abs()) * 0.7071 - h * 1.12, 0.006), (p[:, 1] - (a + b) / 2).abs() - (b - a) / 2, 0.007)
            bite = [length(p - T(h * 1.02, b, -h * 0.55)) - 0.075, length(p - T(-h * 0.62, b, h * 1.03)) - 0.060]
            return smax(d, -bite[n % 2] + 0.02 * noise(p, 16, 2), 0.008)

        def paint(c, h=half, b=high, n=n):
            old_stone(c, STONE * (0.85 + 0.08 * n))
            u, v = c.p[:, 0], c.p[:, 2]
            joints = torch.maximum(bump((u / 0.140 + 0.5 * n) % 1 - 0.5, 0.020), bump((v / 0.140 + 0.5 * n) % 1 - 0.5, 0.020))
            c.albedo = c.albedo * (1 - 0.55 * joints)[:, None]
            side = torch.where(u.abs() > v.abs(), v, u)
            text = signs(side, c.p[:, 1] - b + 0.027, 0.036) * (c.n[:, 1].abs() < 0.4) * (n > 0)
            c.glow = SIGN * (0.85 * text)[:, None]
        m.part("Body", "Stone", stair, paint, 170, lambda p: 0.006 * noise(p, 24, 3), 140)
    # Broad plates let into the lowest steps, one towards each side
    for n in range(4):
        f = at(0, 0, 0, ry=90 * n)
        m.part("Body", "Team", lambda p, f=f: block(f(p) - T(0.367, 0.046, 0), (0.034, 0.008, 0.130), 0.010), lambda c: weathered(c, TEAM, 0.35), 40)
        m.part("Body", "Metal", lambda p, f=f: block(f(p) - T(0.367, 0.044, 0), (0.044, 0.007, 0.142), 0.010), bronze, 40)
    # The shaft
    low, high = 0.135, 0.930
    width = lambda y: 0.128 - 0.074 * ((y - low) / (high - low)).clamp(0, 1)
    face = lambda p: torch.maximum(p[:, 0].abs(), p[:, 2].abs())
    other = lambda p: torch.minimum(p[:, 0].abs(), p[:, 2].abs())

    def shaft(p):
        w = width(p[:, 1])
        return smax(smax(face(p) - w, (p[:, 0].abs() + p[:, 2].abs() - 2 * w + 0.030) * 0.7071, 0.004), (p[:, 1] - (low + high) / 2).abs() - (high - low) / 2, 0.006) * 0.97

    def carved(c):
        old_stone(c, STONE)
        y, w = c.p[:, 1], width(c.p[:, 1])
        frame = step(0.0, 0.004, other(c.p) - w * 0.56) * step(w * 0.70, w * 0.66, other(c.p)) * step(0.220, 0.225, y) * step(0.880, 0.875, y)
        c.glow = SIGN * (0.95 * frame * step(0.3, 0.6, 0.8 + 0.2 * torch.sin(y * 60)))[:, None]
        c.albedo = mix(c.albedo, SIGN.expand(len(c.p), 3), frame * 0.8)
    m.part("Body", "Stone", shaft, carved, 260, lambda p: 0.004 * noise(p, 28, 3), 150)
    for n in range(4):  # the long panels
        f = at(0, 0, 0, ry=90 * n)

        def panel(p, f=f):
            q = f(p)
            y, w = q[:, 1], width(q[:, 1])
            return smax(smax((q[:, 0] - w).abs() - 0.008, q[:, 2].abs() - w * 0.54, 0.003), torch.maximum(y - 0.865, 0.235 - y) + 0.6 * q[:, 2].abs(), 0.003)

        def lit(c, f=f):  # bright and clean, so that the colour carries far
            q = f(c.p)
            made_of(c, None)
            rows = signs(q[:, 1], q[:, 2], 0.060)
            c.albedo = TEAM * (0.90 + 0.12 * noise(c.p, 12, 2) - 0.45 * rows)[:, None]
            c.rough = torch.full((len(c.p),), 0.30)
        m.part("Body", "Team", panel, lit, 50, lambda p, f=f: -0.003 * signs(f(p)[:, 1], f(p)[:, 2], 0.060), 140, 1.2)
        # Banner plates standing out from the corners, hung from bronze arms
        g = at(0, 0, 0, ry=90 * n + 45)
        cut = lambda q: torch.stack([(q[:, 0] - 0.180).abs() - 0.062, q[:, 1] - 0.850, 0.520 - q[:, 1] + 1.1 * (q[:, 0] - 0.180).abs()], 1)
        m.part("Body", "Team", lambda p, g=g, cut=cut: smax(cut(g(p)).amax(1) * 0.85, g(p)[:, 2].abs() - 0.011, 0.003), lambda c, g=g, cut=cut: (
            weathered(c, TEAM, 0.35), setattr(c, "albedo", c.albedo * (1 - 0.40 * step(-0.012, -0.009, cut(g(c.p)).amax(1)))[:, None])), 60, None, 130)
        arm = tubes([[(0.055, 0.800, 0, 0.018), (0.125, 0.872, 0, 0.015), (0.262, 0.872, 0, 0.012)], [(0.262, 0.872, 0, 0.012), (0.285, 0.915, 0, 0.003)]], 0.006)
        m.part("Body", "Metal", lambda p, g=g, arm=arm: arm(g(p)), bronze, 80, None, 130)
    for y, thick in ((0.180, 0.022), (0.905, 0.020)):  # collars
        m.part("Body", "Metal", lambda p, y=y, t=thick: smax(smax(face(p) - width(p[:, 1]) - 0.014, (p[:, 0].abs() + p[:, 2].abs() - 2 * width(p[:, 1]) - 0.004) * 0.7071, 0.004), (p[:, 1] - y).abs() - t, 0.005), bronze, 110, None, 120)
    # The point, floating free over a well of light
    m.part("Body", "Stone", lambda p: ellipsoid(p, (0, 0.945, 0), (0.036, 0.030, 0.036)), lambda c: shine(c, SIGN), 60)
    point = lambda p: smax((face(p) + 0.42 * (p[:, 1] - 1.170)) * 0.92, (face(p) - 0.9 * (p[:, 1] - 0.985)) * 0.74, 0.003)

    def capped(c):
        bronze(c)
        over(c, step(0.012, 0.009, (c.p[:, 1] - 1.075).abs()), shine, SIGN)
    m.part("Body", "Metal", point, capped, 90, None, 110, 1.2)
    # Low stones at the corners, one of them fallen
    for n, (x, z, tall, lean) in enumerate(((0.335, 0.335, 0.200, 4), (0.340, -0.330, 0.150, -6), (-0.335, -0.335, 0.215, 5), (-0.330, 0.330, 0.090, 10))):
        f = at(x, 0.020, z, rx=lean, ry=45, rz=-lean)

        def stub(p, f=f, tall=tall):
            q = f(p)
            return smax(block(q - T(0, tall / 2, 0), (0.036, tall / 2, 0.050), 0.014, (0.06, 0.06)), q[:, 1] - tall + 0.5 * q[:, 2].abs(), 0.006)

        def paint(c, f=f):
            old_stone(c, STONE * 0.9)
            q = f(c.p)
            c.glow = SIGN * (0.8 * signs(q[:, 1], q[:, 2], 0.040) * (c.n[:, 1].abs() < 0.5))[:, None]
        m.part("Body", "Stone", stub, paint, 70, lambda p: 0.006 * noise(p, 24, 3))


@sculpture
def alien_nest(m):
    """The Hive Swarm's nest: a mound of dark resin gripping a clutch of glowing eggs."""
    m.scale = 1.60, 1.52, 1.60
    m.reach = 1.5
    brown = carapace(hexa("38231c"), hexa("e08a4a"), AMBER, 0.30)
    brim = lambda p: 0.80 + 0.055 * torch.sin(way(p) * 7 + 1) + 0.03 * torch.sin(way(p) * 13)

    def mound(p):  # folds of resin running down from the middle
        r, a = flat(p), way(p)
        fold = torch.sin(a * 11 + 2.2 * torch.sin(a * 3) + 5 * r)
        high = 0.56 * step(1.02, 0.12, r / brim(p)) + 0.040 * fold * step(0.05, 0.35, r)
        return smax((p[:, 1] - high) * 0.55, r - brim(p), 0.04)
    m.part("Body", "Main", mound, brown, 1250, lambda p: 1.4 * plated(p / 1.4) + 0.010 * noise(p, 12, 3), 150)
    net = lambda p: -0.013 * step(0.10, 0.02, cells(p, 9 / 1.5)[1] - cells(p, 9 / 1.5)[0])

    def egg(x, y, z, r, tall, tris, tilt=0.0, yaw=0.0):
        f = lambda p: turned(p, (x, y, z), 0, yaw, tilt)
        m.part("Body", "Main", lambda p: ellipsoid(f(p), (0, 0, 0), (r, tall, r)), lambda c: (resin(c), setattr(c, "glow", (c.glow * 1.3).clamp(0, 1))), tris, net, 120, 1.2)
    egg(0.0, 0.700, 0.0, 0.365, 0.440, 520)
    for a, r, y, size in ((0.45, 0.480, 0.300, 0.215), (1.75, 0.500, 0.270, 0.190), (2.85, 0.470, 0.330, 0.225), (4.05, 0.500, 0.260, 0.185), (5.20, 0.480, 0.310, 0.210)):
        egg(r * cos(a), y, r * sin(a), size, size * 1.18, 190, -18, -a * 180 / pi)
    for n, (a, r, size) in enumerate(((0.05, 0.760, 0.090), (0.95, 0.735, 0.110), (1.25, 0.820, 0.070), (2.30, 0.760, 0.100), (3.40, 0.770, 0.095), (3.65, 0.830, 0.065), (4.65, 0.755, 0.110), (5.80, 0.760, 0.080))):
        egg(r * cos(a), size * 0.75, r * sin(a), size, size * 1.15, 74)
    # Ribs that grip the great egg, and thorns like those on the Swarm's back
    for n in range(7):
        a = 2 * pi * n / 7 + 0.12
        reach = 1.17 + 0.05 * (n * 3 % 4 - 1.5)
        at_ = lambda r, y, w, d=0.0, a=a: (r * cos(a + d), y, r * sin(a + d), w)
        blade(m, "Body", [at_(0.760, 0.02, 0.070), at_(0.660, 0.360, 0.066, 0.05), at_(0.450, 0.760, 0.050, 0.10), at_(0.330, 1.010, 0.034, 0.13), at_(0.215, reach, 0.002, 0.20)], brown, None, (1, 1, 1), 150)
    for n, b in enumerate((1.15, 2.15, 2.40, 3.35, 4.45, 4.85, 5.80, 6.10)):  # between the eggs
        out = lambda r, y, w, b=b: (r * cos(b), y, r * sin(b), w)
        blade(m, "Body", [out(0.600, 0.200, 0.055), out(0.740, 0.340, 0.040), out(0.830, 0.560 - 0.06 * (n % 3), 0.002)], brown, None, (1, 1, 1), 60)
    strands = [spline([(0.36 * cos(a), 0.60 + 0.10 * sin(3 * a), 0.36 * sin(a), 0.024), (0.375 * cos(a + 0.45), 0.72, 0.375 * sin(a + 0.45), 0.017), (0.330 * cos(a + 0.9), 0.90 + 0.05 * cos(2 * a), 0.330 * sin(a + 0.9), 0.012)], 4) for a in (0.4, 1.7, 3.0, 4.4, 5.6)]
    m.part("Body", "Main", tubes(strands, 0.01), brown, 260, None, 130)
