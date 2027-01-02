# Technical architecture

## Files

| Path | Role |
|---|---|
| `tools/grappler_spec.py` | One description of the unit: geometry, node positions, vehicle adapters. Everything below is generated from it or checked against it |
| `tools/gen_jbeam.py` | Writes `vehicles/<model>/usgrappler_tib688_<model>.jbeam` |
| `tools/build_model.py`, `export_dae.py` | Blender project, Collada file and BeamNG materials |
| `tools/model_lib.py`, `model_unit.py`, `model_net.py` | Shapes and materials; the steel parts; the net, straps and cables |
| `tools/atlas.py`, `check_model.py` | Bakes the one texture set of all steel parts; lists parts that float free |
| `tools/gen_textures.py`, `gen_sounds.py` | Textures (synthesised) and sounds (real CC0 recordings, `docs/SOUND_SOURCES.md`) |
| `lua/vehicle/controller/usGrappler_tib688.lua` | Runs in the police vehicle: state machine, latch, retainers, couplers, measurements, service |
| `lua/ge/extensions/usGrappler/tib688.lua` | Runs in the game engine: finds the rear wheel in front of the net, cleans up when vehicles go |
| `lua/vehicle/extensions/usGrapplerJam/tib688.lua` | Runs in the caught vehicle: marks the tread, brakes the wrapped wheel, takes the push of straps on the body |
| `lua/ge/extensions/usGrapplerHull/tib688.lua` | Runs in the game engine: outline of a vehicle's bodywork and its position, for the strap contact |
| `lua/vehicle/extensions/usGrapplerNet/tib688.lua` | Link to BeamMP: sends what the unit does to its copies on other PCs. Idle without BeamMP. See [MULTIPLAYER](MULTIPLAYER.md) |
| `lua/vehicle/extensions/usGrapplerFold/tib688.lua` | Runs in the police vehicle: folds the net into the tray and spreads it between the arms, through the lengths of guide beams |
| `lua/vehicle/extensions/usGrapplerContact/tib688.lua` | Runs in the police vehicle: keeps the straps out of bodywork |
| `lua/ge/extensions/usGrapplerEquip/tib688.lua` | Always loaded (by `scripts/usGrappler_tib688/modScript.lua`): asks at the top of the screen whether to fit the unit, and fits it. Asks for every vehicle that has a `vehicles/<model>/usgrappler_tib688.json` |
| `ui/modules/apps/UsGrapplerTib688` | Panel. Displays what the controller sends, no logic |
| `tools/static_check.py`, `tools/devtest/` | Checks without and with the game |

## Who decides what

1. The GE extension sees a rear wheel in front of the lowered net and **offers** it: vehicle, wheel name, private tag.
2. The jam script in that vehicle puts the tag on the tread nodes of that one wheel.
3. The controller asks the engine's couplers to latch net nodes to nodes with that tag within 15 cm.
4. Only couplers that the engine reports as attached count. From 4 contacts on at least 2 rungs the capture is confirmed.
5. Only then does the wheel get wrap friction, in proportion to the contacts and to how far it has turned.

Front wheels, bodywork and other cars never carry the tag, so the net cannot hold on to them.

## Strap contact

1. When a wheel is first offered, the GE extension builds the outline of the rear of that vehicle and sends it to the controller, once.
2. While the net is on a wheel it sends that vehicle's position, direction and speed in every frame, measured from a node of the unit.
3. The contact carries the position forward in every physics step, looks only at strap points near the body and pushes them out.
4. Once per frame the sum of those forces goes to the other vehicle, which applies it. So nothing is pulled out of thin air.

## States

```
STOWED <-> ARMED -> DEPLOYING -> DEPLOYED -> CAPTURE_PENDING -> CAPTURED -> TETHER_RELEASED -> RECOVERING -> NET_SPENT -> RELOADING -> READY -> STOWED
              ^________ RAISING ____|             |
                                     back to DEPLOYED, at most 3 tries, then NET_SPENT
```

`FAULT` is entered when the arms are blocked, a part breaks or an arm tip is bent back. A bent tip is found by measuring
pivot to tip once the arms are down (below 88 % of the designed distance, tuned). Every legal change is listed in the table `NEXT`;
anything else is refused and written to the log. A used net has no way back to a usable state except `RELOADING`
or a full vehicle reset.

## Engine interfaces used

All calls were looked up in the game's own Lua source (`static_check.py <game folder>` repeats that), and each was seen working in 0.41.

| Need | Interface |
|---|---|
| Force in a strap | `obj:getBeamStress`. A hanging 500 kg mass read 4905 N, so the value is in newtons |
| Contact force on a strap or on the body | `obj:applyForceVector`, `obj:applyForceVectorTime` |
| Cylinder | `obj:setBeamLength` on the beams between fixed and sliding part |
| Strap that tears open at constant force | JBeam `beamDeform` with `deformLimitStress` and `deformLimitExpansion` |
| Paid-out length | `obj:getBeamRestLength` |
| Latching to one wheel | `obj:setNodeTag`, `obj:attachCoupler`, hooks `onCouplerAttached` / `onCouplerDetached` |
| Retainers letting go | `obj:setBeamSpringDamp` |
| Wheel friction | `friction` of the shaft device; `frictionTorque` if a wheel has none |
| Not being booked as a trailer | hook `onTrailerAttached`, `core_trailerRespawn.getTrailerData` |
| Panel | `guihooks.trigger("UsGrapplerStatus", ...)` |
| Sounds | `obj:createSFXSource` with own files |

A note on the game's own code: if a vehicle is deleted in the very frame in which a coupler latches to it, the stock file
`core/vehicles.lua` (line 2833) logs a Lua error. It happened in 2 of 8 tries of the test written to provoke it. The mod itself
handles the case, and cannot prevent the message.

## Add another vehicle

1. Add an entry to `HOSTS` in `grappler_spec.py`: slot name, shift forward, tip clearance.
2. Check that the truck has chassis nodes called like those in `RAIL`, or give it its own map.
3. Copy the `input_actions` and `inputmaps` files, add a configuration with info file and picture.
4. Run `tools/package.py`, then the cases `spawn_stowed`, `deploy_raise` and `capture_rwd` on it.
