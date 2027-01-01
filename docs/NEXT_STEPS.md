# Where 2.3 stands (2 January 2027)

Everything is on the local branch `v2.3`. Nothing is pushed or released, and nothing new is installed in the game yet.

## Written, not tested in the game

| Part | State |
|---|---|
| BeamMP: unit, straps, cylinder, tearing off | code done; new cases `jolts`, `copy_rammed`, `extend_while_moving` in `tools/devtest/beammp_tests.py` |
| 11 sounds from real recordings | built, levels and spectra checked, nobody has listened in the game |
| 10 stock vehicles, 5 add-on cars | parts, keys and configurations made from measured nodes; position, ride height and the catch not seen yet |
| Textures, bolts | rendered in Blender only |

## To do, in this order

1. BeamNG closed, then start the test copy with the new files once: the game turns the PNG textures into DDS. `python tools/package.py --textures <its temp folder>`.
2. Multiplayer cases, on 2.2.1 for comparison and on 2.3, then the whole series and the solo cases.
3. Each of the 15 vehicles: spawn, look from the side and the front, lower the arms, catch once. Correct `dy`/`dz` in `tools/grappler_spec.py`. Most doubtful: Explorer height.
4. Pictures for the 15 configurations (the static check lists them as "NO PICTURE YET").
5. Results into `TEST_RESULTS.md`, release texts, install both zips, then ask before pushing 2.3.

`tools/gen_configs.py` makes the configurations of the five add-on cars from the mods installed on this PC. They and the add-on zip stay out of the repository.
