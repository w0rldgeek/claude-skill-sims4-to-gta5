"""Refit a Sims 4 upper-body / full-body garment onto the GTA V freemode body.

python3 02_fit.py --sims sims.pkl --skel mp_f_freemode_01.yft.xml --body uppr_000_r.ydd.xml lowr_000_r.ydd.xml \
                  --diffuse sims_diffuse.png --out work/fit.pkl [--mode delta|ease] [--smooth 25] [--clear 0.012]

Steps: 1) bone retarget (LBS with the Sims weights, per-chain rotation + scale along the bone, torso height map
by crotch/pelvis/neck landmarks)  2) body-delta correction: every cloth point moves exactly as the body surface under
it moved Sims->GTA (keeps the garment's own volume and fit)  3) smoothing of that correction field  4) clearance vs the
GTA torso+arms  5) armpit sleeve/torso de-intersection + Taubin relax  6) optional local Taubin boxes (pockets etc.)."""
import argparse, os, sys, pickle
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from s2g import read_skel, load_body, tri_list, vnormals, weld, adjacency, closest_points, surface_frame, taubin, smoothstep

ap = argparse.ArgumentParser()
ap.add_argument('--sims', required=True); ap.add_argument('--garment')
ap.add_argument('--skel', required=True); ap.add_argument('--body', nargs='+', required=True)
ap.add_argument('--diffuse', help='Sims diffuse; components that are fully transparent on it are dropped')
ap.add_argument('--out', required=True)
ap.add_argument('--mode', default='delta', choices=['delta', 'ease'])
ap.add_argument('--smooth', type=int, default=25); ap.add_argument('--clear', type=float, default=0.012)
ap.add_argument('--y-shift', type=float, default=0.022, help='forward/back shift of the torso (GTA chest sits further back)')
ap.add_argument('--crotch', help='override auto crotch heights SIMS_Z,GTA_Z (auto = lowest body point on the centre line)')
ap.add_argument('--relax-box', action='append', default=[], metavar='X0,X1,Z0,Z1,YMAX',
                help='mirrored |x| box (GTA metres) to Taubin-smooth, e.g. crumpled pocket openings: 0.09,0.37,-0.06,0.18,0.13')
a = ap.parse_args()

D = pickle.load(open(a.sims, 'rb'))
gname = a.garment or list(D['garments'])[0]
G = D['garments'][gname]; V0 = G['V']; F = G['F']
SBn = {k: np.array(v) for k, v in D['bones'].items()}
GB = {b['name']: b['G'][:3, 3] for b in read_skel(a.skel)}
sb = lambda n: SBn[n]
print('garment', gname, len(V0), 'verts', len(F), 'faces')

# ---------------------------------------------------------------- body meshes
ST = list(D['body'].values())
if not ST: sys.exit('sims.pkl has no Sims body mesh; re-run 01_extract_sims.py with --body')
SV = np.concatenate([b['V'] for b in ST]); offs = np.cumsum([0] + [len(b['V']) for b in ST])
SF = np.concatenate([tri_list(b['F']) + o for b, o in zip(ST, offs)])
SW = sum([b['W'] for b in ST], [])
GV, GT = load_body(a.body)

def crotch_z(P, T):
    used = np.unique(T); p = P[used]
    mid = p[np.abs(p[:, 0]) < 0.012]
    zs = np.sort(mid[:, 2]); return zs[0]
# ---------------------------------------------------------------- per-chain transforms
def rot_between(u, v):
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v)
    w = np.cross(u, v); c = u.dot(v)
    if np.linalg.norm(w) < 1e-9: return np.eye(3)
    vx = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))
def seg(hS, tS, hG, tG):
    dS, dG = tS - hS, tG - hG
    R = rot_between(dS, dG); s = np.linalg.norm(dG) / np.linalg.norm(dS); u = dG / np.linalg.norm(dG)
    M = (np.eye(3) + (s - 1) * np.outer(u, u)) @ R
    return M, hG - M @ hS
X = {}
for s in 'LR':
    X[f'clav_{s}'] = seg(sb(f'b__{s}_Clavicle__'), sb(f'b__{s}_UpperArm__'), GB[f'SKEL_{s}_Clavicle'], GB[f'SKEL_{s}_UpperArm'])
    X[f'upper_{s}'] = seg(sb(f'b__{s}_UpperArm__'), sb(f'b__{s}_Forearm__'), GB[f'SKEL_{s}_UpperArm'], GB[f'SKEL_{s}_Forearm'])
    X[f'fore_{s}'] = seg(sb(f'b__{s}_Forearm__'), sb(f'b__{s}_Hand__'), GB[f'SKEL_{s}_Forearm'], GB[f'SKEL_{s}_Hand'])
    M, _ = X[f'fore_{s}']; X[f'hand_{s}'] = (M, GB[f'SKEL_{s}_Hand'] - M @ sb(f'b__{s}_Hand__'))
