# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Stylized Blender 4.x tanker. Run with -- --out DIRECTORY."""
import sys
sys.path.insert(0, __file__.replace('\\', '/').rpartition('/')[0])
from math import cos, sin, tau
from drone_common import Shape, build, shell, wing_half
from wave2_wing import wide_wing_mesh

NAME = 'mq25'
NOZZLE = (-7.62, 0, .12)   # 0.21: flat rectangular nozzle (owner 12-16: 'elliptical exhaust is funny'; photos: dark flat box)
POD = (0, 3.5, -.84)
DROGUE = (POD[0]-1.8, *POD[1:])
HOOK = False   # owner 12-16: "We can probably ditch the hook"
EXTRA = [('REFUEL_DROGUE', DROGUE), ('Pylon1', (.2, POD[1], -.54)),
         ('BANO_4', (-.5, 0, -.66)), ('BANO_5', (-2.0, 0, .67))]   # 0.29: BANO_5 top red beacon   # 0.23: belly strobe point (BANO_1/2 wing tips, BANO_3 tail = drone_common)


def square_part(shape, stations, count, n=6):
    """Like Shape.round_part, but each ring is a superellipse |y/ry|^n + |z/rz|^n = 1 (rounded rectangle)."""
    def se(t, e): c = cos(t) if e == 0 else sin(t); return (1 if c >= 0 else -1) * abs(c) ** (2 / n)
    shape.loft([[(x, ry*se(tau*i/count, 0), z+rz*se(tau*i/count, 1))
                 for i in range(count)] for x, ry, rz, z in stations])


def store(pod, dark, gear):
    x, y, z = POD
    gear.loft([[(a, y+d, h) for a,h in
                [(.92,-.17),(-.58,-.17),(-.47,-.61),(.69,-.61)]]
               for d in (-.075,.075)])
    # Turn the skin back inside the lip, leaving a recessed, closed cup.
    for shape, profile in [
            (pod, [(1.8,.015),(1.69,.12),(1.49,.225),(1.22,.285),
                   (.98,.3),(-1.34,.3),(-1.73,.28),(-1.8,.27),
                   (-1.8,.226),(-1.54,.215)]),
            (dark, [(-1.55,.214),(-1.53,.214)])]:
        shape.loft([[(x+a, y+r*cos(tau*i/32), z+r*sin(tau*i/32))
                     for i in range(32)] for a,r in profile])


def undercarriage(gear, dark):
    """0.23 (owner 12-16 "a retractable under carriage"): each leg is its own pair of shapes (strut+hub, tyre) so
    add_gear.py can swing it on DCS's gear args (nose 0, right main 3, left main 5). Returns {side: (leg, tyre)};
    the tail hook stays on the static 'gear' shape."""
    legs = {}
    for x,y,r in [(4.65,0,.21),(-.94,-1.48,.3),(-.94,1.48,.3)]:
        side = 'N' if y == 0 else ('R' if y < 0 else 'L')     # Blender +Y = left
        leg, tyre = Shape(), Shape()
        hub = -1.46+r
        leg.loft([[(a+s*cos(tau*i/12), b+s*sin(tau*i/12), h)
                    for i in range(12)] for a,b,h,s in
                   [(x-.16,.48*y,-.29,.085),(x-.07,.78*y,-.81,.085),
                    (x-.07,.78*y,-.81,.058),(x,y,hub,.058)]])
        for shape, profile in [
                (tyre, [(-.42,.65),(-.36,.91),(-.23,1),(.23,1),(.36,.91),(.42,.65)]),
                (leg, [(-.46,.38),(-.43,.54),(.43,.54),(.46,.38)])]:
            shape.loft([[(x+r*s*cos(tau*i/24), y+r*d, hub+r*s*sin(tau*i/24))
                         for i in range(24)] for d,s in profile])
        legs[side] = (leg, tyre)
    # 0.27 arresting hook (owner 12-16: "is that a hook on the mq25 that's backwards?" - yes: the point curled UP-aft).
    # Real hook: shank trails down-aft from the pivot, the point curls DOWN and FORWARD (throat facing the nose to
    # catch the wire). Own part 'hook' (mq25_hook) so add_gear.py swings it on DCS arg 25 (0 stowed, 1 down; ED F/A-18C).
    hook = Shape()
    hook.loft([[(a,d,h) for a,h in [(-5.70,-.12),(-7.12,-.57),(-7.22,-.62),(-7.27,-.70),(-7.22,-.78),
                                     (-7.08,-.80),(-7.02,-.76),(-7.10,-.73),(-7.14,-.69),(-5.70,-.24)]]
               for d in (-.045,.045)])
    # 0.27c (owner 12-16: "We can probably ditch the hook"): built but NOT added to the model. Set HOOK = True to restore.
    if HOOK: legs['hook'] = (hook, None)
    return legs


