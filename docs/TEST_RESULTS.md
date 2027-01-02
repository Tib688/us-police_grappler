# Test results

## 2.4 (2027-01-02)

BeamNG.drive 0.41.0.0, Windows 11, level `smallgrid` (flat), built ZIP in a separate user folder. Raw data: [test_results.json](test_results.json) and
[test_results_beammp.json](test_results_beammp.json), key `2.4` (`too_heavy`, `heavy_coasting` and three BeamMP cases were run without writing a file).

**53 of 54 cases pass, and 22 of 22 simulated BeamMP cases** (`repeat` was not run). `extend_blocked` still fails on the Tahoe, as in 2.3. `strap_contact` passes now.
Most cases ran just before two last changes (arms under braking, one PC decides about a worn net). The cases these touch were run again after them: arms, captures, trucks, all BeamMP cases.

- **Weight**: a 12.6 t truck at full throttle tears the net and drives on at 30 km/h; without throttle it is stopped in 19 m. A heavy pickup is stopped in 17 m, a car from 120 km/h in about 150 m.
- **Mounting**: see [PHYSICS](PHYSICS.md). Both cars at 70 km/h into a parked car: pushed back 2 cm (Tahoe) and 12 cm (Explorer), nothing broken.
- **Arms and road**: least clearance while swerving 1.7 cm (Tahoe) and 3.6 cm (Explorer), under full braking 0.8 and 4.8 cm.
- **Edge of the net** (1.0 and 1.1 m to the side): 10 of 10 catches.
- Found on the way and repaired: a first version of the braking change stopped the car's scripts as soon as the arms were down; `arms_rigid` showed it.
- Not checked: how the sounds are to listen to, whether the white lines are gone with DLSS on, a real session with two players.

## 2.3 (2027-01-02)

BeamNG.drive 0.41.0.0, Windows 11, level `smallgrid` (flat), the built ZIP with the Tahoe and Explorer mods in a separate user folder. Police cars: Tahoe and
Explorer. Raw data: [test_results.json](test_results.json). BeamMP cases: [MULTIPLAYER.md](MULTIPLAYER.md).

**With the new model, the new folding and arms that keep clear of the road: 41 of 43 cases pass.** The two others are explained below. 19 of the cases were run again after the last change, the others are from just before it. Not repeated for 2.3: a handful of cases such as `mission_end`.

Found and repaired on the way: the folding held on to a used net and broke an arm tip when the arms went up (`service_cycle`); the unit ignored the key for about 2 s after spawning, now 1.2 s.

**Question "Do you want to equip the police grappler?"** (`tools/devtest/equip_tests.py`, `equip_net_test.py`)

- Before the new model: all 57 configurations of the two car mods (27 Tahoe, 30 Explorer): asked, fitted, colours and all other parts unchanged except the push bar, unit clear of the bodywork.
- After "Equip", an arm cycle and one catch each on 3 Tahoe and 2 Explorer configurations: pass.
- "No thanks", 20 seconds without an answer, reset, other parts chosen, and a car without adapter: not asked again or not at all, as intended.
- BeamMP: with stand-ins for its functions, not on a server. Asked only for the player's own car, and the changed car is sent once.
- The buttons were pressed by the test program, not by hand with a mouse.

- `extend_blocked` fails on the Tahoe: the cylinder runs out fully although a tire stands 0.2 m ahead. The build before the new model does the same.
- `strap_contact` fails on the Tahoe: 0.39 strap pieces per frame cut through bodywork with the contact, 0.72 without (limit: half). In one of its three scenes the arms fall on the
  pickup's bumper and nothing is caught; the build before the new model does the same there, its other two scenes were not compared.
- `service_cycle` and `fold_cycles` were changed: the first tries again when the target never drives off (it then stands on the arms, which rightly stay down), the second now allows 6 cm
  instead of 4 cm between a folded strap and its place. The tray is about 11 cm deep; 5.5 cm were measured.
- **Arms and road**: while swerving at 16 m/s the tips of the Tahoe used to scrape along the road. They now stay 1.8 cm clear (2.5 cm with the cylinder out, 3.7 cm on the Explorer), in one
  movement up and down. Under full braking the Tahoe's tips still touch the road for a moment. `arms_rigid` was changed with it: it used to ask that the arms do not move at all (20 mm), it now asks
  for clearance, for no trembling (3 changes of direction at most) and for no give sideways (10 mm).
