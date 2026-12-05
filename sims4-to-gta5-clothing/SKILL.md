---
name: sims4-to-gta5-clothing
description: Use when the user wants to convert, port or refit Sims 4 / TS4 / CC clothing (Sims 4 Studio .blend or FBX, s4studio_mesh) into GTA V / GTA 5 / FiveM / alt:V / RageMP freemode ped clothing (mp_f_freemode_01, mp_m_freemode_01: jbib, uppr, lowr ...), or to fix such a conversion that clips, hugs the body, shows seams or z-fighting in OpenIV. Produces CodeWalker XML (gen8 + gen9) via Blender + Sollumz, verified with renders.
---

# Sims 4 → GTA V: clothing for the freemode ped

Reply in the user's language. Output: CodeWalker XML (`.ydd.xml` + embedded texture folder) for gen8 (legacy) and gen9
(Enhanced), diffuse textures for the `.ytd`, the `.blend` scene and QA renders.

Everything below is scripted in `scripts/` next to this file (called `$S` here). Run the scripts, read their printed
numbers, look at the renders. Only edit a script when a garment needs something it doesn't cover.

| step | script | runs in |
|---|---|---|
| environment | `setup_env.sh` | shell |
| 1 extract the Sims scene | `01_extract_sims.py` | Blender |
| 2 refit to the GTA body | `02_fit.py` | python3 |
| 3 skin weights | `03_weights.py` | python3 |
| 4 textures | `04_textures.py` | python3 + ImageMagick |
| 5 build + export | `05_build_blender.py` | Blender + Sollumz |
| 6 patch metadata + zip | `06_patch_and_pack.py` | python3 |
| 7 QA renders | `07_render_check.py`, `contact_sheet.py`, `check_tangents.py` | Blender / python3 |

## 0. Inputs (ask for anything missing)
- **Sims source**: Sims 4 Studio `.blend` or `.fbx` export of the garment. It holds the garment `s4studio_mesh_*`, the Sims
  rig and the bare Sims body `top`/`bottom`. Plus textures: diffuse swatches (PNG 2048×4096 with alpha), `normal.png`,
  `specular.png`.
- **GTA body as CodeWalker XML**: `mp_f_freemode_01.yft.xml` (or `mp_m_…`) and the body parts of the slot:
  `uppr_*_r.ydd.xml`, `lowr_*_r.ydd.xml`, and for renders also `head_*`, `feet_*`. The user exports them from
  OpenIV/CodeWalker.
- If the user brings a GTA model someone else already converted and it has stacked layers or ragged seams, ask for the Sims
  source and start over. Patching someone else's hidden layers never worked.
- Slot names: tops → `jbib_000_u` (template body part `uppr`), trousers → `lowr_000_u` (template `lowr`, use
  `--keep-legs` in step 3).

## 1. Environment
```bash
bash $S/setup_env.sh          # Blender 4.5 LTS + latest Sollumz + szio + scipy into /opt, prints BLENDER=...
```
It needs network access. If downloads get 403 from the proxy, the domains have to be allowed in the **cloud environment**
settings (chat title ▾ → Edit cloud environment → Network access: Custom), not in "Site permissions" (that is only the
browser). Domains: download.blender.org, github.com, codeload.github.com, objects.githubusercontent.com,
api.github.com, raw.githubusercontent.com, pypi.org, files.pythonhosted.org. A new chat picks the change up. In Claude
Code on your own machine the same script works, or point `$BLENDER` at an installed Blender 4.x with Sollumz.

## 2. Extract and inspect
```bash
$BLENDER -b --factory-startup --python $S/01_extract_sims.py -- hoodie.blend work/sims.pkl
```
It prints every mesh with vertex count and bbox. **The garment is `s4studio_mesh_*`, not `top`/`bottom`.** Those are
the bare Sims body, and fitting them gives skin-tight clothes (this mistake already cost a full redo). Pass
`--garment NAME` / `--body NAME` if names differ.

## 3. Refit (`02_fit.py`)
```bash
python3 $S/02_fit.py --sims work/sims.pkl --skel mp_f_freemode_01.yft.xml \
  --body uppr_015_r.ydd.xml lowr_015_r.ydd.xml --diffuse 1.png --out work/fit.pkl \
  [--relax-box 0.09,0.37,-0.06,0.18,0.13]   # optional: smooth crumpled pocket openings
```
What it does, and why:
- Bone retarget with the Sims weights: rotation plus scale along the bone per chain (clavicle/upper arm/forearm/hand,
  neck, head). The torso uses a piecewise height map from crotch/pelvis/neck landmarks (auto-measured; override with
  `--crotch SIMS_Z,GTA_Z`) and a `--y-shift` (0.022).
- **Body delta**: each cloth point moves exactly as the body surface under it moved Sims→GTA. This keeps the original
  ease and cut. `--mode ease` (re-applying the offset along the GTA normal) exists only for comparison, because it bulges
  the sides and waist.