X['torso'] = None
X['neck'] = (np.eye(3), GB['SKEL_Neck_1'] - sb('b__Neck__'))
X['head'] = (np.eye(3), GB['SKEL_Head'] - sb('b__Head__'))
KEYS = list(X)
def bone_key(n):
    for s in 'LR':
        if f'_{s}_' in n:
            if 'Clavicle' in n: return f'clav_{s}'
            if 'UpperArm' in n or 'ShoulderTwist' in n: return f'upper_{s}'
            if 'Forearm' in n or 'Elbow' in n: return f'fore_{s}'
            if any(k in n for k in ('Hand', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky')): return f'hand_{s}'
    if 'Neck' in n: return 'neck'
    if 'Head' in n: return 'head'
    return 'torso'
def wmat(Wl):
    A = np.zeros((len(Wl), len(KEYS)))
    for i, ws in enumerate(Wl):
        for n, w in ws: A[i, KEYS.index(bone_key(n))] += w
        if A[i].sum() == 0: A[i, KEYS.index('torso')] = 1
    return A / A.sum(1, keepdims=True)
ZS = [crotch_z(SV, SF), sb('b__Pelvis__')[2], sb('b__Neck__')[2]]
ZG = [crotch_z(GV, GT), GB['SKEL_Pelvis'][2], GB['SKEL_Neck_1'][2]]
if a.crotch: ZS[0], ZG[0] = map(float, a.crotch.split(','))
print('landmarks crotch/pelvis/neck  Sims', np.round(ZS, 3), ' GTA', np.round(ZG, 3))
def torso_map(V):
    z = V[:, 2]
    zz = (np.interp(z, ZS, ZG) + np.where(z > ZS[-1], z - ZS[-1], 0)
          + np.where(z < ZS[0], (z - ZS[0]) * (ZG[1] - ZG[0]) / (ZS[1] - ZS[0]), 0))
    return np.stack([V[:, 0], V[:, 1] + a.y_shift, zz], 1)
def lbs(V, A):
    out = np.zeros_like(V)
    for j, k in enumerate(KEYS):
        out += A[:, j:j + 1] * (torso_map(V) if k == 'torso' else V @ X[k][0].T + X[k][1])
    return out

# ---------------------------------------------------------------- drop transparent placeholder parts
wid = weld(V0); nw = wid.max() + 1
par = list(range(nw))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for f in F:
    for v in f[1:]:
        ra, rb = find(wid[f[0]]), find(wid[v])
        if ra != rb: par[ra] = rb
lab = np.array([find(wid[i]) for i in range(len(V0))])
drop = set()
if a.diffuse and G.get('uv0') is not None:
    from PIL import Image
    im = np.array(Image.open(a.diffuse).convert('RGBA')); H, Wd = im.shape[:2]
    alpha = {}
    for fi, f in enumerate(F):
        uv = G['uv0'][G['loops'][fi]].mean(0)
        x = int(np.clip(uv[0] * Wd, 0, Wd - 1)); y = int(np.clip((1 - uv[1]) * H, 0, H - 1))
        alpha.setdefault(lab[f[0]], []).append(im[y, x, 3])
    for L, al in alpha.items():
        if np.mean(al) < 25: drop.add(L)
    print('transparent components dropped', len(drop), 'faces', sum(len(alpha[L]) for L in drop))
keepF = [fi for fi, f in enumerate(F) if lab[f[0]] not in drop]

# ---------------------------------------------------------------- 1) retarget
AG = wmat(G['W']); VG1 = lbs(V0, AG)
SV1 = lbs(SV, wmat(SW))
SN1 = vnormals(SV1, SF); GN = vnormals(GV, GT)
# ---------------------------------------------------------------- 2) body delta
cs, ns, off_n = surface_frame(VG1, SV1, SF, SN1)
cg, ng, _ = surface_frame(cs, GV, GT, GN)
if a.mode == 'delta':
    corr = cg - cs
else:
    tang = (VG1 - cs) - ns * off_n[:, None]
    corr = cg + ng * np.maximum(off_n, 0.008)[:, None] + tang - VG1
# ---------------------------------------------------------------- 3) smooth the correction field
Tk = tri_list([F[i] for i in keepF]); TW = wid[Tk]
Adj, deg = adjacency(TW, nw)
Cw = np.zeros((nw, 3)); cnt = np.zeros(nw)
np.add.at(Cw, wid, corr); np.add.at(cnt, wid, 1); Cw /= np.maximum(cnt, 1)[:, None]
for _ in range(a.smooth): Cw = 0.5 * Cw + 0.5 * (Adj @ Cw) / deg[:, None]
Pw = np.zeros((nw, 3)); Pw[wid] = VG1 + Cw[wid]
used = np.zeros(nw, bool); used[np.unique(TW)] = True
# ---------------------------------------------------------------- 4) clearance vs GTA torso + arms (no thighs/hands)
tc = GV[GT].mean(1); GTc = GT[(tc[:, 2] > -0.10) & (np.abs(tc[:, 0]) < 0.47)]
for rnd in range(9):
    c, n, sd = surface_frame(Pw, GV, GTc, GN)
    need = np.maximum(0, a.clear - sd); need[~used] = 0; need[sd < -0.04] = 0
    push = n * need[:, None]
    for _ in range(5): push = 0.55 * push + 0.45 * (Adj @ push) / deg[:, None]
    Pw += push
    print(f'clearance round {rnd}: {int((need > 0).sum())} verts under, max {need.max() * 1000:.1f} mm')
    if need.max() < 5e-4: break
# ---------------------------------------------------------------- 5) armpits
AGw = np.zeros((nw, len(KEYS))); np.add.at(AGw, wid, AG); AGw /= np.maximum(cnt, 1)[:, None]
armw = AGw[:, [KEYS.index(k) for k in KEYS if k.startswith(('upper', 'fore', 'hand'))]].sum(1)
z_arm = GB['SKEL_L_UpperArm'][2] + 0.03
torso_tris = TW[(armw[TW] < 0.15).all(1)]
sleeve = np.where(used & (armw > 0.5) & (Pw[:, 2] < z_arm))[0]
fixed = 0
for rnd in range(4):
    if not len(sleeve) or not len(torso_tris): break
    cq, nq, sdq = surface_frame(Pw[sleeve], Pw, torso_tris, vnormals(Pw, torso_tris))
    bad = (sdq < 0.005) & (np.linalg.norm(Pw[sleeve] - cq, axis=1) < 0.04)
    if not bad.any(): break
    push = np.zeros_like(Pw); push[sleeve[bad]] = nq[bad] * (0.005 - sdq[bad])[:, None]
    for _ in range(4): push = 0.6 * push + 0.4 * (Adj @ push) / deg[:, None]
    Pw += push * (armw > 0.3)[:, None] * 1.5; fixed += int(bad.sum())
zone = used & (armw > 0.08) & (armw < 0.92) & (Pw[:, 2] < z_arm) & (Pw[:, 2] > z_arm - 0.29)
for _ in range(2): zone |= ((Adj @ zone.astype(float)) > 0) & used & (Pw[:, 2] < z_arm + 0.02)
taubin(Pw, Adj, deg, zone, 25)
def reclear(mask, d=0.008):
    if not mask.any(): return 0
    c, n, sd = surface_frame(Pw[mask], GV, GTc, GN); low = (sd < d) & (sd > -0.04)
    Pw[np.where(mask)[0][low]] = c[low] + n[low] * d; return int(low.sum())
print('armpit: sleeve/torso intersections fixed', fixed, '| relaxed', int(zone.sum()), '| re-cleared', reclear(zone))
# ---------------------------------------------------------------- 6) optional relax boxes
for box in a.relax_box:
    x0, x1, z0, z1, ymax = map(float, box.split(','))
    ax = np.abs(Pw[:, 0])
    w = (smoothstep(ax, x0, x0 + 0.04) * (1 - smoothstep(ax, x1 - 0.04, x1)) * smoothstep(Pw[:, 2], z0, z0 + 0.025)
         * (1 - smoothstep(Pw[:, 2], z1 - 0.04, z1)) * (1 - smoothstep(Pw[:, 1], ymax - 0.04, ymax)) * (armw < 0.3))
    m = used & (w > 0); taubin(Pw, Adj, deg, m, 40, weight=w)
    print('relax box', box, int(m.sum()), 'verts, re-cleared', reclear(m))
c, n, sd = surface_frame(Pw[used], GV, GTc, GN)
sd = sd[sd > -0.04]   # far "inside" = the point belongs to another body part (hood over the head, sleeve vs torso)
print('clearance to GTA torso/arms mm: 1st pct %.1f, 5th %.1f, median %.1f' % tuple(np.percentile(sd, [1, 5, 50]) * 1000))
V3 = Pw[wid]
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
pickle.dump(dict(V=V3, F=F, keepF=keepF, wid=wid, garment=gname, uv0=G['uv0'], loops=G['loops'], W=G['W'],
                 KEYS=KEYS, AG=AG), open(a.out, 'wb'))
print('saved', a.out, 'bbox', V3[np.unique(Tk)].min(0).round(3), V3[np.unique(Tk)].max(0).round(3))
