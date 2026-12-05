---
name: sims4-to-gta5-clothing
description: Convert The Sims 4 clothing (FBX/.blend) into GTA 5 freemode ped clothing (mp_f/mp_m_freemode_01) with Blender + Sollumz, refitted to the GTA body and verified before delivery.
---

# Sims 4 → GTA 5: clothing for the freemode ped

Reply in the user's language. The result is CodeWalker XML (`.ydd.xml` + `.ytd.xml` + `.dds` folders) for gen8 and gen9, a `.blend` scene and preview renders.

## 0. Inputs
- The Sims 4 source: FBX or .blend (garment meshes `s4studio_mesh_*`, the Sims rig, Sims body meshes `top`/`bottom`) and textures: several diffuse swatches (PNG 2048×4096 with alpha), `normal.png`, `specular.png`, `specular.mask.png`.
- The GTA body in XML: `mp_f_freemode_01.yft.xml` (skeleton) and the slot body parts (`uppr_*`, `lowr_*`, `feet_*`, `head_*` `.ydd.xml`).
- If the user gives a GTA model someone else already converted and it has problems (stacked layers, ragged seams), ask for the Sims source and start over. Patching someone else's layers does not work.

## 1. Environment
- Network access is required. If `curl` gets 403 from the proxy, the domains are added in the cloud environment settings (▾ next to the chat title → Edit cloud environment → Network access: Custom), NOT in "Site permissions" (that only controls the browser). New settings apply only in a new chat. Domains: download.blender.org, github.com, codeload.github.com, objects.githubusercontent.com, api.github.com, raw.githubusercontent.com, pypi.org, files.pythonhosted.org.
- Blender 4.5 LTS (linux tar.xz from download.blender.org) and Sollumz (git clone of the latest release; check `blender_manifest.toml` for compatibility). In Blender's Python: `ensurepip`, `pip install szio==<version from Sollumz/dependencies.py>`, scipy. Symlink the add-on into `~/.config/blender/<ver>/scripts/addons/Sollumz`.
- Importing the body: `import_settings.dwd_import_external_skeleton='SAVED'`, `dwd_import_external_skeleton_saved_path=<yft.xml>`, `split_by_group=False`, `bpy.ops.sollumz.import_assets(directory=..., files=[{'name': ...}])`.

## 2. Analyse the source
1. Export from the .blend/FBX: vertices in world space, polygons, UV0 per loop, weights by vertex-group name; the same for the Sims body meshes `top`/`bottom`; rig bone positions (`head_local` in world space).
2. The garment is `s4studio_mesh_*`, NOT `top`/`bottom` (those are the bare Sims body). Mixing them up has already cost a full redo.
3. Find connected components (weld vertices by position at 1e-5). Render them colour-coded and textured. Remove transparent placeholders (components whose UVs land on diffuse alpha < 128): hands, neck fillers and the like.
4. Check for duplicate faces (double-sided areas). Do not delete them; they are handled in step 5.

## 3. Refit to the GTA body (the core)
- Bone retarget (LBS with the Sims weights): for each chain (clavicle/upper arm/forearm/hand L and R; neck; head), rotation plus scale along the bone, Sims → GTA. Torso: a piecewise-linear height map by landmarks (crotch, pelvis, neck) Sims → GTA, plus a Y offset.
- Then the body delta: for each garment point find the closest point on the retargeted Sims body, find where that point lands on the GTA body, and move the garment by that difference (`corr = closest_on_GTA(cs) - cs`). Do NOT recompute the fabric offset along the GTA body normal: that creates bulges on the sides and waist.
- Smooth the correction field over the welded topology (about 25–60 iterations).
- Clearance 8–12 mm: test only against the GTA torso and arms (exclude thighs and hands, otherwise you get false pushes); several rounds with the push smoothed.
- Armpits: the sleeve often enters the side panel. Push sleeve points out of the torso panel and relax the area (Taubin λ = 0.5 / μ = −0.52).
- Crumpled areas (pocket slits, side seams): local Taubin smoothing with a soft weight, then re-check clearance.
- Trousers from Sims: remap height by crotch/knee/waist; pull the waistband in to close the seam with the torso.
- NEVER hide one surface 1–5 mm under another to "glue" them: in OpenIV and in game it shows through as jagged teeth. Either delete the doubled layer or, only for the inside of double-sided areas, offset it by at least 1.5 mm.

