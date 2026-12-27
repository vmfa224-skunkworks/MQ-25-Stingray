# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Blender 4.x game asset. Run with -- --out DIRECTORY."""
import os
import sys  # Blender exposes command-line arguments through sys.argv
import bpy
import bmesh
from math import sin, cos, tau

PROP_ARG = 407
ORIGIN = (0, 0, 0)


def paint(path, name, base):
    # sRGB byte palette. Convert the PNG to DDS later for DCS.
    img = bpy.data.images.new(name+"_diff", 1024, 1024, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    def color(r, g, b):
        return [r / 255, g / 255, b / 255, 1.]
    gray = color(*base)
    underside = color(*(v-d for v,d in zip(base,(20,19,18))))
    seam = color(62,67,71) if name == 'shahed136' else gray
    row = (gray * 256 + seam * 4 + gray * 252
           + underside * 256 + color(14, 16, 18) * 256)
    img.pixels.foreach_set(row * 1024)
    img.file_format = 'PNG'
    img.filepath_raw = path
    img.save()
    mat = bpy.data.materials.new("Airframe")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .68
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.location = (-420, 260)
    uv = tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'UVMap'
    uv.location = (-650, 260)
    tree.links.new(uv.outputs['UV'], tex.inputs['Vector'])
    tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    return mat


def mark(obj, kind):
    # Serialized RNA enums use the explicit integer IDs in objects_custom_props.
    if hasattr(obj, 'EDMProps'):
        obj.EDMProps.SPECIAL_TYPE = kind
    else:
        obj['EDMProps'] = {'SPECIAL_TYPE': {'COLLISION_SHELL': 4, 'CONNECTOR': 5}[kind]}


class Shape:
    def __init__(self):
        self.vertices, self.faces = [], []

    def loft(self, rings):
        previous = None
        for ring in rings:
            ids = list(range(len(self.vertices), len(self.vertices) + len(ring)))
            self.vertices.extend(ring)
            if previous is None:
                self.faces.append(ids[::-1])
            else:
                assert len(previous) == len(ids)
                for i in range(len(ids)):
                    self.faces.append([previous[i-1], previous[i], ids[i], ids[i-1]])
            previous = ids
        self.faces.append(previous)

    def round_part(self, stations, count):
        self.loft([[(x, ry*cos(tau*i/count), z+rz*sin(tau*i/count))
                    for i in range(count)] for x, ry, rz, z in stations])

    def make(self, name, mat, pivot=ORIGIN, smooth=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold for e in bm.edges), name
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if name.endswith('_collision'):
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            face.use_smooth = smooth
            # Project onto the dominant plane, inside constant-color atlas strips.
            axis = max(range(3), key=lambda a: abs(face.normal[a]))
            for loop in face.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[loop].vertex_index].co
                a, b = ((y,z), (x,z), (y,x))[axis]
                u = .12 + .04*a
                if not name.startswith('shahed_'):
                    u = .12 + .018*a
                    b *= .4
                if name.endswith(('_prop', '_dark')):
                    u += .75
                elif face.normal.z < -.12:
                    u += .5
                elif name == 'shahed_wing' and face.normal.z > .5:
                    u = .252 + (abs(y)-.185)*.21
                uv.data[loop].uv = (u, .5+.22*b)
        mesh.calc_loop_triangles()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = pivot
        return obj


DAMAGE_CELL = 'FUSELAGE_TOP'   # DCS: collision-shell object name = damage cell name (run 1: "No property record for cell")


def finish_shell(collision):
    collision.name = DAMAGE_CELL
    collision.data.name = DAMAGE_CELL
    collision.display_type = 'WIRE'
    collision.hide_render = True
    mark(collision, 'COLLISION_SHELL')


# Damage cells (2026-12-16): split the single shell into boxes, each named after a DCS damage cell,
# so a hit can destroy a part that matters (CREW_1 = the autopilot "pilot", ENGINE, wings) instead of
# one FUSELAGE_TOP cell that soaks every shell after it is gone (CIWS run: 349 hits, alive).
CELLS = os.environ.get('V224_CELLS', '1') == '1'


def box(name, mat, x0, x1, y0, y1, z0, z1):
    sh = Shape()
    sh.loft([[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)] for y in (y0, y1)])
    obj = sh.make(name+'_collision', mat)
    obj.name = name; obj.data.name = name
    obj.display_type = 'WIRE'; obj.hide_render = True
    mark(obj, 'COLLISION_SHELL')
    return obj


def split_cells(collision, mat):
    xs = [v.co.x for v in collision.data.vertices]; ys = [v.co.y for v in collision.data.vertices]
    zs = [v.co.z for v in collision.data.vertices]
    x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    L = x1 - x0; half = max(abs(y0), abs(y1)); core = max(.18, min(.6, half * .2))
    bpy.data.objects.remove(collision, do_unlink=True)   # first, so its name FUSELAGE_TOP is free
    cells = [
        box('CREW_1', mat, x1 - .25*L, x1, -core, core, z0, z1),                 # nose: avionics / autopilot
        box('FUSELAGE_TOP', mat, x0 + .2*L, x1 - .25*L, -core, core, z0, z1),   # body + warhead
        box('ENGINE', mat, x0, x0 + .2*L, -core, core, z0, z1),                 # tail: engine
        box('WING_L', mat, x0, x1 - .1*L, core, half, -.06, .06),
        box('WING_R', mat, x0, x1 - .1*L, -half, -core, -.06, .06),
    ]
    return cells


