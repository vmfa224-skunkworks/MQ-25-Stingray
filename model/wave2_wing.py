# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Shared faceted flying-wing visuals for the two tailless game assets."""
from drone_common import Shape, shell, wing_half


def wide_wing_mesh(wing, name, mat):
    # Keep the long span inside the two solid-color atlas strips.
    obj = wing.make(name+'_wing', mat)
    mesh = obj.data
    uv = mesh.uv_layers['UVMap']
    for face in mesh.polygons:
        center = .62 if face.normal.z < -.12 else .12
        for loop in face.loop_indices:
            coord = uv.data[loop].uv
            coord.x = center + .55*(coord.x-center)


def flying_wing(name, mat, sections, intake, exhaust):
    # Spanwise stations run continuously across the centerline.
    wing, fairing, dark = Shape(), Shape(), Shape()
    mirrored = [(-y,*dims) for y,*dims in sections[:0:-1]]
    wing_half(wing, 1, mirrored + sections)
    wide_wing_mesh(wing, name, mat)
    fairing.round_part(intake, 12)
    x,w,h,z = intake[0]
    dark.round_part([(x+d,w*.86,h*.78,z) for d in (-.01,.012)], 12)

    # Chamfered flat nozzle with a contrasting end face.
    x,_,z = exhaust
    width = w*1.24
    outline = [(-1,0),(-.8,1),(.8,1),(1,0),(.8,-1),(-.8,-1)]
    for shape, rings in [(fairing, [(x,1),(x+width,1.1),(x+2*width,.72)]),
                         (dark, [(x-.008,.84),(x+.012,.84)])]:
        shape.loft([[(a,b*width*s,z+c*h*.55*s) for b,c in outline]
                    for a,s in rings])
    fairing.make(name+'_fairing', mat)
    dark.make(name+'_dark', mat)
    top = max(center+height for _,_,height,center in intake)
    bounds = [(y,front,front-chord,-.04*t,max(.055*t,top if y <= 1.25*w else 0))
              for y,front,chord,_,t in sections]
    # Extend the inner stations around the projecting nozzle.
    for i in (0,1,2):
        y,front,back,bottom,ceiling = bounds[i]
        bounds[i] = (y,front,x-.01,bottom,max(ceiling,z+h))
    return None, shell(name, mat, bounds)
