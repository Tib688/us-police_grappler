# Test plan

## 1. Without the game

```powershell
python tools/static_check.py "C:\Program Files (x86)\Steam\steamapps\common\BeamNG.drive"
```

Checks that every mesh, material, texture, sound, node group and action exists, that the JSON/JBeam files parse, and that every
engine call used is found in the game's own Lua source. The folder is optional; without it the last check is skipped.

## 2. In the game

1. Make a separate user folder so your own settings are untouched, and put the built ZIP in its `mods` folder.
2. Copy `tools/devtest/lua` and `tools/devtest/vehicles` into `mods/unpacked/usgrappler_devtest/` there.
3. Start `BeamNG.drive.x64.exe -userpath <folder> -enablemcp -level smallgrid/info.json`.
4. `cd tools/devtest`, then `python ingame_tests.py list`, and `python ingame_tests.py -o results.json <case> ...`.
   Real key presses: `python key_press_test.py <process id of the game>`. It brings the game to the front and types; leave the keyboard alone.
5. BeamMP cases: also copy the folder `lua/vehicle/extensions/BeamMP` out of your `BeamMP.zip` into `mods/unpacked/beammp_ve/lua/vehicle/extensions/` of the
   test folder (it is BeamMP's, not part of this repository; not BeamMP itself, only these scripts). Then `python beammp_tests.py list` and so on.

Each case spawns the vehicles, drives them with real velocities and inputs, reads the unit's own state and the game log, and
fails on any Lua error of the mod or any physics instability. The test configuration `ugfast` shortens the net change to 6 s;
everything else is the shipped part. `full_service` uses the shipped configuration and its real times.

Cases where nothing may be caught also have to show that the wheels really came level with the net. Without that, a run in
which the cars never met would count as a pass.

## 3. By hand

Press all eight keys on both vehicles, listen to the sounds, add the panel through the UI apps editor, drive a pursuit on a real
map with curves and traffic.
