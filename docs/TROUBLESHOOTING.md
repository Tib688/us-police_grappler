# Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| G does nothing | The unit is safe, or the net is used | Shift+G first. If the net is used: Shift+H, K, Alt+H |
| "Tire net damaged: ... arm tip bent" | The arms fell on a bumper, or hit something | Reset or repair the vehicle. Lower the arms about 10 m behind the car |
| The net touches the car but nothing is caught | Only rear wheels can be caught, and the wheel must turn into the net | Put the truck 0 to 1.1 m to the side of the target's line |
| Alt+K does nothing | The cylinder works only with the arms down | G first |
| The arms do not go out all the way | Something is in front of them | Alt+K pulls them in again, then back off |
| A new net is refused | Arms still down, truck moving, or the old net still in the wheel | Stop, Shift+H, K to raise, then Alt+H |
| The net change takes five minutes | That is the maker's figure | Tuning menu, "Net replacement time" (5 to 600 s) |
| The tether stays long after a release | The strap is torn open for good, as in reality | Fit a new net |
| The part is not in the list | Another car than the Tahoe or the Explorer, or the car mod is missing | See [COMPATIBILITY](COMPATIBILITY.md) |
| No panel | It has to be added once | Escape menu > UI Apps > add "Police Tire Net" |
| The keys do something else | Another mod or your own bindings use them | Options > Controls, search "tire net" |
| Old shapes or missing textures after an update | Cached files | Remove the older ZIP, then clear the cache in the BeamNG launcher |

If it still fails, look for `usGrappler_tib688` in `beamng.log` in the BeamNG user folder. Every change of state, failed capture attempt and broken strap is written there.
