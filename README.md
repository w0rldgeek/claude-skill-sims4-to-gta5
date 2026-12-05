# Claude Skill: Sims 4 → GTA 5 Clothing

**English** · [Русский](README.ru.md)

Two skills for [Claude](https://claude.ai) that turn **The Sims 4** clothing into ready-to-use **GTA 5** clothing for the freemode ped (`mp_f_freemode_01` / `mp_m_freemode_01`), and help you design prints for it.

Claude does the whole job: it installs **Blender** and **Sollumz** in its own workspace, takes the garment apart, refits it to the GTA body while **keeping the original cut**, transfers skin weights, converts the textures, exports **CodeWalker XML** for both game generations, and checks the result with renders before handing it over.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Contents

- [What's inside](#whats-inside)
- [What you get](#what-you-get)
- [How the conversion works](#how-the-conversion-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Getting the files into the game](#getting-the-files-into-the-game)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Credits](#credits)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## What's inside

| Skill | What it does |
|---|---|
| [`sims4-to-gta5-clothing`](sims4-to-gta5-clothing/SKILL.md) | Full pipeline from a Sims 4 FBX/.blend to `.ydd.xml` + `.ytd.xml`: mesh analysis, bone retargeting, refit without bulges or clipping, skin weights, textures (including the Sims normal-map encoding), Sollumz export, checks under harsh light and in a pose. |
| [`gta5-clothing-texture-design`](gta5-clothing-texture-design/SKILL.md) | Print and graphic design for an existing GTA 5 garment: several concepts for your approval first, then the artwork is projected onto the 3D model (no breaks at UV seams) and packed into `.ytd`. Geometry and UVs are never touched. |

## What you get

```
<item>/
├── gen8/                         # GTA V Legacy / FiveM
│   ├── jbib_000_u.ydd.xml        # model
│   ├── jbib_000_u/               # embedded normal + specular .dds
│   ├── jbib_diff_000_a_uni.ytd.xml
│   ├── jbib_diff_000_a_uni/      # diffuse .dds (one folder per colour)
│   └── ...
├── gen9/                         # GTA V Enhanced
├── mp_f_freemode_01.yft.xml      # skeleton used
├── blender/<item>.blend          # Sollumz scene, editable
├── _source_png/                  # all textures as PNG
├── preview.png                   # renders on the body
└── README.txt                    # what was done + how to build
```

Every Sims colour swatch becomes its own texture variant (`a`, `b`, `c`, `d` …).

## How the conversion works

1. **Mesh analysis.** Claude finds the actual garment (`s4studio_mesh_*`), not the Sims body (`top`/`bottom`), splits it into parts and removes transparent placeholders such as hands or neck fillers.
2. **Bone retargeting.** Clavicles, arms, forearms and hands are moved from the Sims rig to the GTA skeleton; the torso is remapped by height landmarks (crotch, pelvis, neck).
3. **Body delta refit.** Each point of the garment is moved exactly as much as the GTA body differs from the Sims body, so the garment keeps its own shape: oversize stays oversize, loose stays loose.
4. **Clearance.** The fabric is kept 8–12 mm away from the GTA torso and arms; armpits and crumpled areas such as pocket slits are relaxed. No hidden layers are left under other layers, since they z-fight in OpenIV and in game.
5. **Skin weights.** Near the skin the weights come from the GTA body; on loose fabric they come from the original Sims weights mapped onto GTA bones, with a smooth blend between the two.
6. **Textures.** The garment area is cut from the Sims atlas, transparent pixels are filled, and the Sims normal map (X in alpha, Y in green) is rebuilt into a regular RGB normal map. All textures are converted to DXT DDS with mipmaps.
7. **Export.** Sollumz exports CodeWalker XML for gen8 and gen9, and texture metadata (usage, mip count, format) is corrected.
8. **Verification.** Before you get anything, Claude renders the garment on the full body from every side, under harsh light with backfaces highlighted, and in a pose (arm raised, elbow bent, torso bent).

## Requirements

**From you**
- The Sims 4 garment: FBX or .blend exported with Sims 4 Studio, plus its textures (diffuse swatches, `normal.png`, `specular.png`, `specular.mask.png`).
- The GTA body in XML: the skeleton `mp_f_freemode_01.yft.xml` (or `mp_m_…`) and the body parts for the slots (`uppr_*`, `lowr_*`, `feet_*`, `head_*` `.ydd.xml`). Export them from CodeWalker.
- [CodeWalker](https://github.com/dexyfex/CodeWalker) on Windows to turn the XML into binary `.ydd` / `.ytd`.

**For Claude's workspace**
Network access to these domains (cloud environment → Network access → Custom):

```
download.blender.org
github.com
codeload.github.com
objects.githubusercontent.com
api.github.com
raw.githubusercontent.com
pypi.org
files.pythonhosted.org
```

Note: browser "Site permissions" do not control this, and new network settings usually apply only to a new chat.

## Installation

**Claude (claude.ai / desktop / mobile)**
1. Download this repository (Code → Download ZIP).
2. Zip each skill folder separately so that `SKILL.md` sits inside it (for example `sims4-to-gta5-clothing.zip`).
3. Upload the zip in Claude's settings, in the skills section.

**Claude Code**
```bash
git clone https://github.com/w0rldgeek/claude-skill-sims4-to-gta5.git
cp -r claude-skill-sims4-to-gta5/sims4-to-gta5-clothing ~/.claude/skills/
cp -r claude-skill-sims4-to-gta5/gta5-clothing-texture-design ~/.claude/skills/
```
You can also put the folders into `.claude/skills/` of a single project.

## Usage

Attach the archives to a chat and ask in plain words. Examples:

> Convert this hoodie from Sims 4 to GTA 5 for mp_f_freemode_01. The body is in the second archive. Keep the loose fit.

> Convert the jeans from this archive, lower body slot, 3 colours.

> Make a design for this GTA hoodie for my brand CULTURE. Show me a few concepts first.

For design work Claude always shows several concepts and waits for your choice before changing the game textures.

## Getting the files into the game

1. Open **CodeWalker → Tools → Import XML** (or the RPF Explorer import) and import the `.ydd.xml` and every `.ytd.xml`. Each `.dds` folder must sit next to its XML and have the same name.
2. You now have `<item>.ydd` and `<item>_diff_000_<letter>_uni.ytd`.
3. **Replace:** rename `000` to the number of the slot you replace (in the file names and in the texture names inside), then put the files into your mod or stream folder.
4. **Add-on (FiveM):** add the item with Durty Cloth Tool or grzyClothTool as the right component (for example *Tops* for `jbib`, *Legs* for `lowr`) and point it at the texture variants.

You can also open the `.blend` in Blender with Sollumz on Windows, enable PyMateria and export straight to binary.

## Troubleshooting

| Symptom | Usual cause | What the skill does |
|---|---|---|
| The garment hugs the body | The Sims body mesh was used instead of the garment | Always takes `s4studio_mesh_*` |
| Bulges on the sides or waist | The fabric offset was recomputed along the GTA body normal | Uses the body delta, keeps the garment shape |
| Jagged line or dark dots on a seam in OpenIV | One layer hidden 1–5 mm under another | Removes the hidden layer |
| Dark spots or ragged edges at pockets | Crumpled geometry plus harsh normal-map relief | Smooths locally and softens the normal map there |
| Fabric relief lit "inside out" | Wrong tangent sign | Checks the tangent convention against the vanilla body |
| The body pokes through when moving | Bad weights or not enough clearance | GTA weights near the skin, 8–12 mm clearance, pose test |

## Limitations

- Only the high LOD is produced; medium and low LODs are not generated.
- Binary `.ydd` / `.ytd` cannot be built in Claude's Linux workspace (PyMateria is Windows-only), so the output is CodeWalker XML.
- Claude checks the result in Blender renders, not in the game. Check in OpenIV or in game before you publish.
- At 2048 px a hoodie gets about 1.5 mm per texel, so very thin lines in prints turn into noise; 4096 textures fix this at four times the size.

## Credits

- [Blender](https://www.blender.org/)
- [Sollumz](https://github.com/Sollumz/Sollumz): GTA V asset import and export for Blender
- [CodeWalker](https://github.com/dexyfex/CodeWalker): XML ↔ binary conversion
- [Sims 4 Studio](https://sims4studio.com/): exporting Sims 4 meshes

## Disclaimer

This project is not affiliated with Electronic Arts, Maxis, Rockstar Games or Take-Two Interactive. The Sims 4 and Grand Theft Auto V are trademarks of their owners.

Converting someone else's custom content may be restricted by its creator's terms. Ask the original creator before you publish a conversion, and credit them.

## License

The skills in this repository are released under the [MIT License](LICENSE).
