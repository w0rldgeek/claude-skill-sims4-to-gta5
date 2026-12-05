"""Visual QA in Blender (Cycles). Run:
blender -b --factory-startup --python 07_render_check.py -- --blend export/jbib_000_u.blend --skel mp_f_freemode_01.yft.xml \
    --body uppr_000_r.ydd.xml lowr_000_r.ydd.xml head_000_r.ydd.xml --tex tex/jbib_diff_000_a_uni.png --out checks/ [--pose]

Renders three sheets: clay (light cloth, RED = back faces showing = holes / flipped normals / body poking through),
harsh (low sun, grazing light: dents, ridges, ragged areas, seam lines), textured (diffuse + normal map).
--pose additionally raises the arms 55 deg, bends the elbows and twists the spine (weights / armpits / sleeves)."""
import bpy, addon_utils, sys, os, math, argparse
from mathutils import Vector
addon_utils.enable('Sollumz', default_set=True)
ap = argparse.ArgumentParser()
ap.add_argument('--blend', required=True); ap.add_argument('--skel', required=True); ap.add_argument('--body', nargs='+', default=[])
ap.add_argument('--tex'); ap.add_argument('--normal'); ap.add_argument('--out', required=True); ap.add_argument('--pose', action='store_true')
ap.add_argument('--samples', type=int, default=32)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
os.makedirs(a.out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
garm = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('.model'))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
before = set(bpy.data.objects)
s = bpy.context.preferences.addons['Sollumz'].preferences.import_settings
s.dwd_import_external_skeleton = 'SAVED'; s.dwd_import_external_skeleton_saved_path = os.path.abspath(a.skel); s.split_by_group = False
head_objs = set()
for b in a.body:
    pre = set(bpy.data.objects)
    bpy.ops.sollumz.import_assets(directory=os.path.dirname(os.path.abspath(b)) + '/', files=[{'name': os.path.basename(b)}])
    if os.path.basename(b).startswith('head'): head_objs |= set(bpy.data.objects) - pre
skin = bpy.data.materials.new('skin'); skin.use_nodes = True
sb = skin.node_tree.nodes['Principled BSDF']; sb.inputs['Base Color'].default_value = (0.75, 0.5, 0.38, 1); sb.inputs['Roughness'].default_value = 0.5
body = []
for o in set(bpy.data.objects) - before:
    if o.type == 'MESH':
        o.data.materials.clear(); o.data.materials.append(skin); body.append(o)
        for m in o.modifiers:
            if m.type == 'ARMATURE': m.object = arm
        if o.parent and o.parent.type != 'ARMATURE': pass
    elif o.type == 'ARMATURE': o.hide_render = True
# keep the body attached to the garment skeleton: reparent mesh objects with their world transform
for o in body:
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw

orig_mat = garm.data.materials[0]
def clay():
    m = bpy.data.materials.new('clay'); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (0.84, 0.81, 0.77, 1); bs.inputs['Roughness'].default_value = 0.4
    red = nt.nodes.new('ShaderNodeEmission'); red.inputs['Color'].default_value = (1, 0, 0, 1)
    geo = nt.nodes.new('ShaderNodeNewGeometry'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0]); nt.links.new(bs.outputs[0], mix.inputs[1]); nt.links.new(red.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs[0]); return m
def textured():
    m = bpy.data.materials.new('tex'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.8
    if a.tex:
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.path.abspath(a.tex)); nt.links.new(ti.outputs[0], bs.inputs['Base Color'])
    if a.normal:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.abspath(a.normal)); tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    return m
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
sc.render.engine = 'CYCLES'; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 480, 640; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
cd = bpy.data.cameras.new('c'); cd.lens = 60; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
co = [garm.matrix_world @ v.co for v in garm.data.vertices]
zc = (min(v.z for v in co) + max(v.z for v in co)) / 2; tgt = Vector((0, 0, zc))
lights = []
def set_lights(kind):
    for o in lights: bpy.data.objects.remove(o)
    lights.clear()
    bg = w.node_tree.nodes['Background']
    if kind == 'harsh':
        bg.inputs[0].default_value = (0.15, 0.17, 0.2, 1); bg.inputs[1].default_value = 0.3
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = 4.5; l.angle = 0.02; o = bpy.data.objects.new('sun', l); o.rotation_euler = (0.95, 0, 0.75)
        sc.collection.objects.link(o); lights.append(o)
    else:
        bg.inputs[0].default_value = (0.16, 0.17, 0.19, 1); bg.inputs[1].default_value = 0.7
        for loc, e in (((-2.0, -2.6, 1.6), 500), ((2.6, -1.0, 0.6), 200), ((0.5, 3.0, 1.8), 300)):
            l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = 2.5; o = bpy.data.objects.new('a', l); o.location = loc
            o.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); lights.append(o)
shots = []
def shot(tag, ang, dist=2.6, el=0.15):
    t = math.radians(ang); cam.location = tgt + Vector((math.sin(t) * dist, -math.cos(t) * dist, el))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fn = os.path.join(os.path.abspath(a.out), f'{tag}_{ang}.png'); sc.render.filepath = fn; bpy.ops.render.render(write_still=True); shots.append(fn)
def series(tag, mat, light):
    garm.data.materials[0] = mat; set_lights(light)
    for ang in ((0, -40, 90, 180) if tag != 'pose' else (0, -35, 90, 160)): shot(tag, ang)
series('clay', clay(), 'soft'); series('harsh', clay(), 'harsh'); series('tex', textured(), 'soft')
if a.pose:
    pb = arm.pose.bones
    def rot(n, ax, deg):
        if n not in pb: return
        b = pb[n]; b.rotation_mode = 'XYZ'; e = list(b.rotation_euler); e['XYZ'.index(ax)] += math.radians(deg); b.rotation_euler = e
    # right arm forward/up, left elbow bent, torso bend: shows armpit, elbow and waist deformation
    rot('SKEL_R_UpperArm', 'Z', 55); rot('SKEL_R_UpperArm', 'Y', -30)
    rot('SKEL_L_Forearm', 'Z', 70); rot('SKEL_L_UpperArm', 'Z', -25)
    rot('SKEL_Spine2', 'X', 12); rot('SKEL_Spine3', 'X', 8)
    for o in head_objs:   # head parts carry facial bones the ped skeleton file lacks: hide them when posed
        o.hide_render = True
    bpy.context.view_layer.update()
    series('pose', clay(), 'soft')
garm.data.materials[0] = orig_mat
print('RENDERS', len(shots))
