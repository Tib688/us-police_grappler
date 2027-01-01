# Test results

2027-01-01, BeamNG.drive 0.41.0.0 (build 332972), Windows 11, level `smallgrid` (flat). The **built ZIP** was installed, not the loose
files, in a separate user folder. After the tests only the two preview pictures in the ZIP were replaced. Raw data: [test_results.json](test_results.json). How to repeat: [TEST_PLAN.md](TEST_PLAN.md).

**In the game: 40 of 40 cases pass**, without physics instability and without Lua errors of the mod.
**Static check: no problems**; all 26 engine calls used exist in the game's own source.

## In-game cases

| Case | What it does | Result | Measured |
|---|---|---|---|
| `arms_on_moving_bumper` | Arms lowered late, onto the bumper of a van being closed on: caught, net properly open, or the bent tip reported | PASS | ends in FAULT (left arm tip bent) |
| `capture_fast` | Capture at 36 m/s (80 mph) | PASS | 36.0 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 10.7 kN, 3.13 m out |
| `capture_left` | Left rear wheel | PASS | 13.2 m/s, still rolling when the run ended, ends in CAPTURED, wheel RL, peak 10.7 kN, 3.28 m out |
| `capture_rwd` | Rear wheel caught at 45 mph, target at full throttle | PASS | 20.4 m/s, stopped after 68 m, ends in CAPTURED, wheel RR, peak 13.8 kN, 4.55 m out |
| `deploy_raise` | Arms drop, tips open, net clears the road; unused net can be folded back | PASS | front edge 14 cm up, net 132 cm wide |
| `destroy_during_capture` | Car deleted in the instant of first contact | PASS | ends in NET_SPENT (other vehicle gone) |
| `destroy_police` | Police car deleted while holding a car: net stays in the wheel, no errors | PASS | net stays in the wheel, no error |
| `destroy_target` | Caught car deleted | PASS | ends in NET_SPENT (other vehicle gone) |
| `drop_on_bumper` | Arms dropped onto a bumper: either the net still opens, or the bent tip is reported and the unit refuses to work on | PASS | ends in DEPLOYED |
| `front_wheel_oncoming` | Car facing the other way: its front wheel reaches the net first and is refused | PASS | ends in DEPLOYED, wheels came within 0.00 m of the net line |
| `full_service` | Shipped configuration with its real times: 30 s removal, 300 s net change | PASS | ends in READY, removal 29.6 s, net change 299.7 s |
| `fuse_break` | Overload: the tether fuse opens, the unit reports it and nothing else tears | PASS | ends in TETHER_RELEASED (tether failed) |
| `heavy_load` | Medium truck pulling hard: tether holds or its fuse opens, without instability | PASS | 13.3 m/s, stopped after 13 m, ends in CAPTURED, wheel R1RR, peak 29.8 kN, 4.55 m out |
| `interlocks` | Commands in the wrong order are refused | PASS | as expected |
| `key_actions` | All seven actions are registered with their keys | PASS | 7 of 7 keys |
| `lateral_sweep` | How far off the target's line the police car may be: 8 approaches from 0 to 1.3 m. All within 1.1 m must catch | PASS | 0 m caught; 0.15 m caught; 0.3 m caught; 0.45 m caught; 0.6 m caught; 0.95 m caught; 1.1 m caught; 1.3 m left arm tip bent |
| `low_fps` | Frames held back 75 ms each. The game then simulates its maximum of 50 ms per frame, the coarsest step there is | PASS | ends in CAPTURED, wheel RR, peak 17.5 kN, 3.9 m out, 20.2 frames per simulated second |
| `miss_between_wheels` | Net passes between the rear wheels: nothing is caught | PASS | ends in DEPLOYED, wheels came within 0.33 m of the net line |
| `mission_end` | Level really left and loaded again while a car is caught | PASS | unit works again after the level loads |
| `pass_alongside` | Police car overtakes one lane over, past rear and front wheel | PASS | ends in DEPLOYED, wheels came within 0.02 m of the net line |
| `rear_wheel_list` | Only rear wheels are ever offered, on 14 different vehicles | PASS | 14 vehicles |
| `release_driving` | Tether let go under load while moving; net stays on the wheel | PASS | ends in TETHER_RELEASED |
| `reset_police` | Police car reset while holding a car | PASS | ends in STOWED |
| `reset_target` | Caught car reset | PASS | ends in NET_SPENT (net torn off) |
| `roamer_capture` | Second police vehicle: Roamer | PASS | 13.1 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 10.7 kN, 3.22 m out |
| `roamer_deploy` | Roamer: deploy and raise | PASS | front edge 14 cm up, net 131 cm wide |
| `service_cycle` | Release, refusals, recovery, no reuse of the spent net, timed refit, second deployment | PASS | 13 steps as expected, second net opens fully |
| `slow_motion` | Half simulation speed | PASS | ends in CAPTURED, wheel RR, peak 10.8 kN, 4.28 m out |
| `sounds_play` | Own sound files load and play | PASS | as expected |
| `spawn_stowed` | Spawns stowed, latched and quiet | PASS | ends in STOWED |
| `stowed_contact` | Arms up and bumper pushed into the car: no capture | PASS | ends in STOWED |
| `target_covet` | Small front-wheel-drive hatchback | PASS | 14.5 m/s, stopped after 29 m, ends in CAPTURED, wheel RR, peak 10.8 kN, 3.23 m out |
| `target_pickup` | Heavy body-on-frame pickup | PASS | 13.2 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 15.1 kN, 4.55 m out |
| `target_roamer` | SUV, high ride | PASS | 14.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 20.0 kN, 4.23 m out |
| `target_sbr` | Low sports car with wide rear tires | PASS | 14.5 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 26.9 kN, 4.55 m out |
| `target_van` | Van | PASS | 14.6 m/s, still rolling when the run ended, ends in CAPTURED, wheel RR, peak 16.3 kN, 4.55 m out |
| `target_vivace` | Modern compact | PASS | 14.5 m/s, stopped after 23 m, ends in CAPTURED, wheel RR, peak 0.3 kN, 0.0 m out |
| `trailer_books` | A capture is not booked as a towed trailer | PASS | as expected |
| `two_units` | Two police cars, each with its own target | PASS | both CAPTURED |
| `wheel_without_tread` | Vehicle data without tread nodes, without wheels, or not loaded yet | PASS | as expected |

