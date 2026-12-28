"""The humans' worker: a small rover with a cab, a cargo bed and a claw on a folding arm."""
import torch

from .human_vanguard import GUN, PLATE, TEAM, UNDER, Power, at, slats
from .sculpt import T, along, block, bump, cylinder, hexa, hanging, length, metal, over, sculpture, shine, smax, step, tubes, weathered

AMBER, AZURE, GLASS, LAMP = hexa("ffae2e"), hexa("2f6fc4"), hexa("1f78d8"), hexa("5cc0ff")
AXLE, TYRE = 0.19, 0.19


def wheel(m, name, x, s):
    """A fat tyre with chunky tread on a steel and blue hub, turning about its own centre."""
    z = s * 0.335
    m.node(name, (x, AXLE, z))
    centre = T(x, AXLE, z)
    out = lambda p: length((p - centre)[:, :2])
    turn = lambda p: torch.atan2(p[:, 1] - AXLE, p[:, 0] - x)
    wide = lambda p: (p[:, 2] - z) * s
    lugs = lambda p: step(-0.25, 0.25, torch.sin(turn(p) * 16 + 3.1416 * (wide(p) > 0))) * step(0.140, 0.150, out(p))

    def tyre(p):
        r, w = out(p), wide(p).abs()
        return smax(smax(r - TYRE, w - 0.075, 0.022), (0.105 - r).minimum(wide(p) + 0.075), 0.006)
    m.part(name, "Main", tyre, lambda c: (metal(c, UNDER * 1.15, 0.05, 0.4), setattr(c, "albedo", c.albedo * (0.60 + 0.55 * lugs(c.p))[:, None])), 230, lambda p: 0.011 * (lugs(p) - 1), 120)

    def hub_paint(c):
        r = out(c.p)
        weathered(c, PLATE * 0.85, 0.7)
        over(c, step(0.086, 0.083, r), weathered, UNDER * 1.5, 0.5)
        spokes = step(0.55, 0.75, torch.cos(turn(c.p) * 5)) * step(0.084, 0.082, r)
        over(c, spokes, weathered, AZURE, 0.5)
        over(c, step(0.034, 0.031, r), weathered, PLATE, 0.5)
    m.part(name, "Main", lambda p: cylinder(p, (x, AXLE, z + s * 0.012), (0, 0, 1), 0.110, 0.048, 0.010), hub_paint, 110,
           lambda p: 0.007 * step(0.55, 0.75, torch.cos(turn(p) * 5)) * step(0.084, 0.082, out(p)) - 0.007 * step(0.086, 0.083, out(p)) + 0.010 * step(0.034, 0.031, out(p)))


