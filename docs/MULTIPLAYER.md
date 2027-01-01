# Multiplayer

Study of 2027-01-01. **Nothing here was tested with two players.** Sources: the source code of BeamNG.drive 0.41.0.0 and of the installed
BeamMP 4.23.2 (its release notes name BeamNG 0.41). Conclusions about BeamMP come from reading code, not from a session.

## Several players on one PC (the game's own multiseat)

Should work as it is:

- The game runs a key's command in the vehicle of the player whose device was used, so each player controls their own unit.
- Every unit keeps its own state. Two units catching two cars at once is a test case (`two_units`).

Gaps:

| Gap | Reason | Work |
|---|---|---|
| The panel shows player 1 only | The controller sends it only while `playerInfo.firstPlayerSeated` | Send for every seated player, one panel or block each |
| Messages do not say whose unit they mean | One shared message area | Put the player or vehicle name in front when several play |
| No keys on a gamepad | Only keyboard defaults are shipped | The second player binds them under Options > Controls, or ship gamepad defaults |

## BeamMP

**Version 2.1 does not work between players.** Every player's PC simulates its own copy of all cars. BeamMP sends position, inputs and
`electrics`, but not what a mod's controller does.

| What happens now | Why |
|---|---|
| Others see the arms stay up | Keys act on the officer's own copy only. `usgrappler_deployed` is sent along with the other `electrics`, but nothing reads it |
| The officer sees a catch, the other driver feels nothing | The net latches to the officer's copy of that car. BeamMP keeps moving this copy to where its driver really is |
| The tether may tear for no visible reason | Those position corrections pull on it |
| Latched webbing is not repeated elsewhere | BeamMP repeats couplers only from a vehicle's own JBeam list; webbing is coupled from Lua. It is ignored, without an error |

### What is needed

BeamMP has an interface for this: a vehicle extension answers the hook `onBeamMPLoadControllerSyncFunctions` and registers controller
functions with `controllerSyncVE.addControllerTypes`. BeamMP then sends the calls of the owner to all copies. It also translates a vehicle
number placed in `vehID`. No server plugin is needed for that.

1. Send results, not key presses: arms down, arms up, extension, safe or armed, net state. A toggle could end up reversed on a copy.
2. Only the officer's own vehicle looks for wheels and decides about a catch. Copies must never decide.
3. Send the catch as vehicle, wheel and time. Every PC then latches its own net to that wheel, also the PC of the caught driver. That one matters:
   only there are the wheel lock and the pull real.
4. Only the officer's own vehicle may open the fuse, release or remove the net. On copies the fuse is off.
5. Allow for delay: on other PCs the wheel is not exactly where it was. Copies need a wider latch radius or a few retries.
6. Send the whole state again after a reset and when somebody joins.
7. Leave all of this out when BeamMP is not running.

Open questions that only a session can answer: how strongly the position corrections fight the tether, what delay is still usable, and
whether the option that simplifies other players' cars removes the unit.

Needed for a test: a BeamMP server with the ZIP in `Resources/Client`, and two players on two PCs.
