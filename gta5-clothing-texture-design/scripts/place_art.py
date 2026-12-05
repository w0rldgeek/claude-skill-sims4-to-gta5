"""Place a flat artwork (PNG with alpha) onto a clothing diffuse texture in real-world size, without UV distortion.
python3 place_art.py --posmap posmap.npz --base jbib_diff_000_a_uni.png --art logo.png --view front --center 0,0.33 \
                     --width 0.24 --out jbib_diff_000_a_uni.png [--style print|embroidery|puff|distressed] [--color 58,96,168]
                     [--region "abs(X)<0.24 & Y<0.06"] [--dds]

--view front|back|left|right : projection direction (front = artwork seen from the camera in front of the ped)
--center U,Z : horizontal offset (m, + = ped's left for front view) and height (m, GTA ped space: z=0 ~ pelvis, ~0.33 chest)
--width : artwork width on the body in metres (a chest logo 0.08-0.12, a big chest print 0.22-0.28, a back print 0.28-0.34)
--region : optional numpy expression over X, Y, Z (texel position) to limit where the art may land (e.g. keep it off sleeves)
--style  : print (flat ink, fabric shading kept), embroidery (satin stitch + raised edge), puff (stronger relief),
           distressed (cracked/worn print)
The output keeps the base texture's resolution and mode. Chain several calls to add several elements; --dds also writes the
DXT1 .dds with mipmaps next to the PNG. Texels per mm are printed: lines thinner than ~2 texels will shimmer in game."""
import argparse, os, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ap = argparse.ArgumentParser()
ap.add_argument('--posmap', required=True); ap.add_argument('--base', required=True); ap.add_argument('--art', required=True)
ap.add_argument('--view', default='front', choices=['front', 'back', 'left', 'right'])
ap.add_argument('--center', default='0,0.33'); ap.add_argument('--width', type=float, required=True)
ap.add_argument('--region'); ap.add_argument('--style', default='print', choices=['print', 'embroidery', 'puff', 'distressed'])
ap.add_argument('--color', help='recolour the art to R,G,B (keeps its alpha)'); ap.add_argument('--opacity', type=float, default=1.0)
ap.add_argument('--out', required=True); ap.add_argument('--dds', action='store_true'); ap.add_argument('--seed', type=int, default=1)
a = ap.parse_args()

pm = np.load(a.posmap); POS, NRM, MASK = pm['POS'], pm['NRM'], pm['MASK']
base_im = Image.open(a.base); mode = base_im.mode
base = np.asarray(base_im.convert('RGB')).astype(float)
S = base.shape[0]
if POS.shape[0] != S:   # posmap made for another size: resample nearest
    idx = (np.arange(S) * POS.shape[0] / S).astype(int)
    POS, NRM, MASK = POS[idx][:, idx], NRM[idx][:, idx], MASK[idx][:, idx]
X, Y, Z = POS[..., 0], POS[..., 1], POS[..., 2]

dirv = {'front': [0, -1, 0], 'back': [0, 1, 0], 'left': [1, 0, 0], 'right': [-1, 0, 0]}[a.view]
dirv = np.array(dirv, float)                          # direction from the body towards the viewer
up = np.array([0, 0, 1.]); u_ax = np.cross(up, dirv); u_ax /= np.linalg.norm(u_ax)   # screen-right as seen by the viewer
sel = MASK.copy()
if a.region: sel &= eval(a.region, {'abs': np.abs, 'np': np}, {'X': X, 'Y': Y, 'Z': Z})
p = POS[sel]; dep = p @ dirv; uu = p @ u_ax; vv = p[:, 2]
# z-buffer: only the surface closest to the viewer gets the art (no bleed onto the inside / the back)
res, tol = 0.002, 0.006
iu = np.floor(uu / res).astype(np.int64); iv = np.floor(vv / res).astype(np.int64)
key = (iu - iu.min()) * 1000003 + (iv - iv.min()); order = np.argsort(-dep)
uk, first = np.unique(key[order], return_index=True); top = dict(zip(uk, dep[order][first]))
vis = (dep >= np.array([top[k] for k in key]) - tol) & ((NRM[sel] @ dirv) > 0.2)

art = Image.open(a.art).convert('RGBA')
PPM = 4000                                            # art canvas: 0.25 mm per pixel
w_px = max(1, int(a.width * PPM)); h_px = max(1, int(art.height * w_px / art.width))
art = np.asarray(art.resize((w_px, h_px), Image.LANCZOS)).astype(float)
cu, cz = map(float, a.center.split(','))
x = ((uu - cu) * PPM + w_px / 2).astype(int); y = ((cz - vv) * PPM + h_px / 2).astype(int)
ok = vis & (x >= 0) & (y >= 0) & (x < w_px) & (y < h_px)
alpha = np.zeros((S, S)); rgb = np.zeros((S, S, 3))
ii = np.where(sel)
alpha[ii[0][ok], ii[1][ok]] = art[y[ok], x[ok], 3] / 255.0 * a.opacity
rgb[ii[0][ok], ii[1][ok]] = art[y[ok], x[ok], :3]
if a.color: rgb[:] = np.array(list(map(float, a.color.split(','))))
if alpha.max() == 0: raise SystemExit('artwork landed on no texel: check --center/--view/--region')

lum = base.mean(2); med = np.median(lum[MASK]) or 1
shade = np.clip(lum / med, 0.6, 1.25)[..., None]          # keeps folds/ribbing baked into the base
r = np.random.default_rng(a.seed)
col = rgb * shade
if a.style in ('embroidery', 'puff'):
    yy, xx = np.mgrid[0:S, 0:S]
    stitch = 1 + 0.03 * np.sin((xx + yy) * 2 * np.pi / 4.0) + 0.02 * gaussian_filter(r.standard_normal((S, S)), 0.6)
    m = gaussian_filter(alpha, 1.2); gy, gx = np.gradient(m)
    relief = np.clip(1 + (-gx - gy) * (6 if a.style == 'embroidery' else 11), 0.6, 1.4)
    col = rgb * (stitch * relief)[..., None] * np.clip(shade, 0.85, 1.1)
elif a.style == 'distressed':
    crack = gaussian_filter(r.standard_normal((S, S)), 1.5); crack = crack / crack.std()
    wear = gaussian_filter(r.standard_normal((S, S)), 25); wear = wear / wear.std()
    alpha *= np.clip(0.95 - 0.35 * (crack > 1.3) - 0.25 * np.clip(wear - 0.6, 0, 1), 0, 1)
out = base * (1 - alpha[..., None]) + col * alpha[..., None]
im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
im = im.convert(mode) if mode in ('RGB', 'RGBA', 'L') else im
if mode == 'RGBA':
    im.putalpha(base_im.getchannel('A'))
im.save(a.out)
nb = MASK[:, 1:] & MASK[:, :-1] & (alpha[:, 1:] > 0)
mm_per_texel = 1000 * np.median(np.linalg.norm(POS[:, 1:] - POS[:, :-1], axis=2)[nb]) if nb.any() else float('nan')
print('saved', a.out, base_im.size, mode, '| art covers %d texels | %.2f mm per texel there (keep strokes >= 2 texels)' % ((alpha > 0.5).sum(), mm_per_texel))
if a.dds:
    dds = os.path.splitext(a.out)[0] + '.dds'
    n = int(np.log2(min(base_im.size))) - 2          # mips down to 4x4, like game files
    subprocess.run(['convert', a.out, '-define', 'dds:compression=dxt1', '-define', f'dds:mipmaps={n}', dds], check=True); print('saved', dds)
