"""Sims 4 textures -> GTA ped textures (PNG + DDS with mipmaps).
python3 04_textures.py --diffuse 1.png [2.png ...] --normal normal.png --spec specular.png --out tex/ --prefix jbib --id 000 [--half lower|full] [--size 2048]

Sims clothing UVs live in one half of the atlas (CAS: lower half for most body parts). --half lower crops that half and the
mesh UV v is doubled in 05_build (same flag). Transparent pixels are filled from the nearest opaque texel (no dark halos
under mip-mapping). Sims normal maps store X in alpha and Y in green -> Z is rebuilt. Sims specular -> GTA spec (R=intensity,
G=glossiness, B=fresnel-ish, A=mask). Diffuse variants get letters a, b, c... in the order given."""
import argparse, os, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

ap = argparse.ArgumentParser()
ap.add_argument('--diffuse', nargs='+', required=True); ap.add_argument('--normal'); ap.add_argument('--spec')
ap.add_argument('--out', required=True); ap.add_argument('--prefix', default='jbib'); ap.add_argument('--id', default='000')
ap.add_argument('--half', default='lower', choices=['lower', 'upper', 'full'])
ap.add_argument('--size', type=int, default=0, help='output size (default: keep the source resolution of the cropped part)')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

def crop(im):
    W, H = im.size
    if a.half == 'full': return im
    return im.crop((0, H // 2, W, H)) if a.half == 'lower' else im.crop((0, 0, W, H // 2))

def fill(rgba):
    rgb = rgba[..., :3].copy(); m = rgba[..., 3] > 8
    if m.all() or not m.any(): return rgb
    _, (iy, ix) = distance_transform_edt(~m, return_indices=True)
    return rgb[iy, ix]

def square(im, size=None):
    s = size or a.size or max(im.size)
    return im.resize((s, s), Image.LANCZOS) if im.size != (s, s) else im

def dds_mips(png, fmt):
    """DXT with mips down to 4x4 (what game files use: 2048 -> 10 levels)."""
    out = png[:-4] + '.dds'
    n = int(np.log2(min(Image.open(png).size))) - 2
    subprocess.run(['convert', png, '-define', f'dds:compression={fmt}', '-define', f'dds:mipmaps={n}', out], check=True)
    return out

for k, p in enumerate(a.diffuse):
    im = crop(Image.open(p).convert('RGBA'))
    rgb = fill(np.array(im))
    fn = os.path.join(a.out, f'{a.prefix}_diff_{a.id}_{chr(97 + k)}_uni.png')
    square(Image.fromarray(rgb)).save(fn); print('diffuse', fn, dds_mips(fn, 'dxt1'))
if a.normal:
    n = np.array(crop(Image.open(a.normal).convert('RGBA'))).astype(np.float64)
    x = n[..., 3] / 255 * 2 - 1; y = n[..., 1] / 255 * 2 - 1
    if np.ptp(n[..., 3]) < 4:          # already a regular RGB normal map
        x = n[..., 0] / 255 * 2 - 1
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    N = (np.stack([x, y, z], -1) * 0.5 + 0.5) * 255
    fn = os.path.join(a.out, f'{a.prefix}_normal_{a.id}.png')
    square(Image.fromarray(N.round().astype(np.uint8))).save(fn); print('normal', fn, dds_mips(fn, 'dxt1'))
if a.spec:
    s = np.array(crop(Image.open(a.spec).convert('RGBA'))).astype(np.float64)
    src = s[..., 1] if s[..., :3].max(-1).mean() == s[..., 1].mean() else s[..., :3].mean(-1)   # Sims spec often lives in G only
    inten = src * 0.2                       # cloth: weak, broad highlight (GTA ped spec R/G/B ~ 20-35)
    sp = np.stack([inten, inten * 0.9, inten * 0.7, np.full_like(inten, 255)], -1)
    fn = os.path.join(a.out, f'{a.prefix}_spec_{a.id}.png')
    sm = Image.fromarray(sp.clip(0, 255).astype(np.uint8), 'RGBA')
    square(sm, (a.size or max(sm.size)) // 2 if a.size else max(sm.size)).save(fn); print('spec', fn, dds_mips(fn, 'dxt5'))