"Still rolling" means the short run ended, some seconds after the catch, before both vehicles stood still. An earlier run of
`capture_fast` lasted long enough: 34 m/s, stopped after 147 m. Values are from one run each. They vary from run to run: four full-throttle captures at 20.4 m/s stopped after 61 to 68 m.
In three tries out of three, lowering the arms late onto the bumper of a van bent one tip. The unit reports that and stops working.

## Problems these tests found, now fixed

| Problem | Fix |
|---|---|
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
| Multiplayer (BeamMP) | Not installed |
| Other game versions, Linux | Only 0.41.0.0 on Windows was available |
| Vehicles from other mods | Only stock vehicles |
| The user's own BeamNG installation | Not touched. A separate user folder was used |
| Comparison with a real unit | No access. Compared with published photos and reported figures only |

## Version 1 and version 2

| | Version 1 | Version 2 |
|---|---|---|
| Look | ![v1](images/before_v1_pickup.jpg) | ![v2](images/after_v2_pickup.jpg) |
| Arms | Timer and easing curve | Gravity, gas struts, stops |
| What can be caught | Any wheel near the net, also front wheels | Rear wheels only, confirmed by the engine's couplers |
| Tether | 5 springs, force estimated, strap drawn separately | 14 segments that tear open, force measured |
| Used net | Reusable after seconds | Never reusable; 30 s removal, 300 s new net |
| Stop against full throttle | 66 m from 22.3 m/s | 61 to 68 m from 20.4 m/s |
| Nodes / beams / mass | 61 / 416 / 84.5 kg | 112 / 665 / 81.9 kg |
| Controls, panel, sounds | 4 actions, none, none | 7 actions, panel, 10 sounds |
| In-game test cases | a two-car rig, no pass or fail cases | 40 |