@sculpture
def human_worker(m):
    """The Utility Rover."""
    k = Power(m)
    m.nodes["Body"] = (0, AXLE, 0)
    front, rear = 0.27, -0.31
    for name, x, s in (("Wheel_FL", front, -1), ("Wheel_FR", front, 1), ("Wheel_BL", rear, -1), ("Wheel_BR", rear, 1)):
        wheel(m, name, x, s)
        # Axle and a faceted wheel arch that leaves room to steer
        m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, AXLE, s * 0.215), (0, 0, 1), 0.034, 0.080, 0.006), lambda c: metal(c, UNDER * 1.6, 0.4, 0.6), 36)
        def arch(p, x=x, s=s):
            u, v, w = (p[:, 0] - x).abs(), p[:, 1] - 0.190, p[:, 2] * s
            octagon = lambda r, h, cut: smax(smax(u - r, v.abs() - h, 0.004), (u + v.abs() - r - h + cut) * 0.7071, 0.004)
            over_ = smax(octagon(0.268, 0.292, 0.165), torch.maximum(w - 0.430, 0.205 - w), 0.004)
            over_ = smax(over_, (v + w - 0.292 - 0.430 + 0.045) * 0.7071, 0.004)
            return smax(smax(over_, -octagon(0.218, 0.224, 0.120), 0.003), 0.245 - p[:, 1], 0.003)
        m.part("Body", "Main", arch, lambda c, s=s: weathered(c, PLATE, 0.6), 170, lambda p, s=s: -0.003 * bump(p[:, 2] * s - 0.300, 0.0018))

        def band(p, x=x, s=s):  # the lower half of the fender, all along the opening
            u, v = (p[:, 0] - x).abs(), p[:, 1] - 0.190
            inner = torch.maximum(torch.maximum(u - 0.218, v - 0.224), (u + v - 0.322) * 0.7071)
            return torch.maximum(inner - 0.036, 0.405 - p[:, 2] * s)
        k.inlay("Body", arch, band, 90)

    # Chassis and floor
    k.plate("Body", at(-0.03, 0.245, 0), (0.440, 0.062, 0.165), 0.030, colour=UNDER * 1.5, tris=70, groove=0,
            inset=lambda q: slats(q[:, 0], 0.050) * step(0.028, 0.024, q[:, 1].abs()))
    k.plate("Body", at(0.385, 0.300, 0, rz=14), (0.045, 0.062, 0.155), 0.026, colour=GUN, tris=60)
    # Hood: a sloping steel nose with a wide panel, a grille and blue headlights
    place = at(0.305, 0.425, 0, rz=-13)
    hood = k.plate("Body", place, (0.150, 0.075, 0.215), 0.045, (0.10, 0.12), tris=100)
    k.inlay("Body", hood, lambda p: torch.stack([(place(p)[:, 0] + 0.01).abs() - 0.105, place(p)[:, 2].abs() - 0.125, 0.045 - place(p)[:, 1]], 1).amax(1), 60)
    for s in (1, -1):
        k.plate("Body", at(0.437, 0.395, s * 0.135, rz=-13), (0.020, 0.026, 0.040), 0.010, colour=GUN, tris=44, groove=0)
        m.part("Body", "Main", lambda p, s=s: block(at(0.452, 0.395, s * 0.135, rz=-13)(p), (0.012, 0.017, 0.030), 0.008), lambda c: shine(c, LAMP), 30)

    # Cab: a steel cage round blue glass, with a roof plate, a light bar and an aerial
    cab = at(0.065, 0.575, 0)
    glass = lambda q: torch.maximum(
        step(0.004, 0.0, torch.maximum(q[:, 2].abs() - 0.128, (q[:, 1] - 0.012).abs() - 0.056)) * (q[:, 0].abs() > 0.105),
        step(0.004, 0.0, torch.maximum((q[:, 0].abs() - 0.062).abs() - 0.044, (q[:, 1] - 0.012).abs() - 0.056)) * (q[:, 2].abs() > 0.145))
    body = lambda p: block(cab(p), (0.165, 0.125, 0.205), 0.045, (0.34, 0.26), bevel=0.004)

    def cab_paint(c):
        q = cab(c.p)
        weathered(c, PLATE, 0.6)
        over(c, step(-0.062, -0.066, q[:, 1]), weathered, GUN, 0.6)
        over(c, glass(q), shine, GLASS, 0.85)
        gleam = bump((q[:, 1] + 0.6 * (q[:, 0] + q[:, 2])) % 0.13 - 0.05, 0.016)
        c.glow = c.glow * (1 - 0.45 * step(0.03, -0.045, q[:, 1]))[:, None] + (glass(q) * gleam * 0.25)[:, None]
    m.part("Body", "Main", body, cab_paint, 170, lambda p: -0.006 * glass(cab(p)), 120, 1.3)
    lid = at(0.050, 0.712, 0)
    roof = k.plate("Body", lid, (0.150, 0.022, 0.178), 0.022, tris=60)
    k.inlay("Body", roof, lambda p: torch.stack([lid(p)[:, 0].abs() - 0.095, lid(p)[:, 2].abs() - 0.110, -lid(p)[:, 1]], 1).amax(1), 50)
    k.plate("Body", at(0.165, 0.735, 0), (0.024, 0.018, 0.105), 0.010, colour=GUN, tris=44, groove=0, light=None)
    for z in (-0.066, 0, 0.066):
        m.part("Body", "Main", lambda p, z=z: block(p - T(0.186, 0.735, z), (0.007, 0.011, 0.024), 0.005), lambda c: shine(c, hexa("fff0c0")), 24)
    root, tip = (-0.070, 0.728, -0.125), (-0.130, 0.930, -0.135)
    m.hang("Loose_Antenna_1", root)
    m.part("Loose_Antenna_1", "Main", tubes([[(*root, 0.0075), (*tip, 0.0045)]]), lambda c: weathered(c, UNDER * 1.4), 60, sway=hanging(root, tip, wide=0.02), density=1.4)

    # Cargo bed: a ribbed floor between low steel sides, and a tailgate
    k.plate("Body", at(-0.325, 0.385, 0), (0.215, 0.050, 0.205), 0.018, colour=GUN, tris=60, groove=0, inset=lambda q: slats(q[:, 0], 0.048) * (q[:, 1] > 0.03))
    for s in (1, -1):
        side = at(-0.325, 0.470, s * 0.212)
        rail = k.plate("Body", side, (0.215, 0.050, 0.020), 0.018, tris=54)
        k.inlay("Body", rail, lambda p, f=side: torch.maximum(f(p)[:, 0].abs() - 0.140, f(p)[:, 1].abs() - 0.022), 50)
        k.plate("Body", at(-0.553, 0.330, s * 0.150), (0.014, 0.022, 0.030), 0.008, colour=GUN, tris=30, groove=0)
        m.part("Body", "Main", lambda p, s=s: block(p - T(-0.566, 0.330, s * 0.150), (0.008, 0.014, 0.022), 0.006), lambda c: shine(c, hexa("ff4a1e"), 0.8), 24)
    k.plate("Body", at(-0.540, 0.458, 0), (0.020, 0.062, 0.205), 0.018, tris=54)
    k.plate("Body", at(-0.120, 0.480, 0), (0.022, 0.075, 0.200), 0.018, colour=GUN, tris=50, inset=lambda q: slats(q[:, 1], 0.024) * step(0.13, 0.126, q[:, 2].abs()) * step(0.05, 0.046, q[:, 1].abs()))
    m.node("Bed", (-0.325, 0.440, 0))

    # Arm: shoulder on the nose, up to the elbow, then down to a two-fingered claw
    shoulder, elbow, wrist = (0.435, 0.330, 0), (0.560, 0.535, 0), (0.685, 0.365, 0)
    joint = lambda node, at_, r, w, lit: m.part(node, "Main", lambda p: cylinder(p, at_, (0, 0, 1), r, w, 0.007), lambda c: (
        weathered(c, GUN, 0.6), over(c, step(0.62 * r, 0.56 * r, length((c.p - T(*at_))[:, :2])), weathered, AZURE if lit else PLATE)), 90)
    for s in (1, -1):
        k.plate("Body", at(0.415, 0.325, s * 0.068), (0.048, 0.050, 0.014), 0.018, tris=44, colour=PLATE)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")
    joint("Arm", shoulder, 0.046, 0.050, True)
    upper, fore = along(elbow, shoulder), along(elbow, wrist)
    sleeve = k.plate("Arm", upper, (0.050, 0.092, 0.058), 0.026, (0.06, 0.06), tris=80)
    k.inlay("Arm", sleeve, lambda p: torch.maximum(upper(p)[:, 1].abs() - 0.060, upper(p)[:, 0] + 0.030), 44)
    for s in (1, -1):
        m.part("Arm", "Main", lambda p, s=s: block(upper(p) - T(0.008, 0.005, s * 0.058), (0.018, 0.052, 0.007), 0.010), lambda c: shine(c, AMBER), 30)
    k.plate("Arm", lambda p: upper(p) - T(0.054, -0.005, 0), (0.012, 0.070, 0.026), 0.008, tris=40, colour=GUN, groove=0)
    joint("Fore", elbow, 0.044, 0.048, True)
    k.plate("Fore", fore, (0.036, 0.090, 0.040), 0.018, (0.08, 0.08), tris=60)
    m.part("Fore", "Main", tubes([[(0.560, 0.592, 0, 0.011), (0.640, 0.505, 0, 0.011)], [(0.640, 0.505, 0, 0.016), (0.712, 0.420, 0, 0.016)]], 0.003), lambda c: metal(c, PLATE * 0.8, 0.8, 0.5), 60)
    joint("Tool", wrist, 0.036, 0.042, False)
    palm = at(0.704, 0.318, 0, rz=16)
    wrist_box = k.plate("Tool", palm, (0.042, 0.040, 0.072), 0.022, tris=60)
    k.inlay("Tool", wrist_box, lambda p: torch.maximum(palm(p)[:, 1].abs() - 0.020, palm(p)[:, 2].abs() - 0.040), 40)
    for name, s in (("ClawL", -1), ("ClawR", 1)):
        hinge = (0.712, 0.288, s * 0.060)
        m.node(name, hinge, "Tool")
        prong = tubes([[(*hinge, 0.030), (0.726, 0.225, s * 0.112, 0.036), (0.748, 0.150, s * 0.104, 0.030), (0.768, 0.085, s * 0.058, 0.017), (0.776, 0.045, s * 0.006, 0.003)]], 0.012)
        m.part(name, "Main", prong, lambda c: (weathered(c, PLATE * 1.05, 0.7), over(c, step(0.268, 0.273, c.p[:, 1]), weathered, GUN, 0.6),
                                               over(c, step(0.150, 0.154, c.p[:, 1]) * step(0.232, 0.228, c.p[:, 1]) * step(0.100, 0.104, c.p[:, 2].abs()), weathered, AZURE, 0.6)), 150, density=1.2)
