"""Fix embedded-texture metadata in Sollumz CodeWalker XML exports, write the diffuse .ytd.xml files and pack the result.
python3 06_patch_and_pack.py --export export/ --tex tex/ --name jbib_000_u --skel mp_f_freemode_01.yft.xml \
       --zip out/hoodie_gta5.zip [--preview checks/sheet.png]

For every <Item> of the embedded TextureDictionary: Usage (NORMAL/SPECULAR/DIFFUSE from the name), Width/Height/MipLevels/
Format read from the DDS header, Unk32=128 (what game files use). For every diffuse variant in --tex a
<prefix>_diff_<id>_<letter>_uni.ytd.xml + .dds folder is written into gen8/ and gen9/. The zip holds gen8/, gen9/, the
skeleton, blender/<name>.blend, _source_png/, the preview and a README for CodeWalker import."""
import argparse, os, re, struct, glob, zipfile, shutil

ap = argparse.ArgumentParser()
ap.add_argument('--export', required=True); ap.add_argument('--tex', required=True); ap.add_argument('--name', required=True)
ap.add_argument('--skel'); ap.add_argument('--zip', required=True); ap.add_argument('--preview', nargs='*', default=[])
a = ap.parse_args()

def dds_info(p):
    h = open(p, 'rb').read(128)
    hgt, wid = struct.unpack('<II', h[12:20]); mips = max(1, struct.unpack('<I', h[28:32])[0]); four = h[84:88].decode('ascii', 'replace')
    return wid, hgt, mips, {'DXT1': 'D3DFMT_DXT1', 'DXT3': 'D3DFMT_DXT3', 'DXT5': 'D3DFMT_DXT5', 'ATI2': 'D3DFMT_ATI2', 'BC5U': 'D3DFMT_ATI2'}.get(four, 'D3DFMT_A8R8G8B8')

def setv(item, tag, val, attr=True):
    new = f'<{tag} value="{val}" />' if attr else f'<{tag}>{val}</{tag}>'
    pat = rf'<{tag} value="[^"]*"\s*/>' if attr else rf'<{tag}>[^<]*</{tag}>'
    if re.search(pat, item): return re.sub(pat, new, item)
    return item.replace('</Name>', '</Name>\n          ' + new, 1)

xmls = glob.glob(os.path.join(a.export, '**', a.name + '.ydd.xml'), recursive=True)
if not xmls: raise SystemExit('no %s.ydd.xml under %s' % (a.name, a.export))
for x in xmls:
    t = open(x, encoding='utf8').read()
    if '<TextureDictionary>' not in t: print(x, 'no embedded textures'); continue
    head, rest = t.split('<TextureDictionary>', 1); td, tail = rest.split('</TextureDictionary>', 1)
    def fix(m):
        item = m.group(0); name = re.search(r'<Name>(.*?)</Name>', item).group(1)
        dds = os.path.join(os.path.dirname(x), a.name, name + '.dds')
        if not os.path.exists(dds): dds = os.path.join(a.tex, name + '.dds')
        w, h, mips, fmt = dds_info(dds)
        usage = 'NORMAL' if '_normal_' in name else 'SPECULAR' if '_spec_' in name else 'DIFFUSE'
        for tag, val in (('Unk32', 128), ('Width', w), ('Height', h), ('MipLevels', mips)): item = setv(item, tag, val)
        item = setv(item, 'Usage', usage, False); item = setv(item, 'Format', fmt, False)
        print(os.path.relpath(x, a.export), name, usage, w, h, 'mips', mips, fmt)
        return item
    td = re.sub(r'<Item>.*?</Item>', fix, td, flags=re.S)
    open(x, 'w', encoding='utf8').write(head + '<TextureDictionary>' + td + '</TextureDictionary>' + tail)

YTD = '''<?xml version="1.0" encoding="UTF-8"?>
<TextureDictionary>
 <Item>
  <Name>{n}</Name>
  <Unk32 value="128" />
  <Usage>DIFFUSE</Usage>
  <UsageFlags>X1024, UNK24</UsageFlags>
  <ExtraFlags value="0" />
  <Width value="{w}" />
  <Height value="{h}" />
  <MipLevels value="{m}" />
  <Format>{f}</Format>
  <FileName>{n}.dds</FileName>
 </Item>
</TextureDictionary>
'''
diffs = sorted(glob.glob(os.path.join(a.tex, '*_diff_*.dds')))
for gen in sorted({os.path.dirname(x) for x in xmls}):
    for d in diffs:
        n = os.path.basename(d)[:-4]; w, h, m, f = dds_info(d)
        os.makedirs(os.path.join(gen, n), exist_ok=True); shutil.copy(d, os.path.join(gen, n, n + '.dds'))
        open(os.path.join(gen, n + '.ytd.xml'), 'w').write(YTD.format(n=n, w=w, h=h, m=m, f=f))
    print(os.path.relpath(gen, a.export), 'ytd.xml written:', len(diffs))
os.makedirs(os.path.dirname(os.path.abspath(a.zip)), exist_ok=True)
readme = f"""{a.name} - GTA V ped component (CodeWalker XML)

gen8/ = legacy GTA V, gen9/ = Enhanced. Import with CodeWalker RPF Explorer -> Import XML
(select {a.name}.ydd.xml, the folder {a.name}/ with the embedded textures must sit next to it).
Import every <prefix>_diff_<id>_<letter>_uni.ytd.xml the same way (its .dds folder next to it): one .ytd per colour.
Replacing a vanilla item: rename 000 to the slot number in file names and texture names. Add-on / FiveM: register the
component with Durty Cloth Tool or grzyClothTool. blender/{a.name}.blend opens in Blender + Sollumz (Windows + PyMateria
exports binaries directly). _source_png/ holds every texture as PNG.
"""
with zipfile.ZipFile(a.zip, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(a.export):
        for fn in files:
            p = os.path.join(root, fn)
            if fn.endswith('.blend1'): continue
            z.write(p, 'blender/' + fn if fn.endswith('.blend') else os.path.relpath(p, a.export))
    for p in sorted(glob.glob(os.path.join(a.tex, '*.png'))): z.write(p, '_source_png/' + os.path.basename(p))
    for p in a.preview: z.write(p, 'preview/' + os.path.basename(p))
    if a.skel: z.write(a.skel, os.path.basename(a.skel))
    z.writestr('README.txt', readme)
print('packed', a.zip, os.path.getsize(a.zip) // 1024, 'KB')
