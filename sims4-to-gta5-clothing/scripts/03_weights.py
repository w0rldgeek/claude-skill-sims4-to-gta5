"""Skin weights for the fitted garment.
python3 03_weights.py --fit work/fit.pkl --skel mp_f_freemode_01.yft.xml --body uppr_000_r.ydd.xml lowr_000_r.ydd.xml --out work/weights.pkl
Points close to the GTA body (<15 mm) copy the body's weights (they then deform exactly like the skin under them);
points far away (>50 mm: hems, hood, loose sleeves) keep the Sims weights mapped to GTA bones; blend in between.
Fingers -> Hand, ThighRoll -> Pelvis (a top must not follow the legs), max 4 influences."""
import argparse, os, sys, pickle
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from s2g import read_skel, load_body, closest_points

ap = argparse.ArgumentParser()
ap.add_argument('--fit', required=True); ap.add_argument('--skel', required=True)
ap.add_argument('--body', nargs='+', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--near', type=float, default=0.015); ap.add_argument('--far', type=float, default=0.050)
ap.add_argument('--keep-legs', action='store_true', help='for trousers/dresses: keep thigh/calf bones')
a = ap.parse_args()
f = pickle.load(open(a.fit, 'rb'))
V, wid = f['V'], f['wid']
names = [b['name'] for b in read_skel(a.skel)]; NI = {n: i for i, n in enumerate(names)}
P, T, W, I = load_body(a.body, with_weights=True)
if not a.keep_legs:
    T = T[P[T].mean(1)[:, 2] > -0.12]
nw = wid.max() + 1; Pw = np.zeros((nw, 3)); Pw[wid] = V
cp, bary, tid = closest_points(Pw, P, T, cand=16)
dist = np.linalg.norm(Pw - cp, axis=1)
body_w = np.zeros((nw, len(names)))
for k in range(3):
    vi = T[tid, k]
    for j in range(4): np.add.at(body_w, (np.arange(nw), I[vi, j]), bary[:, k] * W[vi, j])

def sims2gta(n):
    for s in 'LR':
        if f'_{s}_' in n:
            if 'Clavicle' in n: return f'SKEL_{s}_Clavicle'
            if 'ShoulderTwist' in n: return f'RB_{s}_ArmRoll'
            if 'UpperArm' in n: return f'SKEL_{s}_UpperArm'
            if 'ForearmTwist' in n: return f'RB_{s}_ForeArmRoll'
            if 'Elbow' in n: return f'MH_{s}_Elbow'
            if 'Forearm' in n: return f'SKEL_{s}_Forearm'
            if any(k in n for k in ('Hand', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky')): return f'SKEL_{s}_Hand'
            if 'Breast' in n: return 'SKEL_Spine3'
            if 'ThighTwist' in n: return f'RB_{s}_ThighRoll' if a.keep_legs else 'SKEL_Pelvis'
            if 'Thigh' in n: return f'SKEL_{s}_Thigh' if a.keep_legs else 'SKEL_Pelvis'
            if 'Calf' in n: return f'SKEL_{s}_Calf' if a.keep_legs else 'SKEL_Pelvis'
            if 'Foot' in n: return f'SKEL_{s}_Foot' if a.keep_legs else 'SKEL_Pelvis'
    return {'b__Pelvis__': 'SKEL_Pelvis', 'b__Spine0__': 'SKEL_Spine1', 'b__Spine1__': 'SKEL_Spine2', 'b__Spine2__': 'SKEL_Spine3',
            'b__Neck__': 'SKEL_Neck_1', 'b__Head__': 'SKEL_Neck_1'}.get(n, 'SKEL_Spine2')
sims_w = np.zeros((nw, len(names)))
for vi, ws in enumerate(f['W']):
    for n, w in ws: sims_w[wid[vi], NI[sims2gta(n)]] += w
sims_w /= np.maximum(sims_w.sum(1, keepdims=True), 1e-9)
t = np.clip((dist - a.near) / (a.far - a.near), 0, 1)[:, None]
mix = body_w * (1 - t) + sims_w * t
for j, n in enumerate(names):
    tgt = None
    for s in 'LR':
        if f'_{s}_Finger' in n or f'MH_{s}_Finger' in n or n == f'MH_{s}_HandSide': tgt = f'SKEL_{s}_Hand'
        if not a.keep_legs and n in (f'RB_{s}_ThighRoll', f'SKEL_{s}_Thigh', f'SKEL_{s}_Calf'): tgt = 'SKEL_Pelvis'
    if tgt and tgt in NI: mix[:, NI[tgt]] += mix[:, j]; mix[:, j] = 0
ids = np.argsort(-mix, 1)[:, :4]; ws = np.take_along_axis(mix, ids, 1); ws /= ws.sum(1, keepdims=True)
pickle.dump(dict(ids=ids, ws=ws, names=names), open(a.out, 'wb'))
print('bones used', sorted({names[i] for i, w in zip(ids.ravel(), ws.ravel()) if w > 0.01}))
print('distance to body mm (5/50/95 pct)', np.percentile(dist * 1000, [5, 50, 95]).round(1))