def connectors(tip, tail, engine, extra):
    scene = bpy.context.scene
    points = [('BANO_1', tip, (1,0,0)),
              ('BANO_2', (tip[0],-tip[1],tip[2]), (0,1,0)),
              ('BANO_3', tail, (1,1,1)), ('Engine_1', engine, (1,1,1))]
    for name, pos, rgb in points + [(n,p,(1,1,1)) for n,p in extra]:
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.empty_display_size = .07
        obj.color = (*rgb,1)
        mark(obj, 'CONNECTOR')


def animate(rotor):
    rotor.rotation_mode = 'XYZ'
    # 2026-12-16 fix: ED's exporter maps frame f -> arg f/100 - 1, and DCS drives the prop arg (407) over 0..1.
    # Keys only on frames 0..100 = arg -1..0 left the prop frozen in DCS. Now frames 0..200 = arg -1..1, one full turn
    # per half (like the stock MQ-9, whose 407 keys run -1..1).
    bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, 200)
    for frame in range(0,201,25):
        rotor.rotation_euler.x = tau*frame/100
        rotor.keyframe_insert(data_path='rotation_euler', frame=frame)
    action = rotor.animation_data.action
    action.name = f'{PROP_ARG}_prop_spin'  # EDM argument from the action's numeric prefix.
    for curve in action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'


def build(name, base, budget, geometry, tip, tail, engine, extra=()):
    args = sys.argv[sys.argv.index('--')+1:]
    out = bpy.path.abspath(args[args.index('--out')+1]).rstrip('/\\')
    if not out:
        raise ValueError('Provide a nonempty --out directory')
    # keep add-ons enabled (ED exporter): clear the scene instead of a factory reset
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
        for d in list(coll): coll.remove(d)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 100
    mat = paint(out+'/'+name+'_diff.png', name, base)
    rotor, collision = geometry(mat)
    shells = split_cells(collision, mat) if CELLS else [collision]
    connectors(tip, tail, engine, extra)
    if rotor is not None:
        animate(rotor)
    scene.frame_set(0)
    visual = sum(len(o.data.loop_triangles) for o in scene.objects
                 if o.type == 'MESH' and o not in shells)
    shell = sum(len(o.data.loop_triangles) for o in shells)
    print('Collision cells', [o.name for o in shells])
    print('Visual triangles', visual, 'collision triangles', shell)
    assert visual <= budget and shell < 200
    bpy.ops.wm.save_as_mainfile(filepath=out+'/'+name+'.blend', relative_remap=True)


def shell(name, mat, sections, tailplane=None):
    shape = Shape()
    mirrored = [(-y,*dims) for y,*dims in sections[:0:-1]]
    shape.loft([[(a,y,c),(b,y,c),(b,y,d),(a,y,d)]
                for y,a,b,c,d in mirrored + sections])
    if tailplane:
        front, back, half, bottom, top = tailplane
        shape.loft([[(front,y,bottom),(back,y,bottom),(back,y,top),(front,y,top)]
                    for y in (-half,half)])
    obj = shape.make(name+'_collision', mat)
    finish_shell(obj)
    return obj


def wing_half(shape, side, stations):
    profile = [(0,0),(.08,.025),(.32,.05),(.72,.026),(1,.003),
               (1,-.003),(.72,-.018),(.32,-.035),(.08,-.02)]
    shape.loft([[(front-chord*f,side*y,z+thickness*h) for f,h in profile]
                for y,front,chord,z,thickness in stations])


def propeller(name, mat, hub, radius):
    blades, spinner = Shape(), Shape()
    for side in (-1,1):
        blades.loft([[(radius*(x+.32*y),side*radius*y,side*radius*z)
                      for y,z in [(-.06,.09),(-.11,.55),(-.07,.94),
                                  (-.02,1),(.05,.97),(.12,.5),(.06,.09)]]
                     for x in (-.02,.02)])
    spinner.round_part([(x*radius,r*radius,r*radius,0) for x,r in
                        [(-.3,.02),(-.23,.12),(-.1,.17),(.18,.15),(.26,.1)]],16)
    spinner.make(name+'_spinner', mat, hub, True)
    return blades.make(name+'_prop', mat, hub)


def delta(name, mat, span, scale, jet):
    half = span/2
    wing, fins = Shape(), Shape()
    for side in (-1,1):
        wing_half(wing, side, [(.04,.82*scale,2.4*scale,0,1.5*scale),
                               (.15,.65*scale,2.18*scale,0,1.4*scale),
                               (half-.01,-.89*scale,.36*scale,0,.4*scale)])
        fins.loft([[(x*scale,side*y,z*scale) for x,z in
                    [(-.91,0),(-1.14,.43),(-1.27,.43),(-1.25,0),
                     (-1.26,-.12),(-1.12,-.12)]] for y in (half-.03,half)])
    wing.make(name+'_wing', mat)
    fins.make(name+'_fins', mat)
    return shell(name, mat, [(0,1.59*scale,-1.8*scale,-.2,.36 if jet else .15),
        (.18*scale,1.59*scale,-1.8*scale,-.2,.36 if jet else .15),
        (.19,.66*scale,-1.57*scale,-.08,.09),
        (half-.04,-.78*scale,-1.3*scale,-.04,.04),
        (half-.032,-.82*scale,-1.3*scale,-.13*scale,.44*scale),
        (half,-.82*scale,-1.3*scale,-.13*scale,.44*scale)])
