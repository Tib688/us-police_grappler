# BeamNG implementation research

Read from the installed game, 0.41.0.0 build 332972 (B01). Nothing in the game folder is modified.

## Environment (verified 2027-01-01)

| Item | State |
|---|---|
| VS Code 1.151.1 | Running, with this project folder open. Work is done through file and terminal tools, not by driving the editor |
| Blender 5.3.1 | `C:\Program Files\Blender Foundation\Blender 5.3\` (not on PATH) |
| BeamNG | `C:\Program Files (x86)\Steam\steamapps\common\BeamNG.drive` |
| User folder | `%LOCALAPPDATA%\BeamNG\BeamNG.drive\current` |
| Git 2.56.1, `gh` | Installed; `gh` signed in |

## Host vehicles

Real units fit full-frame trucks and SUVs. The closest stock vehicles are the **Gavril D-Series** (F-150/Silverado role) and **Gavril Roamer** (Expedition/Tahoe role, has police and sheriff configs).

Both have identical front frame nodes: `f1r/l` (±0.44, −2.08, 0.48), `f11r/l` (±0.44, −2.08, 0.63), `f2r/l`, `f12r/l`. Both offer a `*_bumper_accessory_F` slot, which stock push bars use. So one design, two small parts, no overridden files.

## Engine features used

| Need | Feature | Where seen |
|---|---|---|
| Attach a net node to any node of another car | `obj:attachExternalCoupler(cid, objId, otherCid, strength, radius, lockRadius, latchSpeed, 0)` | `controller/couplings/fifthwheel.lua:159` |
| Know a coupler caught | controller hook `onCouplerAttached(nodeId, obj2id, obj2nodeId)` | `controllerTemplate.lua` |
| Release | `obj:detachCoupler(cid, 0)`, `obj:breakBeam(cid)` | `beamstate.lua` |
| Same-frame positions of both cars | GE Lua `veh:getNodeAbsPositionXYZ`, `veh:getWheelAxisNodes(i)` | `core/camera.lua`, `race.lua` |
| Tyre tread nodes | `wheels.wheels[i].treadNodes` in the target's Lua | `vehicle/wheels.lua` |
| Jam one wheel | `wd.frictionTorque`, added to brake torque every physics step, with no brake heat | `vehicle/wheels.lua`, `updateWheelTorques` |
| Move the arms | `obj:setBeamLengthRefRatio`, as hydros do | `vehicle/hydros.lua` |
| Lengthening strap | bounded beam plus `obj:setBoundedBeamLongBound` | `googlyEyes.lua`, `interactCargoContainers.lua` |

Why detection runs in GE Lua: messages between two vehicles arrive a frame late. At 30 m/s and 60 fps that is an error of about 0.5 m, far more than the net's tolerance.

## Proposed implementation

1. **JBeam**: fixed frame, moving U-frame on two pivot nodes, ladder net, tether.
2. **Arms**: a hinge driven by strut beams, released by a latch. Not teleported.
3. **Capture**: when a rear tyre meets the net, couple the nearest net nodes to that tyre's tread nodes. The wheel's own rotation then winds the net in.
4. **Jam**: after enough winding, ramp `frictionTorque` on that wheel only.
5. **Tether**: pays out at a limited force to 9.1 m, then holds. Calibrate to the 0.3 g Frisco figure.
6. **Controls**: arm, deploy, release, plus reload when stationary.

## What is physical and what is approximated

| Physical | Approximated |
|---|---|
| Hinged arms, net nodes, clip breakage, tyre coupling, tether force, axle damage, drivetrain response | Strap-on-tyre friction (coupler instead), strap self-wrapping, the exact jam torque |

## Main technical challenges

1. Light strap nodes with stiff beams become unstable at 2000 Hz.
2. Coupling to soft tyre nodes without blowing them out.
3. Coupler behaviour with two moving cars must be proven early; it decides the whole design.
4. Net mesh must look right both folded and 9 m away.
5. Arm tips must clear the road on different ride heights.

## Gate check

| Requirement | Status |
|---|---|
| Research documentation complete | Yes, with the forum gap stated |
| Reference equipment identified | Yes: current "OG" unit |
| Mechanical architecture confirmed | Yes, except tip-segment travel and mounting brackets |
| Unknowns listed | Yes: `MECHANICAL_DOCUMENTATION.md` §7 |
| Implementation defined | Yes |
| Challenges identified | Yes |

**Gate passed. Prototype work begins.**

## Prototype results (2027-01-01, BeamNG 0.41, flat test grid)

Measured on the packaged zip in a separate game profile. "Stop" is the police vehicle, from the catch to standstill.

| Test | Result |
|---|---|
| D-Series behind a coasting rear-drive sedan | Caught at 22.5 m/s, stopped in 75 m |
| Roamer behind a front-drive car at full throttle | Caught at 22.3 m/s, stopped in 66 m, front wheels still pulling |
| Roamer, high speed (one build earlier; later changes were the strap mesh and trailer handling) | Caught at 37.8 m/s, stopped in 180 m |
| Pass beside the car | No catch, net stays ready |
| Release, drive off, raise, fit new net | Works |
| Reset during a catch | Net back in place, suspect freed |
| Instability events, errors from the mod in the log | 0 |

Published reference: about 225 ft (69 m) from 45 mph (20.1 m/s), 0.30 g. The first row works out at 0.34 g, so the prototype stops slightly harder than that figure.

### Tuned, not published

Deploy 0.9 s, raise 3 s, payout force 10 kN, tether stiffness 30 kN/m per leg, tether break 60 kN, net clips 900 N per beam, wheel locked after 1.1 turns at up to 9 kNm, arm tips about 0.1 m above the road. Only the 9.1 m tether length and the stopping distance come from sources.

### Known differences from the real unit

- The net reaches about 1.25 m ahead of the bumper. The press figure is five feet (1.5 m).
- After release the strap disappears instead of trailing behind the car.
- The net is held to the tire by couplers; webbing friction is not simulated.
- Refitting a net takes seconds. The real job is about 5 minutes.

### Lessons

- `setNodePosition` lands a step late. Clips must be tightened gradually afterwards or the truck is torn apart.
- A mesh under `vehicles/` draws broken as a TSStatic, so the strap lives in `art/shapes/`.
- The game books every coupled vehicle as a trailer and re-hitches it on reset. The extension removes entries made by net nodes and keeps real trailers.

### Not tested

Keys pressed by hand (only the commands behind them were run), the radial menu, slopes, rough or wet roads, traffic AI, multiplayer.