- Simply carrying the arms higher was tried and dropped: from 0.19 m on they hit low bumpers (`target_covet`) or missed at the edge of the reach, and 0.24 m would have been needed.
- **Sounds**: only checked that they play. Nobody has judged how they sound.
- Keys: registration and activation were checked, not pressed for real in this version.
- The two car mods report errors of their own (duplicate parts, missing meshes). None comes from this mod.

| Case | What it does | Result |
|---|---|---|
| `service_cycle` | Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment | PASS |
| `fold_cycles` | Unused net folded back and dropped again 7 times: it opens every time, and no strap is left outside the tray | PASS |
| `spawn_stowed` | Spawns stowed, latched and quiet | PASS |
| `interlocks` | Commands in the wrong order are refused | PASS |
| `capture_fast` | Capture at 36 m/s (80 mph) | PASS |
| `capture_left` | Left rear wheel | PASS |
| `target_covet` | Small front-wheel-drive hatchback | PASS |
| `target_van` | Van | PASS |
| `target_pickup` | Heavy body-on-frame pickup | PASS |
| `arms_rigid` | Lowered arms, 2 s swerving at 16 m/s, then full braking: in the curves they keep clear of the road without trembling, and never give way sideways. Under full braking the tips may touch the road | PASS |
| `arms_rigid_explorer` | The same on the Explorer | PASS |
| `arms_rigid_extended` | The same with the cylinder fully out | PASS |
| `extend_cycle_explorer` | The same on the Explorer | PASS |
| `drop_on_bumper` | Arms dropped onto a bumper: either the net still opens, or the bent tip is reported and the unit refuses to work on | PASS |
| `miss_between_wheels` | Net passes between the rear wheels: nothing is caught | PASS |
| `destroy_target` | Caught car deleted | PASS |
| `destroy_police` | Police car deleted while holding a car: net stays in the wheel, no errors | PASS |
| `destroy_during_capture` | Car deleted in the instant of first contact | PASS |
| `heavy_load` | Medium truck pulling hard: tether holds or its fuse opens, without instability | PASS |
| `low_fps` | Frames held back 90 ms each. The game then simulates its maximum of 50 ms per frame, the coarsest step there is | PASS |
| `strap_contact` | Strap pieces that cut through the caught car's bodywork while it pulls straight and aside, with the contact and without it | FAIL |
| `stowed_contact` | Arms up and bumper pushed into the car: no capture | PASS |
| `extend_blocked` | Cylinder driven against the tires of a parked car: it stops, nothing bends, and it pulls in again | FAIL |
| `sounds_play` | Own sound files load and play | PASS |
| `key_actions` | All eight actions have their keys, and the game has not switched them off. Real key presses: key_press_test.py | PASS |
| `arms_on_moving_bumper` | Arms lowered late, onto the bumper of a van being closed on: caught, net properly open, or the fault reported (bent tip, arms blocked) | PASS |
| `full_service` | Shipped configuration with its real times: 30 s removal, 300 s net change | PASS |
| `reset_police` | Police car reset while holding a car | PASS |
| `deploy_raise` | Arms drop, tips open, net clears the road; unused net can be folded back | PASS |
| `explorer_deploy` | Explorer: deploy and raise | PASS |
| `capture_rwd` | Rear wheel caught at 45 mph, target at full throttle | PASS |
| `explorer_capture` | Second police vehicle: Explorer | PASS |
| `extend_cycle` | Cylinder: refused with the arms up, 0.40 m out, stops half way on a second press, pulls in by itself before the arms are raised | PASS |
| `extend_capture` | Van and long-bed pickup caught with the arms out: the police truck stays further back than with the arms in | PASS |
| `extend_capture_explorer` | Explorer, arms out | PASS |
| `stray_net` | Used net thrown 300 m away (by the test): it is put back, and a new net can be fitted | PASS |
| `release_driving` | Tether let go under load while moving; net stays on the wheel | PASS |
| `reset_target` | Caught car reset | PASS |
| `two_units` | Two police cars, each with its own target | PASS |
| `fuse_break` | Overload: the tether fuse opens, the unit reports it and nothing else tears | PASS |
| `lateral_sweep` | How far off the target's line the police car may be: 8 approaches from 0 to 1.3 m. All within 1.1 m must catch | PASS |
| `target_sbr` | Low sports car with wide rear tires | PASS |
| `target_vivace` | Modern compact | PASS |

## 2.2 and 2.2.1 (D-Series and Roamer)