## 4. Skin weights
- Near the skin (< 15 mm): GTA body weights (barycentric from the closest triangle of uppr/lowr). On loose fabric (> 50 mm): the Sims weights mapped to GTA bones (Clavicle, UpperArm, ArmRoll, Forearm, ForeArmRoll, Elbow, Hand, Spine1–3, Neck_1, Pelvis). Blend smoothly in between. Merge fingers and ThighRoll into Hand/Pelvis. At most 4 bones, normalised.

## 5. Build in Blender and export
- Open a .blend with the imported body of the target slot (for example uppr for jbib). Create the mesh from vertices/polygons, UV `UVMap 0` plus a copy `UVMap 1`, colours `Color 1` = (1, 128/255, 0, 1) and `Color 2` = 0 via `foreach_set('color_srgb', ...)`.
- Sims UVs: the garment is in the lower half of the 1:2 atlas → `v * 2` (or crop the needed region and remap).
- Normals: average across UV seams, but never mix the outer and inner copies (check the sign of the dot product). Offset the inside of double-sided areas 1.5 mm inwards.
- Material: a copy of the body's ped material; swap `DiffuseSampler`/`BumpSampler`/`SpecSampler`; set parameters with `node.set(0, value)`.
- Replace `data` on the drawable-model object, clear and recreate vertex groups, `sz_lods.high.mesh = me`, other LODs = None. Rename (`jbib_000_u`, `lowr_000_u`, …).
- Export: `export_settings.target_formats = {'CWXML'}`, `bpy.ops.sollumz.export_assets(directory=..., direct_export=True)` → gen8 and gen9. Binary files cannot be built here (PyMateria is Windows-only); the user runs CodeWalker → Import XML.
- After export, patch the TextureDictionary: Usage (NORMAL/SPECULAR), MipLevels from the DDS header, Format, Unk32 = 128.
- Check tangents: the sign of w must match the vanilla body's convention (compare with the body's uppr/lowr in a script); no zero normals; weights sum to 255.

## 6. Textures
- Diffuse: crop the garment area, fill transparent pixels with the nearest opaque ones (distance_transform_edt indices), keep the resolution. Each Sims swatch → its own `*_diff_000_<a..d>_uni`.
- Sims normal map: X in alpha, Y in green → rebuild Z and write RGB.
- Specular: intensity from specular + mask, low for fabric.
- DDS with ImageMagick: `-define dds:compression=dxt1 -define dds:mipmaps=N` (specular: dxt5). `.ytd.xml` with the real Width/Height/MipLevels.

## 7. Verify before delivery (mandatory)
- Cycles renders on the full body (torso/legs/feet/head from the user's XML): front, 3/4, side, back.
- Harsh light (sun, angle 0.02) plus a "backfaces in red" shader: look for layers showing through, gaps, ragged edges; zoom into problem areas.
- Pose: arm forward/up, elbow bent, torso bent, a step. The body must not poke through.
- Cross-sections/silhouettes (matplotlib) of the Sims source vs the result: shape and cut must match.
- State honestly that it has not been checked in game or in OpenIV.

## 8. Delivery
- Archive: gen8/, gen9/, `*.ytd.xml` with their dds folders, the skeleton, blender/*.blend, _source_png/, preview, README (what was done, how to build in CodeWalker, renaming the slot, Durty Cloth Tool for add-ons).
- Send the preview and the zip with SendUserFile and briefly describe the changes and any known minor issues.

## Common complaints and their causes
- "It hugs the body": the Sims body mesh was used instead of the garment mesh.
- "Bulge on the side": offset along the GTA normal instead of the body delta.
- "Line/teeth on a seam, dark dots in OpenIV": a layer hidden under another layer; remove it.
- "Spots/ragged edges at the pocket": crumpled geometry plus harsh normal-map relief; smooth the geometry and soften the normal map locally.
- "Odd lighting on the relief": tangent sign.
