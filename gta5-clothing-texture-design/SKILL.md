---
name: gta5-clothing-texture-design
description: Design prints and graphics for an existing GTA 5 clothing model - concepts for approval first, then distortion-free application onto the texture across UV seams and packing into .ytd.
---

# Texture design for GTA 5 clothing

Reply in the user's language. Work on the texture only: never change geometry, UVs, resolution or format (usually 2048, DXT1).

## Working with the user (important)
1. First ask about the brand, references, colours and placement. If there is a reference image, break down what is in it: typeface, outlines, orbits/accents, badges, finish (embroidery/print/puff), fabric colour, size and placement.
2. Show 2–5 concepts on the model (3/4 and back renders) plus a separate sheet of logos. Do not put anything into the final game files until the user has chosen.
3. Do not copy brands (logos, crosses, signature marks), only the mood. Draw every mark yourself. Use only free fonts (Google Fonts, OFL), downloaded from raw.githubusercontent.com/google/fonts.
4. If the user says it does not look fashionable, do not defend it; offer other directions and say concretely how they differ.

## Applying the artwork
- Build a texel position map: rasterise every model triangle into UV space (2048²) → a 3D position and normal for every texel (`posmap.npz`).
- Draw the artwork on a flat canvas in 3D coordinates (metres, about 4000 px/m), then project it onto the texture along a view direction (front [0, −1, 0], back [0, 1, 0], sleeve: outward from the shoulder–wrist axis) with a visibility test (z-buffer on a 2 mm grid) and a normal threshold. This way lettering does not break at UV seams and does not end up under the arms or hood. Limit the region (|x|, height, distance to the sleeve axis).
- Density: about 1.5 mm per texel on the chest at 2048, so lines thinner than about 3 mm turn into noise. For the game version thicken outlines and drop hairlines; if fine detail is needed, offer 4096.
- Finish: heather/wash with noise; embroidery as a fine diagonal stitch plus a light emboss (alpha gradient). Keep fabric folds by multiplying with the base's relative luminance, but do not darken folds under the embroidery itself.
- Each colourway is its own diffuse with a matched ink colour.
- Raised embroidery/puff in game: optionally through the normal map (blend in relief by the alpha).

## Verification
- Cycles renders on the model: front, 3/4, side, back, chest close-up (lens 150). Check readability at game resolution, distortion at seams and symmetry.

## Delivery
- Convert to DDS (ImageMagick dxt1 with mipmaps), `.ytd.xml` with the correct sizes; do not touch the `.ydd` model.
- An archive plus separate transparent PNGs of the prints (light and dark versions) for editing and real-world printing.
- Briefly: what is placed where, colours, fonts (and their licence), limitations.