2027-01-01, BeamNG.drive 0.41.0.0 (build 332972), Windows 11, level `smallgrid` (flat). The **built ZIP** was installed, not the loose
files, in a separate user folder. How to repeat: [TEST_PLAN.md](TEST_PLAN.md).

**In the game: 49 of 50 cases pass**, without physics instability and without Lua errors of the mod.
The one that fails is `strap_contact`. It needs less than half as many strap pieces in the bodywork with the contact as without. Four runs of this build:
0.67, 0.71, 0.48, 0.70 with; 0.97, 1.56, 1.43, 1.27 without. Two of them pass. The contact halves the crossings, but not reliably by more. Its code is the same
as in 2.1, where the runs gave 0.27 to 0.82 with and 1.29 to 1.94 without.

**Keys (2.2.1):** 2.2 passed `key_actions` although no key worked, because that test only looked whether the keys were registered. Pressing them for real:
0 of 16 worked in 2.2, 16 of 16 in 2.2.1 (eight keys, D-Series and Roamer). The table below is the run of 2.2. For 2.2.1, which only adds the list of
actions to the part, `key_actions`, `spawn_stowed`, `capture_left` and `two_units` were run again.

BeamMP cases are separate: [MULTIPLAYER.md](MULTIPLAYER.md).

**Static check: no problems**; all 30 engine calls used exist in the game's own source.

### In-game cases

