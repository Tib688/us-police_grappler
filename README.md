# US police tire net for BeamNG.drive

A front bumper unit modelled on the real US police tire-net bumper. Two arms drop in front of the truck with a webbing net between
them. The net catches one rear tire of the car ahead, winds itself around the wheel and locks it, and a tear-open tether slows both
vehicles down. Everything is simulated: arms, net and tether are physical parts, not animations.

![Deployed](docs/images/deployed_tahoe.jpg)
![Arms up](docs/images/stowed_explorer.jpg)
![Caught wheel](docs/images/caught_wheel.jpg)

The last picture is from 2.2 and shows a D-Series, which 2.3 no longer supports.

Unofficial. No maker's name or logo is used, and no manufacturer is involved. Built and tested on BeamNG.drive 0.41.0.0.

## Install

1. Remove version 1 if you have it.
2. Install the two car mods it is made for: **2021-2023 Chevrolet Tahoe** and **2016-2019 Ford Explorer** (by other authors, not included).
3. Copy `us_police_tire_net_tib688.zip` into `%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\mods`. **Do not unpack it.**
4. Start the game and pick any Tahoe or Explorer. At the top of the screen the game asks **"Do you want to equip the police grappler?"** Click "Equip".
   The livery stays. The question goes away by itself after 20 seconds and comes back the next time you pick the car.

By hand: parts menu > "Additional Modification" > "Police Tire Net Bumper (US)", and take off the push bar.
For the panel: Escape menu > UI Apps > add "Police Tire Net".

## Use

| Key | Action |
|---|---|
| Shift+G | Arm / make safe (pulls or fits the safety pins) |
| G | Lower the arms |
| K | Raise the arms (standing still) |
| Alt+K | Push the lowered arms out by up to 40 cm, or pull them in. Press while moving to stop half way |
| Alt+G | Release the tether |
| Shift+H | Remove the used net from the wheel (standing still) |
| Alt+H | Fit a new net (standing still, arms up) |
| Shift+K | Show the state |

1. Arm, then lower the arms about 10 m behind the car. Dropped onto its bumper, they can bend.
2. Close in slowly with a rear tire between your headlights, up to 1.1 m off line.
3. Rear wheels far in front of the bumper (vans, long pickups)? Push the arms out with Alt+K.
4. Once it is caught, brake smoothly.
5. Release the tether. With both vehicles standing and less than 15 m apart, remove the net. Raise the arms, fit a new net.

Each net works once. A new one takes 5 minutes, as the maker states. To shorten it: tuning menu > "Net replacement time" and "Net removal time".

## Known limitations

- The webbing creases in straight facets around the wheel and does not collide with other webbing.
- A strap can still cut short across a body corner now and then. Much rarer than in 2.0, not gone.
- Straps go round the undamaged shape of the other car, even where its body is dented or missing.
- The hydraulic arm extension is a game feature. No real unit with one was found.
- Under full braking the arm tips of the Tahoe touch the road for a moment.
- On the Tahoe the cylinder can run out fully although a tire stands close ahead.
- No reduced-detail models at a distance.
- Strut force, tear force and cable strength are not published. Those values are tuned to match reported results.
- BeamMP: works in a simulation with BeamMP's own scripts, not yet tried by two people on a server. Setup: [MULTIPLAYER](docs/MULTIPLAYER.md).
- Not tested: several players on one PC, other game versions, curved or angled pursuits. Full list: [TEST_RESULTS](docs/TEST_RESULTS.md).

## Documentation

[Research and sources](docs/REAL_WORLD_RESEARCH.md) · [Audit of v1](docs/AUDIT_REPORT.md) · [Architecture](docs/TECHNICAL_ARCHITECTURE.md) ·
[Physics](docs/PHYSICS.md) · [Blender model](docs/BLENDER_MODEL.md) · [Compatibility](docs/COMPATIBILITY.md) · [Multiplayer](docs/MULTIPLAYER.md) ·
[Test plan](docs/TEST_PLAN.md) · [Test results](docs/TEST_RESULTS.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Changelog](docs/CHANGELOG.md)

## Rebuild

- `python tools/gen_configs.py <folder with the car mods>`: two configurations for the tests, made from those mods and not part of the download.
- `python tools/package.py`: JBeam, static check and ZIP (into `dist/`, not part of the repository).
- `blender -b --python tools/build_model.py`: Blender project, meshes and materials.
- `python tools/gen_textures.py`, `python tools/gen_sounds.py`: textures and sounds.
