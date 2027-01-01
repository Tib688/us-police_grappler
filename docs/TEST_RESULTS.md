# Test results

2027-01-01, BeamNG.drive 0.41.0.0 (build 332972), Windows 11, level `smallgrid` (flat). The **built ZIP** was installed, not the loose
files, in a separate user folder. Raw data: [test_results.json](test_results.json). How to repeat: [TEST_PLAN.md](TEST_PLAN.md).

**In the game: 50 of 50 cases pass**, without physics instability and without Lua errors of the mod.
Two of them failed in the full run and passed on the same ZIP after the **test** was corrected:

- `full_service` asked for the removal once, while the truck still rolled at up to 2 m/s as the tether went slack. The unit refuses that on purpose.
  It was accepted after about one second in 4 of 4 tries. The test now asks until both vehicles stand.
- `strap_contact` missed its limit (0.82 with the contact, 1.48 without; less than half is required). Same limit, now twice as many catches, because single ones scatter.

**Static check: no problems**; all 30 engine calls used exist in the game's own source.

## In-game cases

| Case | What it does | Result | Measured |
|---|---|---|---|
| `arms_on_moving_bumper` | Arms lowered late, onto the bumper of a van being closed on: caught, net properly open, or the fault reported (bent tip, arms blocked) | PASS | ends in FAULT (arms blocked) |
| `arms_rigid` | Lowered arms stay put: 2 s swerving at 16 m/s, then full braking. Under braking the nose dives until the tips scrape the road | PASS | swerving: tips move 10 mm at most; full braking: 60 mm |
| `arms_rigid_extended` | The same with the cylinder fully out | PASS | swerving: tips move 16 mm at most; full braking: 58 mm |
| `arms_rigid_roamer` | The same on the Roamer | PASS | swerving: tips move 16 mm at most; full braking: 67 mm |
| `capture_fast` | Capture at 36 m/s (80 mph) | PASS | 34.8 m/s, stopped after 134 m, ends in CAPTURED, wheel RR, peak 10.4 kN, 2.54 m out |
| `capture_left` | Left rear wheel | PASS | 12.6 m/s, still rolling when the run ended, ends in CAPTURED, wheel RL, peak 0.1 kN, 0.16 m out |
| `capture_rwd` | Rear wheel caught at 45 mph, target at full throttle | PASS | 20.3 m/s, stopped after 69 m, ends in CAPTURED, wheel RR, peak 19.3 kN, 4.55 m out |
| `deploy_raise` | Arms drop, tips open, net clears the road; unused net can be folded back | PASS | front edge 13 cm up, net 131 cm wide |
| `destroy_during_capture` | Car deleted in the instant of first contact | PASS | ends in NET_SPENT (net pulled off without holding) |
| `destroy_police` | Police car deleted while holding a car: net stays in the wheel, no errors | PASS | net stays in the wheel, no error |
| `destroy_target` | Caught car deleted | PASS | ends in NET_SPENT (other vehicle gone) |
| `drop_on_bumper` | Arms dropped onto a bumper: either the net still opens, or the bent tip is reported and the unit refuses to work on | PASS | ends in DEPLOYED |
| `extend_blocked` | Cylinder driven against the tires of a parked car: it stops, nothing bends, and it pulls in again | PASS | stopped 0.37 m out, pulled in again |
| `extend_capture` | Van and long-bed pickup caught with the arms out: the police truck stays further back than with the arms in | PASS | van: 5.77 m between the vehicles, 6.20 m with the arms out; pickup: 5.24 m between the vehicles, 5.66 m with the arms out |
| `extend_capture_roamer` | Roamer, arms out | PASS | ends in CAPTURED, wheel RR, peak 0.1 kN, 0.0 m out |
| `extend_cycle` | Cylinder: refused with the arms up, 0.40 m out, stops half way on a second press, pulls in by itself before the arms are raised | PASS | net edge 0.92 m, then 1.33 m ahead of the pivots |
| `extend_cycle_roamer` | The same on the Roamer | PASS | net edge 0.90 m, then 1.32 m ahead of the pivots |
| `fold_cycles` | Unused net folded back and dropped again 7 times: it opens every time, and no strap is left outside the tray | PASS | no strap more than 2.6 cm from its place |
| `front_wheel_oncoming` | Car facing the other way: its front wheel reaches the net first and is refused | PASS | ends in DEPLOYED, wheels came within 0.00 m of the net line |
| `full_service` | Shipped configuration with its real times: 30 s removal, 300 s net change | PASS | ends in READY, removal 29.6 s, net change 299.7 s |
| `fuse_break` | Overload: the tether fuse opens, the unit reports it and nothing else tears | PASS | ends in TETHER_RELEASED (tether failed) |
| `heavy_load` | Medium truck pulling hard: tether holds or its fuse opens, without instability | PASS | 9.1 m/s, still rolling when the run ended, ends in CAPTURED, wheel R1RR, peak 29.3 kN, 4.55 m out |
| `interlocks` | Commands in the wrong order are refused | PASS | as expected |
| `key_actions` | All eight actions are registered with their keys | PASS | 8 of 8 keys |
| `lateral_sweep` | How far off the target's line the police car may be: 8 approaches from 0 to 1.3 m. All within 1.1 m must catch | PASS | 0 m caught; 0.15 m caught; 0.3 m caught; 0.45 m caught; 0.6 m caught; 0.95 m caught; 1.1 m caught; 1.3 m DEPLOYED |
| `low_fps` | Frames held back 90 ms each. The game then simulates its maximum of 50 ms per frame, the coarsest step there is | PASS | ends in CAPTURED, wheel RR, peak 17.4 kN, 4.55 m out, 20.8 frames per simulated second |
| `miss_between_wheels` | Net passes between the rear wheels: nothing is caught | PASS | ends in DEPLOYED, wheels came within 0.32 m of the net line |
| `mission_end` | Level really left and loaded again while a car is caught | PASS | unit works again after the level loads |
| `pass_alongside` | Police car overtakes one lane over, past rear and front wheel | PASS | ends in DEPLOYED, wheels came within 0.02 m of the net line |
| `rear_wheel_list` | Only rear wheels are ever offered, on 14 different vehicles | PASS | 14 vehicles |
| `release_driving` | Tether let go under load while moving; net stays on the wheel | PASS | ends in TETHER_RELEASED |
| `reset_police` | Police car reset while holding a car | PASS | ends in STOWED |
| `reset_target` | Caught car reset | PASS | ends in NET_SPENT (net torn off) |
| `roamer_capture` | Second police vehicle: Roamer | PASS | 12.9 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 10.4 kN, 3.03 m out |
| `roamer_deploy` | Roamer: deploy and raise | PASS | front edge 16 cm up, net 132 cm wide |
| `service_cycle` | Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment | PASS | 13 steps as expected, second net opens fully |
| `slow_motion` | Half simulation speed | PASS | ends in CAPTURED, wheel RR, peak 11.7 kN, 4.0 m out |
| `sounds_play` | Own sound files load and play | PASS | as expected |
| `spawn_stowed` | Spawns stowed, latched and quiet | PASS | ends in STOWED |
| `stowed_contact` | Arms up and bumper pushed into the car: no capture | PASS | ends in STOWED |
| `strap_contact` | Strap pieces that cut through the caught car's bodywork while it pulls straight and aside, with the contact and without it | PASS | strap pieces through the bodywork at any moment: 0.36 with the contact, 1.94 without |
| `target_covet` | Small front-wheel-drive hatchback | PASS | 14.5 m/s, stopped after 30 m, ends in CAPTURED, wheel RR, peak 10.6 kN, 3.65 m out |
| `target_pickup` | Heavy body-on-frame pickup | PASS | 14.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 19.1 kN, 4.55 m out |
| `target_roamer` | SUV, high ride | PASS | 14.4 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 17.8 kN, 4.55 m out |
| `target_sbr` | Low sports car with wide rear tires | PASS | 14.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 26.4 kN, 4.55 m out |
| `target_van` | Van | PASS | 12.6 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 11.4 kN, 4.55 m out |
| `target_vivace` | Modern compact | PASS | 14.5 m/s, stopped after 23 m, ends in CAPTURED, wheel RR, peak 6.0 kN, 0.0 m out |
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
| Multiplayer | No second player. Study from source code: [MULTIPLAYER.md](MULTIPLAYER.md) |
| Other game versions, Linux | Only 0.41.0.0 on Windows was available |
| Vehicles from other mods | Only stock vehicles |
| The user's own BeamNG installation | Not changed. A separate user folder was used |
| Comparison with a real unit | No access. Compared with published photos and reported figures only |

## Versions compared

| | Version 1 | Version 2.0 | Version 2.1 |
|---|---|---|---|
| Look | ![v1](images/before_v1_pickup.jpg) | ![v2.0](images/after_v2_pickup.jpg) | ![v2.1](images/after_v21_pickup.jpg) |
| Arms | Timer and easing curve | Gravity, gas struts, stops | The same, braced and held down; extend by 40 cm |
| What can be caught | Any wheel near the net, also front wheels | Rear wheels only, confirmed by the engine's couplers | as 2.0 |
| Tether | 5 springs, force estimated, strap drawn separately | 14 segments that tear open, force measured | 26 segments, goes round bodywork |
| Used net | Reusable after seconds | Never reusable; 30 s removal, 300 s new net | as 2.0 |
| Nodes / beams / mass | 61 / 416 / 84.5 kg | 112 / 665 / 81.9 kg | 180 / 1106 / 90.7 kg |
| Controls, panel, sounds | 4 actions, none, none | 7 actions, panel, 10 sounds | 8 actions, panel, 11 sounds |
| In-game test cases | none | 40 | 50 |
