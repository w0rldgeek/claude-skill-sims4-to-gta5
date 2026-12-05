"""Run inside Blender with Sollumz enabled:
blender -b --factory-startup --python 05_build_blender.py -- --fit work/fit.pkl --weights work/weights.pkl \
    --template uppr_000_r.ydd.xml --skel mp_f_freemode_01.yft.xml --tex tex/ --name jbib_000_u --out export/ [--half lower]

Imports a GTA body part with Sollumz (only as a correctly set-up ped drawable: armature + drawable + model + ped material),
swaps its mesh for the fitted garment, assigns weights / UVs / vertex colours / smooth normals, offsets the inner layer of
double-sided parts 1.5 mm (never hide it: z-fighting in OpenIV), sets the ped material textures and exports CodeWalker XML
(gen8 + gen9 when Sollumz offers both). Also saves NAME.blend next to the export."""
import bpy, addon_utils, sys, os, pickle, argparse
import numpy as np
addon_utils.enable('Sollumz', default_set=True)
ap = argparse.ArgumentParser()
for k in ('fit', 'weights', 'template', 'skel', 'tex', 'name', 'out'): ap.add_argument('--' + k, required=True)
ap.add_argument('--half', default='lower', choices=['lower', 'upper', 'full'])
ap.add_argument('--inner-offset', type=float, default=0.0015)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
prefix, cid = a.name.split('_')[0], a.name.split('_')[1]
os.makedirs(a.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('Sollumz', default_set=True)
s = bpy.context.preferences.addons['Sollumz'].preferences.import_settings
s.dwd_import_external_skeleton = 'SAVED'; s.dwd_import_external_skeleton_saved_path = os.path.abspath(a.skel); s.split_by_group = False
bpy.ops.sollumz.import_assets(directory=os.path.dirname(os.path.abspath(a.template)) + '/', files=[{'name': os.path.basename(a.template)}])
model = next(o for o in bpy.data.objects if o.type == 'MESH' and hasattr(o, 'sz_lods') and o.sz_lods.high.mesh)
drw = model.parent; arm = drw.parent if drw and drw.parent else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body_mat = model.data.materials[0]

f = pickle.load(open(a.fit, 'rb')); wt = pickle.load(open(a.weights, 'rb'))
V, wid, F = f['V'], f['wid'], [f['F'][i] for i in f['keepF']]
L = [f['loops'][i] for i in f['keepF']]; uv0 = f['uv0']
ids, ws, names = wt['ids'], wt['ws'], wt['names']
used = sorted({v for fc in F for v in fc}); remap = {v: i for i, v in enumerate(used)}
me = bpy.data.meshes.new(a.name)
me.from_pydata([tuple(V[v]) for v in used], [], [[remap[v] for v in fc] for fc in F])
me.validate(clean_customdata=False); me.update()
assert len(me.polygons) == len(F), 'faces lost on validate'
vfix = {'lower': lambda v: v * 2.0, 'upper': lambda v: v * 2.0 - 1.0, 'full': lambda v: v}[a.half]
uvd = np.zeros((len(me.loops), 2))
for p, ls in zip(me.polygons, L):
    for li, src in zip(p.loop_indices, ls): uvd[li] = (uv0[src][0], vfix(uv0[src][1]))
for nm in ('UVMap 0', 'UVMap 1'): me.uv_layers.new(name=nm).data.foreach_set('uv', uvd.ravel())
nl = len(me.loops)
me.color_attributes.new('Color 1', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', [1.0, 128 / 255, 0.0, 1.0] * nl)
me.color_attributes.new('Color 2', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', [0.0, 0.0, 0.0, 0.0] * nl)

# smooth normals across UV seams without mixing outer surface with its inner copy; offset the inner copy
P = np.array([v.co[:] for v in me.vertices]); vn = np.zeros_like(P)
for p in me.polygons:
    for vi in p.vertices: vn[vi] += np.array(p.normal[:]) * p.area
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
_, g = np.unique(np.round(P / 1e-5).astype(np.int64), axis=0, return_inverse=True)
groups = {}
for i, gi in enumerate(g.ravel()): groups.setdefault(gi, []).append(i)
sn = vn.copy(); moved = 0
for mem in groups.values():
    if len(mem) < 2: continue
    for i in mem:
        same = [j for j in mem if vn[i].dot(vn[j]) > 0]; s_ = vn[same].sum(0); sn[i] = s_ / max(np.linalg.norm(s_), 1e-12)
    ref = vn[mem[0]]; A = [i for i in mem if vn[i].dot(ref) > 0]; B = [i for i in mem if vn[i].dot(ref) <= 0]
    if not A or not B: continue
    c = P[mem[0]]; axis_pt = np.array([0, 0.03, c[2]]) if abs(c[0]) < 0.25 else np.array([c[0] * 0.6, 0.04, c[2]])
    outer, inner = (A, B) if vn[A[0]].dot(c - axis_pt) > 0 else (B, A)
    for i in inner: me.vertices[i].co = tuple(P[i] - vn[outer[0]] * a.inner_offset); moved += 1
print('inner layer vertices offset', moved)
me.normals_split_custom_set([tuple(sn[l.vertex_index]) for l in me.loops])
for p in me.polygons: p.use_smooth = True

mat = body_mat.copy(); mat.name = f'{prefix}_diff_{cid}_a_uni'
def set_img(node, fn, emb):
    path = os.path.join(a.tex, fn)
    if node not in mat.node_tree.nodes or not os.path.exists(path): print('skip', node, fn); return
    n = mat.node_tree.nodes[node]; img = bpy.data.images.load(path, check_existing=False); img.name = fn[:-4]; n.image = img
    if hasattr(n, 'texture_properties'): n.texture_properties.embedded = emb
set_img('DiffuseSampler', f'{prefix}_diff_{cid}_a_uni.dds', False)
set_img('BumpSampler', f'{prefix}_normal_{cid}.dds', True)
set_img('SpecSampler', f'{prefix}_spec_{cid}.dds', True)
for nm, val in (('specularIntensityMult', 0.35), ('specularFalloffMult', 40.0), ('specularFresnel', 0.9), ('bumpiness', 1.0)):
    if nm in mat.node_tree.nodes: mat.node_tree.nodes[nm].set(0, val)
me.materials.append(mat)

model.data = me; model.vertex_groups.clear(); vg = {}
for i, v in enumerate(used):
    for b, w in zip(ids[wid[v]], ws[wid[v]]):
        if w <= 1e-4: continue
        n = names[b]
        if n not in vg: vg[n] = model.vertex_groups.new(name=n)
        vg[n].add([i], float(w), 'ADD')
for lv in ('very_high', 'medium', 'low', 'very_low'): getattr(model.sz_lods, lv).mesh = None
model.sz_lods.high.mesh = me
arm.name = a.name
if drw is not arm: drw.name = a.name + '.001'
model.name = a.name + '.model'
for m in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(m)
for m in [m for m in bpy.data.materials if m.users == 0]: bpy.data.materials.remove(m)
print('BUILT verts', len(me.vertices), 'faces', len(me.polygons), 'bone groups', len(vg))
ex = bpy.context.preferences.addons['Sollumz'].preferences.export_settings
ex.target_formats = {'CWXML'}; ex.limit_to_selected = False
print('EXPORT', bpy.ops.sollumz.export_assets(directory=os.path.abspath(a.out) + '/', direct_export=True))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(a.out), a.name + '.blend'))
