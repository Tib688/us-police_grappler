# Multiplayer

State of 2027-01-02, version 2.3, BeamNG.drive 0.41.0.0, BeamMP 4.23.2.
**Simulated with BeamMP's own vehicle scripts in one game.** A first real session with 2.2 showed units torn off for one player only, nets lost after a catch and a
stuttering cylinder. 2.3 changes all three; it has only been simulated so far, not yet played by two people.

## BeamMP: how to use it

1. Server: put `us_police_tire_net_tib688.zip` in `Resources/Client` together with the Tahoe and Explorer mods. No server plugin is needed. Every player gets the same version from there.
2. Players: remove other copies of this mod from their own mods folder.
3. Every player: leave BeamMP's option that **simplifies other players' vehicles off**. It replaces police cars with models without the unit,
   so that player sees and feels nothing of a catch.
4. Drive as in single player.

### First test with two players

| Step | Police driver | Other driver should see |
|---|---|---|
| 1 | Shift+G, G | Arms drop on the police truck |
| 2 | Alt+K twice | Arms extend and stop at the same length |
| 3 | Catch at about 50 km/h, brake smoothly | Message "A police tire net caught your rear wheel", the wheel drags, the strap pulls their car back |
| 4 | Alt+G | Strap lets go, the net stays on the wheel |
| 5 | Both stand still: Shift+H | After 30 s the wheel turns freely |
| 6 | K, Alt+H | Arms up, later a new net |

If something differs, `beamng.log` of both PCs and both pings are what is needed.

## BeamMP: how it works

Every player's PC simulates its own copy of all cars. Without a link, the police driver's net would hold a copy, and the other driver would drive on.

- **One unit decides**: the one on the police driver's PC. Only it looks for wheels, decides about a catch, releases, tears and counts time.
- **It sends what it is doing**, not which key was pressed: state, arm movement, cylinder position, caught vehicle and wheel, number of latched points.
  A new message goes out on every change, and every second while the unit is in use (every 5 s while stowed), about 220 bytes each. That also covers lost
  messages, resets and players who join later.
- **The copies follow** with their own physics. Each latches its net to the same wheel. So the wheel drag and the pull are real on the caught driver's PC too.
  Their fuse is off: the real unit decides when the tether tears. Since 2.3 the unit of a copy cannot break by itself either, it follows the real cylinder and
  takes over the real strap length, and a latched net only counts as lost after 2.5 s without contact.
- **Wider latching between players**: 0.15 m plus the way driven in 0.06 s, 1 m at most, on both PCs. BeamMP predicts where a car should be by now, and that
  is off by a fixed time, so by more at speed. With 0.15 m alone the truck's copy bumped the other car away before the net reached it (6 of 6 tries at
  30 frames per second). At 50 km/h it is 1 m. A game value, not a real one. Single player keeps 0.15 m.
- **Transport**: BeamMP's interface for mod controllers (`onBeamMPLoadControllerSyncFunctions`, `controllerSyncVE.addControllerTypes`). Code:
  `lua/vehicle/extensions/usGrapplerNet/tib688.lua`, and `lead`, `follow`, `updateCopy` in the controller. Without BeamMP none of it runs.

## BeamMP: what was tested

`tools/devtest/beammp_tests.py` puts two "PCs" side by side in one game: the police car with a copy of the target, and 60 m away the target with a copy of the
police car. BeamMP 4.23.2's own vehicle scripts run in all four cars and move the copies. Only the network between them is replaced: 50 ms delay, 10 ms jitter,
2 % lost position packets. Frame rate 60 unless stated.

<!-- results -->
**Version 2.4**: 22 of 22 cases pass, among them the new `net_ground_up`; `repeat` was not run. The rest of this section is about 2.3.

**New model and folding**: 11 of 13 repeated cases passed in the first run. `police_reset` and `extend_while_moving` failed because of the test itself (measured before the net was folded; the police car ran into
the parked car just as the cylinder came in) and pass since that is put right. `full_service_on_arms` passes too. The other eight cases were not repeated. The table is from the build before it.

Version 2.3, Tahoe as the police car (Explorer in `capture_other_cars`). **20 of 22 cases passed in the first run.** The two others passed when they were
repeated twice: `jolts` (strap of the copy 0.5 m short at the first of three looks, then equal) and `copy_reset` (the caught car stood right against the unit,
so the arms of the copy that had been reset could not come down; the wheel stayed braked). Both can happen again. Raw data: [test_results_beammp.json](test_results_beammp.json).

