# Physics

**Everything in this file is game tuning unless a source is named.** None of it is a published specification.

## Arms

- Two gas struts push, gravity does the rest. Strut force 620 N stowed, 380 N open, damping 1500 Ns/m.
- The latch is a set of stiff beams that the controller makes limp. Check links stop the arms and also lift them by hand (0.28 m/s).
- The drop angle is fitted when deploying, from the height of the pivot above the road, so the tips stop about 10 cm up.
- The tips hinge on the elbow pin. A link bar swings them out while the arms fall.
- Lifting stops if a link carries more than 4 kN.
- Fixed and sliding part of each arm are fully connected sets of beams at 801 kN/m, the tips 1 MN/m, so the arms do not flex visibly.
  While the arms are down, the latch beams hold them against the stops with at most 900 N per beam. Above that they give way and come back.
- Under full braking the nose of the truck dives and the tips scrape the road. That movement is real contact, not flex.

## Arm extension

**A game feature, added on request. No published unit has it.** See REAL_WORLD_RESEARCH.md section 8.

- One hydraulic cylinder in the middle pushes the front half of both arms out by up to 0.40 m, at 0.20 m/s, with at most 6 kN.
- It works only with the arms down. When it meets more than its force it stops and stays there; it does not push through.
- **Keeping clear of the road**: when the lower arm tip would come closer than 6 cm to the road (up to 10 cm with the cylinder out), the check links take the arms up by what is missing, looking 0.1 s ahead.
  They hold that for 0.8 s and let the arms down slowly. Only while the net is spread and nothing is caught; on a straight approach nothing moves. A game feature with tuned values, not found on a real unit.
- The drop angle opens slightly with the stroke (0.15 m more clearance per metre), because long arms dip further when the truck leans.
- The last two folds of the tether are let go from 0.15 m, so the net can follow. Raising the arms pulls the cylinder in first.

## Straps against bodywork

The engine tests **nodes** against triangles. A tight strap has nothing between two nodes, so it could saw through the corner of a bumper.
A separate contact closes that gap (`usGrapplerHull`, `usGrapplerContact`):

- The shape comes from the other vehicle's own collision triangles: how far they reach to both sides, back and down, on a 5 cm grid.
- Each strap is checked at its nodes and half way between, in every physics step. A point inside is pushed out to the nearest face with
  120 kN/m and 35 Ns/m, at most 9 kN. The body gets the opposite force at the same place, on its four nearest nodes.
- Left free: the room round the tires, where the net winds up, and the net bay of the unit itself.
- The shape is the **undamaged** one. A strap still goes round a bumper that has been torn off.

## Net

- 6 rungs of 13 nodes, side straps, rear loops. Straps carry tension only; there are no diagonals, so the ladder folds and wraps freely.
- Modelled flat, as it lies when spread, so the straps are not twisted. The extension `usGrapplerFold` folds it into the tray after spawning.
- **Folding** (all values are tuned for the game, not taken from a real unit): every strap node has guide beams to the arms, whose lengths change from "spread" to "folded".
  The rungs go in one after another, 0.18 m apart, at up to 0.85 m of net per second when the arms rise and 3.2 m/s when they fall. Folded: 4000 N/m and 8 Ns/m; spread: 1500 N/m and 5 Ns/m.
  One more guide per node runs to a point behind the front plate (4000 N/m). Without it the other guides, nearly in one plane, led straps to the wrong side of that plate.
  How an unused net gets back into the tray of a real unit is not documented in the sources found.
- The guides let go at a capture, the rear rung at 450 N per strap.
- Straps push back a little when squashed (50 N/m), so that folded layers do not press each other out of the tray.
- The cables from the tips are separate parts. Their hooks open at 700 N and the cables stay on the arms.
  The hook beam is 2 cm long, so it has a wide length limit: with the engine's default limit it broke and could not be used for a second net.

## Capture

- Coupler radius 15 cm, strength 60 kN per contact (more than both edges of the fuse together, so the tether tears before the net peels off the tire), at most 18 requested; more can latch in the same step.
- Confirmed from 4 contacts on 2 rungs within 1.5 s. Otherwise the attempt is undone.
- Wrap friction grows like a rope round a drum: `exp(0.45 * angle)`, starting after 0.2 turns, full after 1.1 turns, 9000 Nm with 8 or more contacts. The wheel therefore slows over about one turn.

- **Weight.** The webbing in the wheel takes up heat. Two kinds of work count: the brake torque times the turning of the wheel, and a tenth (tuned) of the friction work of a locked wheel that is
  dragged along the road, which grows with the load on that wheel. From 0.11 MJ on strap after strap parts, at 0.15 MJ the net is gone. Estimate behind it: warming polyester by 235 K and melting it
  takes about 0.37 MJ/kg, with 0.4 kg of the 4.7 kg where it rubs. It is not a figure of the maker. In the game a caught car stood at 0.03 to 0.05 MJ.
  In multiplayer the PC of the police driver works this out, the others follow.
- How much the police car can hold back follows from its own weight, tires and brakes; nothing is scripted there.

## Mounting

Estimates from standard screw figures, not data of a real unit. An M12 screw of class 8.8 has 84 mm2 of stress area and carries about 67 kN in tension or 40 kN across.

- **Main bars**: each mounting beam breaks at 90 kN and bends from 34 kN, about two M12 across. One break group per side.
- **Upper supports**: 45 kN per beam, bending from 22 kN. Each side is its own break group, so a support can go while the main bars hold.
- **Rams**: 300 kN/m in tension, slack while the arms fall, 80 kN. They and the check links stop the arms at the same angle.

Normal driving and a catch (28 kN measured in the tether) stay well below this. Measured in the game, arms up: a parked car at 90 km/h and a concrete block at 110 and 200 km/h (the block slides
away) push the unit back by 2 to 23 cm, nothing breaks. At 100 km/h into the back of a semi truck it broke off the Tahoe and stayed on the Explorer.

## Tether

| Quantity | Value | Basis |
|---|---|---|
| Stored / extended | 4.55 m / 9.1 m | reported, see REAL_WORLD_RESEARCH.md section 4 |
| Segments | 26, each two edges | resolution |
| Tear force | 5 kN per edge, 10 kN in all, rising 0.3 % per segment | tuned so that the stopping distance matches the reported one |
| Energy taken by the stitching | about 45 kJ (10 kN x 4.55 m) | follows from the above |
| After full extension | elastic, 130 kN/m per edge and segment | tuned |
| Fuse at the net end | 22 kN per strap edge, averaged over 10 ms | tuned |

The engine does the yielding inside its 2000 Hz step, so payout does not depend on the frame rate. The force shown in
the panel is read from the first segment, averaged over 10 ms, not calculated. Layers leave the folded stack one by one at 260 N per tie.

After a release the strap keeps its stretched length. Only a new net or a vehicle reset restores it.

## Known simplifications

- Net nodes that touch the tread stick to it; real webbing slides until it jams.
- Webbing collides with the unit, but not with other webbing.
- Straps see bodywork as a smooth outline on a 5 cm grid, so small gaps and holes in it count as closed.
- The wrap torque is applied in one step per rendered frame, not per physics step.
- Brake lines, axle and suspension suffer only what the engine's own beams do under the load.
