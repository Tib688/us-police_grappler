# US police tire net for BeamNG.drive (prototype)

A front bumper unit modelled on the current Grappler Police Bumper. It lowers a V of two arms with a net between them, the net catches a rear tire, wraps and locks the wheel, and a tether slows both vehicles down. No maker's name or logo is used. Built and tested on BeamNG.drive 0.41.

## Install

Copy `dist/us_police_tire_net_tib688.zip` into `%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\mods`, without unpacking it.

Ready-made vehicles: **Roamer "Sheriff Tire Net"** and **D-Series "Ranger Tire Net"**. On other Roamers and D-Series, pick "Police Tire Net Bumper (US)" in the front bumper accessory slot. The Roamer sport and off-road bumpers do not have that slot.

## Use

| Key | Action |
|---|---|
| Shift+G | Arm / safe |
| G | Lower / raise the arms (only when armed) |
| Alt+G | Release the tether |
| Shift+H | Fit a new net (when stopped) |

1. Arm, then lower the arms while still about 10 m behind the car. Lowering them against its bumper blocks them.
2. Close in slowly and put the net against a rear tire.
3. Once it is caught, brake smoothly.
4. Release the tether, drive clear, stop, and fit a new net.

## Rebuild

- `python tools/package.py` rebuilds the JBeam and the zip.
- `tools/build_model.py` (run inside Blender) and `tools/gen_textures.py` rebuild the model and textures.
- `tools/devtest/` is the two-car test rig. It is not part of the zip.

Research, sources and known gaps: `docs/research/`. Test results: `docs/research/BEAMNG_IMPLEMENTATION_RESEARCH.md`.
