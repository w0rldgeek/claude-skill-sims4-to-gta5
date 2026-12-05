"""Run inside Blender:  blender -b --factory-startup --python 01_extract_sims.py -- SOURCE OUT.pkl [--garment NAME ...] [--body NAME ...]
SOURCE is a Sims 4 Studio .blend or .fbx. Writes garment + Sims body meshes (world space, metres, Z up), UV0 per loop,
vertex-group weights and rig bone heads to OUT.pkl. Prints every mesh so you can check which one is the garment."""
import bpy, sys, os, pickle, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
src, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
os.makedirs(os.path.dirname(out), exist_ok=True)
def opt(flag):
    return [argv[i + 1] for i, a in enumerate(argv) if a == flag]
if src.lower().endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src, use_custom_normals=False, ignore_leaf_bones=True)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    co = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    print('MESH', o.name, len(o.data.vertices), 'verts', 'bbox', co.min(0).round(3), co.max(0).round(3), 'mats', [m.name for m in o.data.materials if m])
garments = opt('--garment') or [o.name for o in meshes if o.name.startswith('s4studio_mesh')]
bodies = opt('--body') or [o.name for o in meshes if o.name.split('.')[0] in ('top', 'bottom', 'body', 'Body')]
if not garments:
    sys.exit('No garment mesh found: pass --garment NAME (Sims 4 Studio names it s4studio_mesh_N)')
def dump(o):
    me = o.data; mw = o.matrix_world
    gn = [g.name for g in o.vertex_groups]
    return dict(V=np.array([mw @ v.co for v in me.vertices]), F=[list(p.vertices) for p in me.polygons],
                W=[[(gn[g.group], g.weight) for g in v.groups if g.weight > 0] for v in me.vertices],
                loops=[list(p.loop_indices) for p in me.polygons],
                uv0=np.array([d.uv[:] for d in me.uv_layers[0].data]) if me.uv_layers else None)
rig = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
bones = {b.name: list(rig.matrix_world @ b.head_local) for b in rig.data.bones} if rig else {}
data = dict(garments={n: dump(bpy.data.objects[n]) for n in garments}, body={n: dump(bpy.data.objects[n]) for n in bodies}, bones=bones)
pickle.dump(data, open(out, 'wb'))
print('GARMENTS', garments, 'BODY', bodies, 'BONES', len(bones))
if not bodies:
    print('WARNING: no Sims body mesh (top/bottom) found - pass --body NAME; the refit needs it')