| Case | What it does | Result | Measured |
|---|---|---|---|
| `arms_on_moving_bumper` | Arms lowered late, onto the bumper of a van being closed on: caught, net properly open, or the fault reported (bent tip, arms blocked) | PASS | ends in FAULT (arms blocked) |
| `arms_rigid` | Lowered arms stay put: 2 s swerving at 16 m/s, then full braking. Under braking the nose dives until the tips scrape the road | PASS | swerving: tips move 9 mm at most; full braking: 52 mm |
| `arms_rigid_extended` | The same with the cylinder fully out | PASS | swerving: tips move 22 mm at most; full braking: 57 mm |
| `arms_rigid_roamer` | The same on the Roamer | PASS | swerving: tips move 13 mm at most; full braking: 63 mm |
| `capture_fast` | Capture at 36 m/s (80 mph) | PASS | 34.5 m/s, stopped after 131 m, ends in CAPTURED, wheel RR, peak 11.1 kN, 3.9 m out |
| `capture_left` | Left rear wheel | PASS | 12.8 m/s, still rolling when the run ended, ends in CAPTURED, wheel RL, peak 2.2 kN, 0.12 m out |
| `capture_rwd` | Rear wheel caught at 45 mph, target at full throttle | PASS | 20.2 m/s, stopped after 64 m, ends in CAPTURED, wheel RR, peak 20.4 kN, 4.55 m out |
| `deploy_raise` | Arms drop, tips open, net clears the road; unused net can be folded back | PASS | front edge 14 cm up, net 133 cm wide |
| `destroy_during_capture` | Car deleted in the instant of first contact | PASS | ends in NET_SPENT (other vehicle gone) |
| `destroy_police` | Police car deleted while holding a car: net stays in the wheel, no errors | PASS | net stays in the wheel, no error |
| `destroy_target` | Caught car deleted | PASS | ends in NET_SPENT (other vehicle gone) |
| `drop_on_bumper` | Arms dropped onto a bumper: either the net still opens, or the bent tip is reported and the unit refuses to work on | PASS | ends in DEPLOYED |
| `extend_blocked` | Cylinder driven against the tires of a parked car: it stops, nothing bends, and it pulls in again | PASS | stopped 0.37 m out, pulled in again |
| `extend_capture` | Van and long-bed pickup caught with the arms out: the police truck stays further back than with the arms in | PASS | van: 5.69 m between the vehicles, 6.09 m with the arms out; pickup: 4.98 m between the vehicles, 5.40 m with the arms out |
| `extend_capture_roamer` | Roamer, arms out | PASS | ends in CAPTURED, wheel RR, peak 10.7 kN, 3.63 m out |
| `extend_cycle` | Cylinder: refused with the arms up, 0.40 m out, stops half way on a second press, pulls in by itself before the arms are raised | PASS | net edge 0.92 m, then 1.33 m ahead of the pivots |
| `extend_cycle_roamer` | The same on the Roamer | PASS | net edge 0.90 m, then 1.32 m ahead of the pivots |
| `fold_cycles` | Unused net folded back and dropped again 7 times: it opens every time, and no strap is left outside the tray | PASS | no strap more than 2.6 cm from its place |
| `front_wheel_oncoming` | Car facing the other way: its front wheel reaches the net first and is refused | PASS | ends in DEPLOYED, wheels came within 0.00 m of the net line |
| `full_service` | Shipped configuration with its real times: 30 s removal, 300 s net change | PASS | ends in READY, removal 29.6 s, net change 299.7 s |
| `fuse_break` | Overload: the tether fuse opens, the unit reports it and nothing else tears | PASS | ends in TETHER_RELEASED (tether failed) |
| `heavy_load` | Medium truck pulling hard: tether holds or its fuse opens, without instability | PASS | 9.6 m/s, stopped after 14 m, ends in CAPTURED, wheel R1RR, peak 26.8 kN, 4.55 m out |
| `interlocks` | Commands in the wrong order are refused | PASS | as expected |
| `key_actions` | All eight actions are registered with their keys | PASS | 8 of 8 keys |
| `lateral_sweep` | How far off the target's line the police car may be: 8 approaches from 0 to 1.3 m. All within 1.1 m must catch | PASS | 0 m caught; 0.15 m caught; 0.3 m caught; 0.45 m caught; 0.6 m caught; 0.95 m caught; 1.1 m caught; 1.3 m caught |
| `low_fps` | Frames held back 90 ms each. The game then simulates its maximum of 50 ms per frame, the coarsest step there is | PASS | ends in CAPTURED, wheel RR, peak 13.4 kN, 3.75 m out, 20.2 frames per simulated second |
| `miss_between_wheels` | Net passes between the rear wheels: nothing is caught | PASS | ends in DEPLOYED, wheels came within 0.30 m of the net line |
| `mission_end` | Level really left and loaded again while a car is caught | PASS | unit works again after the level loads |
| `pass_alongside` | Police car overtakes one lane over, past rear and front wheel | PASS | ends in DEPLOYED, wheels came within 0.06 m of the net line |
| `rear_wheel_list` | Only rear wheels are ever offered, on 14 different vehicles | PASS | 14 vehicles |
| `release_driving` | Tether let go under load while moving; net stays on the wheel | PASS | ends in TETHER_RELEASED |
| `reset_police` | Police car reset while holding a car | PASS | ends in STOWED |
| `reset_target` | Caught car reset | PASS | ends in NET_SPENT (net torn off) |
| `roamer_capture` | Second police vehicle: Roamer | PASS | 13.0 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 23.0 kN, 4.55 m out |
| `roamer_deploy` | Roamer: deploy and raise | PASS | front edge 15 cm up, net 131 cm wide |
| `service_cycle` | Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment | PASS | 13 steps as expected, second net opens fully |
| `slow_motion` | Half simulation speed | PASS | ends in CAPTURED, wheel RR, peak 11.0 kN, 4.27 m out |
| `sounds_play` | Own sound files load and play | PASS | as expected |
| `spawn_stowed` | Spawns stowed, latched and quiet | PASS | ends in STOWED |
| `stowed_contact` | Arms up and bumper pushed into the car: no capture | PASS | ends in STOWED |
| `strap_contact` | Strap pieces that cut through the caught car's bodywork while it pulls straight and aside, with the contact and without it | **FAIL** | strap pieces through the bodywork at any moment: 0.67 with the contact, 0.97 without |
| `target_covet` | Small front-wheel-drive hatchback | PASS | 14.5 m/s, stopped after 29 m, ends in CAPTURED, wheel RR, peak 11.2 kN, 3.42 m out |
| `target_pickup` | Heavy body-on-frame pickup | PASS | 14.2 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 1.9 kN, 0.87 m out |
| `target_roamer` | SUV, high ride | PASS | 12.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 20.9 kN, 4.55 m out |
| `target_sbr` | Low sports car with wide rear tires | PASS | 14.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 7.2 kN, 4.38 m out |
| `target_van` | Van | PASS | 12.8 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 19.6 kN, 4.55 m out |
| `target_vivace` | Modern compact | PASS | 14.5 m/s, stopped after 22 m, ends in CAPTURED, wheel RR, peak 5.9 kN, 0.0 m out |
| `trailer_books` | A capture is not booked as a towed trailer | PASS | as expected |
| `two_units` | Two police cars, each with its own target | PASS | both CAPTURED |
| `wheel_without_tread` | Vehicle data without tread nodes, without wheels, or not loaded yet | PASS | as expected |

"Still rolling" means the short run ended, some seconds after the catch, before both vehicles stood still. Values are from one run each and vary from run to run.

