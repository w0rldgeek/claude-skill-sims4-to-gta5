---
name: gta5-clothing-texture-design
description: Use when the user wants a print, logo, embroidery, graphic or new colourway on an existing GTA V / GTA 5 / FiveM clothing model (hoodie, tee, jacket, trousers .ydd + .ytd), e.g. for their own clothing brand. Shows several concepts for approval first, then applies the chosen design to the texture in real-world size without UV distortion and packs DDS for the .ytd. Texture only: geometry and UVs stay untouched.
---

# Texture design for GTA V clothing

Reply in the user's language. Work on the texture only: never change geometry, UVs, resolution or format (usually 2048²,
DXT1). Scripts are in `scripts/` next to this file (`$D` below). Rendering on the body uses `07_render_check.py` from
the `sims4-to-gta5-clothing` skill (same repo).

## 1. Talk first, then design (important)
1. Ask about the brand, references, colours, placement and finish (print / embroidery / puff / distressed). If there is a
   reference image, break it down: typeface style, outlines, accents/orbits, badges, finish, fabric colour, size and
   placement.
2. **Never copy a brand** (logos, crosses, signature marks). Take only the mood and draw every mark yourself. Fonts: free
   ones only (Google Fonts, OFL) from raw.githubusercontent.com/google/fonts. Mention the licence at delivery.
3. Show **2–5 concepts** on the model (front, 3/4 and back renders) plus a separate logo sheet. Nothing goes into the
   final game files until the user picks one and confirms the details (which logo, text, colours, placement, extra
   elements).
4. If the user says it doesn't look fashionable, don't defend it. Offer clearly different directions and say what
   changes.

## 2. Position map (once per model)
```bash
python3 $D/posmap.py --ydd jbib_000_u.ydd.xml --size 2048 --out posmap.npz
```
For every texel it stores the 3D point and normal (reads the CodeWalker XML; export it from OpenIV/CodeWalker if only
the binary exists). It prints the mm-per-texel density: ~1.4–1.8 mm on a 2048 hoodie chest.

## 3. Draw the art, then place it
- Draw each element as a flat RGBA PNG (Pillow: text with OFL fonts, shapes). Make it at least 1000 px wide and
  transparent around it.
- **Density rule**: a stroke must be ≥ 2 texels (≈3–4 mm on the body at 2048). Hairlines and tiny text turn to noise in
  game, so thicken outlines. If fine detail is essential, offer 4096 (it is the one thing that changes the texture size,
  and only with the user's OK).
```bash
python3 $D/place_art.py --posmap posmap.npz --base jbib_diff_000_a_uni.png --art chest.png \
  --view front --center 0,0.33 --width 0.22 --style embroidery --region "abs(X)<0.24" --out out/jbib_diff_000_a_uni.png
python3 $D/place_art.py --posmap posmap.npz --base out/jbib_diff_000_a_uni.png --art back.png \
  --view back --center 0,0.30 --width 0.30 --style print --out out/jbib_diff_000_a_uni.png --dds
```
- The art is sized in metres on the body and projected along the view with a z-buffer, so lettering doesn't break at UV
  seams and doesn't land inside the hood or under the arms. `--region` keeps it off sleeves, the hood and so on
  (expressions over texel X/Y/Z).
- Placement guide (female freemode, z in metres): chest logo z≈0.30–0.36, width 0.08–0.12 (small) or 0.20–0.26
  (statement). Back z≈0.20–0.40, width 0.28–0.34; check that the hood doesn't cover it. Sleeves: `--view left/right`.
- Styles: `print` keeps the fabric folds, `embroidery` adds satin stitch and a raised edge, `puff` stronger relief,
  `distressed` cracks and wear. `--color R,G,B` recolours an element per colourway.
- Each colourway is its own diffuse (`_a_`, `_b_`…). Run the same placements on each base with a matched ink colour.

## 4. Verify
Render on the body (front, 3/4, side, back) with `07_render_check.py --tex out/jbib_diff_000_a_uni.png` and crop a chest
close-up. Check readability, the mirror direction of text, symmetry, seams, and the hood/arms covering the art.

## 5. Delivery
- DDS with mipmaps (`--dds`, DXT1) for the `.ytd`. The `.ydd` model is not touched.
- Separate transparent PNGs of every print (light and dark versions) for editing or real-world printing.
- A short note: what goes where, sizes in cm, colours (hex), fonts and their licences, limitations.