- Smoothing of that correction field (`--smooth 25`). Clearance `--clear 0.012` against GTA torso and arms only:
  thighs and hands cause false pushes.
- Armpits: sleeve points inside the side panel are pushed out, then Taubin-relaxed (λ 0.5 / μ −0.52) and re-cleared.
- Components that are fully transparent on the diffuse (hand/neck placeholders) are dropped automatically.

Read the printout: landmarks, clearance rounds (the max should drop), `clearance 1st pct` ≥ ~8 mm.

## 4. Weights, textures, build
```bash
python3 $S/03_weights.py --fit work/fit.pkl --skel mp_f_freemode_01.yft.xml --body uppr_015_r.ydd.xml lowr_015_r.ydd.xml --out work/weights.pkl
python3 $S/04_textures.py --diffuse 1.png 2.png 3.png --normal normal.png --spec specular.png --out tex --prefix jbib --id 000
$BLENDER -b --factory-startup --python $S/05_build_blender.py -- --fit work/fit.pkl --weights work/weights.pkl \
  --template uppr_015_r.ydd.xml --skel mp_f_freemode_01.yft.xml --tex tex --name jbib_000_u --out export
python3 $S/06_patch_and_pack.py --export export --tex tex --name jbib_000_u --skel mp_f_freemode_01.yft.xml --zip out/jbib_000_u_gta5.zip
```
- Weights: <15 mm from the skin → GTA body weights (moves like the skin); >50 mm → Sims weights mapped to GTA bones;
  blended in between. Fingers → Hand; for tops, thighs → Pelvis. Max 4 bones.
- Textures: the Sims atlas half (`--half lower`, the same flag in step 5 doubles UV v), transparent texels filled from the
  nearest opaque one (no dark mip halos). Sims normal X is in alpha and Y in green, so Z is rebuilt. Swatches → `_a_`,
  `_b_`, `_c_`… DDS with full mip chains.
- Build: imports the GTA body part as a ready ped drawable and swaps in the garment mesh (UV0 + UV1, colours
  `(1, 0.5, 0, 1)` / `0`, custom normals smoothed across UV seams but never between outer and inner layers). The inner
  copy of double-sided areas is offset 1.5 mm. **Never hide a surface 1–5 mm under another to "glue" it**: OpenIV and
  the game show it as jagged teeth and dark dots.
- Patch: Usage, size, MipLevels and Format from the DDS headers, Unk32 128. Binary `.ydd/.ytd` can't be made here
  (PyMateria is Windows-only), so the user runs CodeWalker → Import XML.

## 5. Verify before delivery (mandatory)
```bash
$BLENDER -b --factory-startup --python $S/07_render_check.py -- --blend export/jbib_000_u.blend --skel mp_f_freemode_01.yft.xml \
  --body uppr_015_r.ydd.xml lowr_015_r.ydd.xml head_021_r.ydd.xml feet_002_u.ydd.xml \
  --tex tex/jbib_diff_000_a_uni.png --normal tex/jbib_normal_000.png --out checks --pose
python3 $S/contact_sheet.py checks checks/sheet.png
python3 $S/check_tangents.py export/gen8/jbib_000_u.ydd.xml uppr_015_r.ydd.xml
```
Look at the sheet yourself (Read the PNG). It has four rows:
- **clay**: red = back faces visible, which means holes, flipped faces or body poking through. A little red inside the
  cuffs and the hood opening is normal.
- **harsh**: a low sun shows dents, ridges, crumpled pockets and seam lines. Zoom in (crop) on anything suspicious.
- **tex**: diffuse + normal map, checks for UV/texture mistakes.
- **pose**: arm up, elbow bent, torso bent. Skin must not poke through at armpits/elbows/waist.
- Tangents: the `w == formula` value must match the game body part (≈0.0). If it doesn't, normal-map lighting is flipped.
- Compare silhouettes with the Sims source when the user cares about the cut.

Fix by adjusting the fit (more `--smooth`, a `--relax-box`, `--clear`) and re-run steps 3–7. Say honestly that it was
not tested in game or OpenIV.

## 6. Delivery
- Send the contact sheet (or the best renders) and the zip with SendUserFile (in Claude Code: give the paths). Add a few
  lines on what changed and any small known issues.
- The zip README explains CodeWalker import. For add-on/FiveM packs, point to Durty Cloth Tool / `.ymt` editing for slot
  registration.

## Common complaints → cause
- "It hugs the body": the Sims body mesh was converted instead of `s4studio_mesh_*`.
- "Bulge on the side / waist": `--mode ease` or no body delta.
- "Line / teeth on a seam, dark dots in OpenIV": a hidden duplicate layer. Delete it, or offset the inner layer ≥1.5 mm.
- "Ragged / dark spots at the pocket": crumpled geometry under a strong normal map. Use a `--relax-box` and soften the
  normal map there.
- "Odd lighting / relief inverted": tangent sign, see `check_tangents.py`.
- "Body pokes through when moving": weights. Check the pose row, lower `--near` in `03_weights.py`.