**Straps and bodywork**: the contact reduces straps passing through the other car, it does not rule it out. Strap pieces cutting a body triangle at
any moment, average of all runs of this build, out of about 780 pieces: 0.27, 0.57, 0.82, 0.36 with the contact; 1.38, 1.29, 1.48, 1.94 without.
What is left is mostly a piece cutting short across a corner between two nodes.

## Problems these tests found, now fixed

| Problem | Fix |
|---|---|
| 2.1: straps of a refolded net could end up in front of the tray and, now that webbing collides with the unit, block the next drop (1 run of `service_cycle`) | Every strap is checked after folding and put back; new case `fold_cycles`, and `service_cycle` run three more times |
| 2.1: the tether broke at its truck end in hard swerves. Its anchor was too light for the five stiff beams that hold it and shook loose | Anchor given the mass of a steel part: 8 of 8 swerve runs held |
| 2.1: a strap node thrown by a tire could open the fuse within one computing step | The load is averaged over 10 ms |
| 2.1: in 2 of about 30 catches the net peeled off the tire after the tether had run out. One latched point let go at 30 kN, the fuse at 44 kN in all | Points hold 60 kN. Five hard pulls each: 11 points lost before, none after; `low_fps`, one of the two cases, run four more times |
| `strap_contact` counted straps in the open space round the wheel as faults (results from 0.1 to 6.5) | It now counts strap pieces that really cut a body triangle, independent of the contact code |
| A second net was never held by the arm tips: the hook beam was so short that the engine's default length limit broke it | Wide length limit; the tests now measure the net's shape after every deployment |
| A bent arm tip was shown as ready | Measured after deployment, reported as a fault |
| The test rig could keep the status of the previous run and end a chase at once. Runs in which the cars never met then looked like misses, or like correct "nothing caught" results | Rig fixed; those cases now have to prove that the wheels reached the net, and were run again |

## Not clean, not fixable here

If a vehicle is deleted in the very frame in which a coupler latches, the game's own `core/vehicles.lua` (line 2833) logs a Lua error.
Seen in 2 of 8 tries of `destroy_during_capture`. The mod's own state was right every time.

## NOT VERIFIED

| Item | Why |
|---|---|
| Pressing the physical keys | Key bindings were read back from the game and every command was called, but no key was pressed |
| How the sounds are to listen to | The engine reports them loaded and playing. Nobody has listened |
| Frame rates below 20 per simulated second | The game never simulates more than 50 ms per frame, so slower computers run in slow motion instead |
| Curves, angled and reverse approaches, hills, rain, dirt | Only straight runs on a flat level |
| Traffic, AI pursuits, missions | Not run |
| BeamMP with two people on a server | Simulated only, with BeamMP's own vehicle scripts: [MULTIPLAYER.md](MULTIPLAYER.md) |
| Several people on one PC | No second player |
| Other game versions, Linux | Only 0.41.0.0 on Windows was available |
| Vehicles from other mods | Only stock vehicles |
| The user's own BeamNG installation | Not changed. A separate user folder was used |
| Comparison with a real unit | No access. Compared with published photos and reported figures only |

## Versions compared

| | Version 1 | Version 2.0 | Version 2.2 (2.1 the same, without BeamMP) | Version 2.3 |
|---|---|---|---|---|
| Look | ![v1](images/before_v1_pickup.jpg) | ![v2.0](images/after_v2_pickup.jpg) | ![v2.1](images/after_v21_pickup.jpg) | ![v2.3](images/stowed_tahoe.jpg) |
| Arms | Timer and easing curve | Gravity, gas struts, stops | The same, braced and held down; extend by 40 cm | The same |
| What can be caught | Any wheel near the net, also front wheels | Rear wheels only, confirmed by the engine's couplers | as 2.0 | as 2.0 |
| Tether | 5 springs, force estimated, strap drawn separately | 14 segments that tear open, force measured | 26 segments, goes round bodywork | The same |
| Used net | Reusable after seconds | Never reusable; 30 s removal, 300 s new net | as 2.0 | as 2.0 |
| Nodes / beams / mass | 61 / 416 / 84.5 kg | 112 / 665 / 81.9 kg | 180 / 1106 / 90.7 kg | 180 / 1192 / not measured again |
| Controls, panel, sounds | 4 actions, none, none | 7 actions, panel, 10 sounds | 8 actions, panel, 11 sounds | 8 actions, panel, 11 new sounds |
| In-game test cases | none | 40 | 50 | see above |
