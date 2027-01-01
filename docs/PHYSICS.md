# Physics

**Everything in this file is game tuning unless a source is named.** None of it is a published specification.

## Arms

- Two gas struts push, gravity does the rest. Strut force 620 N stowed, 380 N open, damping 1500 Ns/m.
- The latch is a set of stiff beams that the controller makes limp. Check links stop the arms and also lift them by hand (0.28 m/s).
- The drop angle is fitted when deploying, from the height of the pivot above the road, so the tips stop about 10 cm up.
- The tips hinge on the elbow pin. A link bar swings them out while the arms fall.
- Lifting stops if a link carries more than 4 kN.

## Net

- 6 rungs of 7 nodes, side straps, rear loops. Straps carry tension only; there are no diagonals, so the ladder folds and wraps freely.
- Packed in the tray with slack where the real strap is folded. Retainers hold it: rungs 2 to 6 come free once the tray has opened, the rear rung at 450 N per strap.
- The cables from the tips are separate parts. Their hooks open at 700 N and the cables stay on the arms.
  The hook beam is 2 cm long, so it has a wide length limit: with the engine's default limit it broke and could not be used for a second net.

## Capture

- Coupler radius 15 cm, strength 30 kN per contact, at most 18 requested; more can latch in the same step.
- Confirmed from 4 contacts on 2 rungs within 1.5 s. Otherwise the attempt is undone.
- Wrap friction grows like a rope round a drum: `exp(0.45 * angle)`, starting after 0.2 turns, full after 1.1 turns, 9000 Nm with 8 or more contacts. The wheel therefore slows over about one turn.

## Tether

| Quantity | Value | Basis |
|---|---|---|
| Stored / extended | 4.55 m / 9.1 m | reported, see REAL_WORLD_RESEARCH.md section 4 |
| Segments | 14, each two edges | resolution |
| Tear force | 5 kN per edge, 10 kN in all, rising 0.6 % per segment | tuned so that the stopping distance matches the reported one |
| Energy taken by the stitching | about 45 kJ (10 kN x 4.55 m) | follows from the above |
| After full extension | elastic, 90 kN/m per edge and segment | tuned |
| Fuse at the net end | 22 kN per strap edge | tuned |

The engine does the yielding inside its 2000 Hz step, so payout does not depend on the frame rate. The force shown in
the panel is read from the first segment, not calculated. Layers leave the folded stack one by one at 260 N per tie.

After a release the strap keeps its stretched length. Only a new net or a vehicle reset restores it.

## Known simplifications

- Net nodes that touch the tread stick to it; real webbing slides until it jams.
- Webbing does not collide with itself.
- The wrap torque is applied in one step per rendered frame, not per physics step.
- Brake lines, axle and suspension suffer only what the engine's own beams do under the load.
