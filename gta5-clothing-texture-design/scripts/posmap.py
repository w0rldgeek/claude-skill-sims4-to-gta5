"""Texel -> 3D position map of a GTA clothing drawable (no Blender needed).
python3 posmap.py --ydd NAME.ydd.xml --size 2048 --out posmap.npz
Reads the high LOD of a CodeWalker XML (export it from OpenIV/CodeWalker if you only have the binary .ydd), rasterises every
triangle in UV space and stores, for each texel, the 3D point (POS), the face normal (NRM) and a coverage MASK.
With it artwork is placed in real-world size (metres on the body) and projected without UV distortion."""
import argparse, os, sys, re
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--ydd', required=True); ap.add_argument('--size', type=int, default=2048); ap.add_argument('--out', required=True)
ap.add_argument('--uv', default='TexCoord0')
a = ap.parse_args()
t = open(a.ydd, encoding='utf8').read()
hi = t.split('<DrawableModelsHigh>')[1].split('</DrawableModelsHigh>')[0]
S = a.size
POS = np.zeros((S, S, 3), np.float32); NRM = np.zeros((S, S, 3), np.float32); MASK = np.zeros((S, S), bool)
ntri = 0
for gx in hi.split('<VertexBuffer>')[1:]:
    vb = gx.split('</VertexBuffer>')[0]
    lay = re.findall(r'<(\w+) />', vb.split('<Layout')[1].split('</Layout>')[0])
    rows = [[list(map(float, p.split())) for p in re.split(r'\s{3}', ln.strip())]
            for ln in re.search(r'<Data2?>(.*?)</Data2?>', vb, re.S).group(1).strip().splitlines()]
    Pv = np.array([r[lay.index('Position')] for r in rows]); UV = np.array([r[lay.index(a.uv)] for r in rows])
    ib = gx.split('<IndexBuffer>')[1].split('</IndexBuffer>')[0]
    T = np.array(re.search(r'<Data>(.*?)</Data>', ib, re.S).group(1).split(), int).reshape(-1, 3)
    for tri in T:
        P = Pv[tri]; x = UV[tri, 0] * S; y = UV[tri, 1] * S          # GTA XML UVs are top-left origin
        n = np.cross(P[1] - P[0], P[2] - P[0]); ln = np.linalg.norm(n)
        if ln < 1e-12: continue
        n /= ln
        x0, x1 = int(max(0, np.floor(x.min()) - 1)), int(min(S - 1, np.ceil(x.max()) + 1))
        y0, y1 = int(max(0, np.floor(y.min()) - 1)), int(min(S - 1, np.ceil(y.max()) + 1))
        if x0 > x1 or y0 > y1: continue
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12: continue
        gxx, gyy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((y[1] - y[2]) * (gxx - x[2]) + (x[2] - x[1]) * (gyy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gxx - x[2]) + (x[0] - x[2]) * (gyy - y[2])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not m.any(): continue
        p = w0[..., None] * P[0] + w1[..., None] * P[1] + w2[..., None] * P[2]
        sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        POS[sl][m] = p[m]; NRM[sl][m] = n; MASK[sl][m] = True; ntri += 1
np.savez_compressed(a.out, POS=POS, NRM=NRM, MASK=MASK)
print('triangles rasterised', ntri, 'covered texels %d (%.1f%%)' % (MASK.sum(), MASK.mean() * 100))
p = POS[MASK]; print('model bbox', p.min(0).round(3), p.max(0).round(3), '| ~%.2f mm per texel' % (1000 * np.median(
    np.linalg.norm(np.diff(POS, axis=1), axis=2)[MASK[:, 1:] & MASK[:, :-1]])))
