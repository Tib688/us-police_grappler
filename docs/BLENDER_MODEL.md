# Blender model

Project: [`art/blender/usgrappler_tib688.blend`](../art/blender/usgrappler_tib688.blend), Blender 5.3. Version 1 is kept next to it as `v1_usgrappler_tib688.blend`.

![Render](../art/blender/renders/stowed_three_quarter.jpg)

## Contents

894 objects, about 157,000 triangles, 79 exported meshes, real metres, front of the truck towards -Y.

| Collection | Holds |
|---|---|
| FRAME, MOUNTING | Side plates, cross members, perforated screen, brackets to the chassis |
| ARMS, PIVOTS, ACTUATORS | Arms in a fixed and a sliding part with guide tubes, hydraulic cylinder with hoses, folding tips, link bars, pivot pins, gas struts, latch |
| NET_STORAGE | Tray, front plate, retainers |
| ARRESTING_NET | 6 rungs, side straps, rear loops, clips, stitching, short steel cables with hooks |
| TETHER | 26 strap segments and the folded pack |
| FASTENERS, DETAILS | Bolts, nuts, pins with flags, loom, generic warning label |
| COLLISION | The JBeam collision triangles as wire meshes, for checking |
| LOD | Reduced versions of the big steel meshes |

COLLISION and LOD stay in the Blender project. BeamNG takes collision from the JBeam, and LODs were **not** wired up in the game.

## Editing

The project is generated, so there are two ways to work:

- **Change the design**: edit `tools/grappler_spec.py` (dimensions), `tools/model_unit.py` (steel) or `tools/model_net.py` (net), then
  `blender -b --python tools/build_model.py -- --bake 4096 --render`. This overwrites the .blend, the .dae and the baked textures.
  Without `--bake` the textures stay, which is enough as long as no steel part changes.
- **Check it**: `blender -b art/blender/usgrappler_tib688.blend --python tools/check_model.py` lists parts that touch nothing.
- **Change it by hand**: edit the .blend, save, then `blender -b art/blender/usgrappler_tib688.blend --python tools/export_dae.py`.
  Do not run `build_model.py` afterwards, it would replace your work.

Each object carries a property `bng_mesh`: the name of the game mesh it is merged into. Keep those names, the JBeam refers to them.

## Materials

- **Steel**: baked in Blender from procedural materials (powder coat, zinc, bare steel, welds, rubber) with photographed surfaces over them ([TEXTURE_SOURCES](TEXTURE_SOURCES.md)). The unit has one set,
  colour and normals 4096 x 4096 (about 1 pixel per millimetre), what fixes it to the cars another of 2048 x 2048. Roughness, metal and shading are half as large. The game adds a fine grain on top.
- **Webbing, stitching, tether, label**: tiling textures from `tools/gen_textures.py`.
- Colours and wear were judged by eye against public photos. No maker's name, logo or serial plate is reproduced.

## What is estimated

Overall proportions come from scaling photos on the reported 52 in rung (about 10 % uncertainty). Plate thickness, bolt sizes,
bend radii, weld sizes, the inside of the net bay, the latch and the strut mounts are plausible guesses. The bars and supports that fix the unit to the two cars, the rods that hold the net, the guide tubes, the rams and the
hydraulic cylinder are not copied from anything: no real unit with them was found. See [REAL_WORLD_RESEARCH.md](REAL_WORLD_RESEARCH.md).