def geometry(mat):
    body, wing, tail, gear, dark, pod = (Shape() for _ in range(6))
    # Rounded shoulders and long vertical side panels.
    outline = [(1,.48),(.96,.7),(.8,.87),(.51,.97),(0,1),
               (-.51,.97),(-.8,.87),(-.96,.7),(-1,.48)]
    outline += [(-y,-z) for y,z in outline]
    body.loft([[(x,w*y,c+h*z) for y,z in outline] for x,w,h,c in [
        (7.75,.018,.018,-.08),(7.49,.22,.14,-.05),(6.9,.5,.32,0),
        (5.9,.77,.5,.04),(4.7,.94,.61,.06),(3.1,1,.65,.06),
        (1.7,1.04,.67,.05),(0,1.06,.66,.04),(-2,1,.61,.04),
        (-4,.87,.52,.07),(-5.6,.74,.42,.1),(-6.8,.63,.3,.12),
        (-7.41,.56,.21,.12)]])
    # 0.27 dorsal inlet (owner 12-16: "take a look at the intake of the real thing see if we can model it"). Navy photos
    # (Commons: hangar-bay front view, F-35C tanking side view): a FLUSH, low, wide crescent slot across the top just
    # ahead of the wing root (lip at ~x 3.4 from the side photo), the spine rising gently into it and fading out by ~x 1.1.
    # Was a raised oval blister (read as a canopy). Crescent fairing on the body's top contour + dark recessed face.
    ST = [(7.75,.018,.018,-.08),(7.49,.22,.14,-.05),(6.9,.5,.32,0),(5.9,.77,.5,.04),(4.7,.94,.61,.06),(3.1,1,.65,.06),
          (1.7,1.04,.67,.05),(0,1.06,.66,.04),(-2,1,.61,.04),(-4,.87,.52,.07)]
    UP = [(0,1),(.51,.97),(.8,.87),(.96,.7),(1,.48)]                       # upper half of the outline (|y|, z)
    def lerp(a, b, t): return a + (b - a) * t
    def body_at(x):
        for (x0,w0,h0,c0),(x1,w1,h1,c1) in zip(ST, ST[1:]):
            if x1 <= x <= x0:
                t = (x0 - x) / (x0 - x1); return lerp(w0,w1,t), lerp(h0,h1,t), lerp(c0,c1,t)
        return ST[-1][1:]
    def top_z(x, y):
        w, h, c = body_at(x); yn = min(abs(y) / w, 1.0)
        for (y0,z0),(y1,z1) in zip(UP, UP[1:]):
            if y0 <= yn <= y1: return c + h * lerp(z0, z1, (yn - y0) / (y1 - y0))
        return c + h * UP[-1][1]
    Y0, N = 0.47, 20   # 0.27c: = the ramp's rear width (0.90 m); submerged inlet per the owner's photo
    def crescent(x, bump, shrink=1.0, sink=0.03):
        ys = [Y0 * shrink * (2 * k / N - 1) for k in range(N + 1)]
        upper = [(x, y, top_z(x, y) + bump * shrink * max(0.0, 1 - (y / Y0) ** 2) ** 1.8 + 0.002) for y in ys]
        lower = [(x, y, top_z(x, y) - sink) for y in reversed(ys)]
        return upper + lower[1:-1]
    # recessed face (3.40, shrunk) -> lip (3.45) -> fairing aft, bump fading to nothing at 1.1
    # 0.27c (owner's photo 12-16 "Look at the intake and the antenna can we have that?"): it is a SUBMERGED inlet - a
    # shaded trapezoid ramp sunk into the spine (decal mq25_intake_ramp, x 4.3 -> 2.55) ending under a low lip at the
    # wing leading-edge station (x ~2.55), the spine only slightly raised behind it.
    body.loft([crescent(2.50, 0.08, 0.80), crescent(2.55, 0.08), crescent(2.25, 0.07), crescent(1.70, 0.045),
               crescent(1.00, 0.02), crescent(0.40, 0.003)])
    face = crescent(2.502, 0.08, 0.80)
    dark.loft([face, [(x + 0.004, y, z) for x, y, z in face]])                # dark inlet face just ahead of the recess
    # 0.27c blade antenna on the spine behind the wing (owner's photo: ~3/4 of the length back), swept, dark
    zt = top_z(-3.4, 0.0)
    ant = [(-3.30, zt - .01), (-3.52, zt - .01), (-3.62, zt + .17), (-3.51, zt + .17)]
    dark.loft([[(x, d, z) for x, z in ant] for d in (-.008, .008)])
    # 0.21: the real T1 ends in a flat RECTANGULAR nozzle (dark box, wider than tall, flush with the tail) - Navy photos
    # 2021-09-13 / 2022; was an oval sleeve. Superellipse rings (n=6) = rounded rectangle.
    square_part(body, [(-7.30,.58,.215,.12),(-7.56,.54,.185,.12),
                       (-7.62,.53,.18,.12),(-7.62,.47,.135,.12),
                       (-7.44,.46,.13,.12)], 32)
    square_part(dark, [(-7.46,.46,.13,.12),(-7.43,.46,.13,.12)], 32)
    for side in (-1,1):
        wing_half(wing, side, [(.45,2.35,5.1,-.21,5.4),(1.22,1.87,4.08,-.22,4),
            (2.3,1.43,3.26,-.21,3.35),(3.5,1.19,2.94,-.18,3),
            (8.2,.26,2.02,-.04,2),(11.25,-.39,1.32,.08,1.32),
            (11.45,-.53,1.06,.09,1)])
        # 0.27c (owner 12-16: "And Match the tail geometry?"): Navy photos = large SPLAYED V (cant kept), but the fins
        # barely taper (tip ~0.8 x root) with near-parallel swept edges, tip reaching past the nozzle. Was 2.12 -> 0.9 m.
        wing_half(tail, side, [(.41,-5.10,1.95,.12,2.2),
            (.83,-5.33,1.88,.44,1.9),(2.19,-6.08,1.62,1.48,1.2),
            (2.24,-6.12,1.55,1.52,1)])
    store(pod, dark, gear)
    legs = undercarriage(gear, dark)
    wide_wing_mesh(wing, NAME, mat)
    parts = [('body',body),('tail',tail),('gear',gear),('pod',pod),('dark',dark)]
    for side, (leg, tyre) in legs.items():           # 0.23: mq25_gear<side> + mq25_dark_tyre<side> (dark in the bake)
        if side == 'hook': parts.append(('hook', leg)); continue      # 0.27: mq25_hook
        parts += [('gear'+side, leg), ('dark_tyre'+side, tyre)]
    for label, shape in parts:
        obj = shape.make(NAME+'_'+label, mat, smooth=label in ('body','dark','pod') or label.startswith('dark'))
        # Longitudinal projections at the nose and nozzle can cross atlas strips.
        for loop in obj.data.uv_layers['UVMap'].data:
            center = .87 if label.startswith('dark') else (.62 if loop.uv.x > .37 else .12)
            loop.uv.x = center + .7*(loop.uv.x-center)
    collision = shell(NAME, mat, [(0,7.75,-7.75,-.62,.8),(.6,6.6,-7.75,-.62,.8),
        (1,4.2,-7.16,-.51,.72),(1.1,2,-7.16,-.43,.76),
        (2.24,1.46,-7.21,-.36,1.57),(2.27,1.45,-1.84,-.36,0),
        (3.5,1.19,-1.75,-.29,.01),(8.2,.26,-1.76,-.12,.07),
        (11.45,-.53,-1.59,.05,.15)])
    return None, collision


if __name__ == '__main__':
    build(NAME, (169,173,176), 6000, geometry,
          (-.53,11.45,.09), (-7.62,0,.36), NOZZLE, EXTRA)   # 0.28 (owner 12-18 "lights weirdly placed"): BANO_3 = tail centerline above the nozzle (was left fin tip)