| Case | What it does | First run |
|---|---|---|
| `jolts` | Position packets stop for 1.5 s three times after the catch, so BeamMP moves the copies with jolts: both keep the net on the wheel, the same strap length and a whole unit | FAIL, then PASS twice |
| `copy_rammed` | The copy of the police car is thrown against the other car and the copy of the unit stays whole, as the real one was not hit. Then its arms still go down and out | PASS |
| `extend_while_moving` | Cylinder in and out while the cars drive, with jitter and lost packets: the copy is never more than a few cm off and does not stutter | PASS |
| `arms_follow` | Arms down, cylinder out, stop half way, in, arms up, safe: the copy does the same | PASS |
| `copy_is_passive` | Keys used on another player's police car do nothing, and a copy never looks for a wheel by itself | PASS |
| `capture` | Catch over the network, 50 ms: the other driver's real wheel is braked and their car is stopped | PASS |
| `capture_30_fps` | The same catch with both PCs at 30 frames per second, where the copies run further ahead | PASS |
| `repeat` | Ten catches in a row at 25, 30, 45, 60 and 90 frames per second, with changing delay and side offset | PASS |
| `capture_no_link` | Control: the same chase with the messages of the unit blocked. The other driver feels nothing, so the case above measures the link | PASS |
| `capture_slow_net` | Catch with 150 ms delay, 40 ms jitter and 10 % lost position packets | PASS |
| `capture_other_cars` | Catch with another police car and a small car that keeps pulling: on the other driver's PC the two stay tied together | PASS |
| `hard_pull` | Police car brakes fully, the other driver keeps full throttle: both PCs agree on how it ends | PASS |
| `full_service` | Catch, release, remove the net, the other driver drives off, lift the arms, fit a new net: the copy and the other driver's wheel follow each step | PASS |
| `full_service_on_arms` | The same with the caught car standing over the lowered arms: the officer has to back out first | PASS |
| `second_catch` | After a net change the unit catches the same driver again | PASS |
| `tether_tears` | The fuse of the police driver's unit opens (opened by the test): the copy lets go as well, the net stays on the wheel | PASS |
| `copy_reset` | The copy of the police car is reset alone, as after a teleport: it takes up the running catch again | FAIL, then PASS twice |
| `copy_arms_blocked` | On the other PC a car stands in the way of the falling arms, on the police driver's PC it does not: the arms still come up again together | PASS |
| `police_reset` | The police driver resets their car during a catch: the other driver's wheel is free again, the copy is ready for use | PASS |
| `police_reset_missed` | The same, but the other PC never hears of the reset: its copy puts everything back by itself | PASS |
| `target_reset` | The caught driver resets their car: both units see that the net is lost, nothing stays on the wheel | PASS |
| `target_leaves` | The caught driver leaves the session: their cars disappear | PASS |
<!-- end -->

What this cannot show: a real server and launcher, real internet, two different frame rates, and how it feels to the caught driver.

## BeamMP: known limits

- At 150 ms the two PCs differed by up to about 2 m for moments at 50 km/h. The catch still held. Not tested beyond that.
- In 3 of 25 simulated catches the caught car stopped right against the truck, on its lowered arms, with the strap hardly pulled out (0 of 10 in single player).
  The car is stopped, but the arms cannot come up. Back the truck out first. That worked in 1 of 2 tests where it was needed (D-Series); otherwise reset the police car.
- At 25 frames per second the margin is small. With a reach of 0.7 m instead of 1 m at 50 km/h, 5 of 5 catches missed. Higher speeds were not tested.
- A player who joins during a catch, or whose copy of the police car is reset alone, sees the state and the braked wheel, but the straps are not on the wheel.
- The tear-open stitching gives way separately on each PC. Strap lengths differed by up to a few decimetres.
- BeamMP announces each latched strap point to the other players, who ignore it. That is some 50 to 100 small extra packets per catch.

## Several players on one PC (the game's own multiseat)

Should work as it is, not tested with two people: the game runs a key's command in the vehicle of the player whose device was used, and every unit keeps its own
state. Two units catching two cars at once is a test case (`two_units`). Gaps:

| Gap | Reason | Work |
|---|---|---|
| The panel shows player 1 only | The controller sends it only while `playerInfo.firstPlayerSeated` | Send for every seated player, one panel or block each |
| Messages do not say whose unit they mean | One shared message area | Put the player or vehicle name in front when several play |
| No keys on a gamepad | Only keyboard defaults are shipped | The second player binds them under Options > Controls, or ship gamepad defaults |
