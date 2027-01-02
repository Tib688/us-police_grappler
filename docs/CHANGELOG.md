# Changelog

## 2.4

### Fixed

- **The unit looked as if it hung in the air.** Two main bars now run back under the nose and are clamped to the rails, with a cross tube and two lower tubes, and two supports go
  through the grille to the front of the body, under the hood. Each car has its own set.
- **Struts and cylinders wobbled.** Barrel and rod now always point at each other (3 mm off at most while the arms drop, under 1 mm at rest).
- **Arms and net close to the road.** Two hydraulic rams on the outside carry the lowered arms. They stand at about 60 degrees. The front strap is held about 10 cm above the road.
  Under full braking the arms now come up in time as well: 0.8 cm of clearance was the least measured on the Tahoe, where the tips used to touch.
- **Straps not fastened.** The net is strapped to a rod on each side of the sliding part and to holders on the arm tips, and moves out with the cylinder. The rear rungs are cut to the
  distance of the arms, so they lie straight instead of in waves. The folded tether has no open ends left.
- **Voice in the sounds.** One of the recordings held a hum that sounded like somebody speaking. All sounds are built again from other recordings, and `tools/check_sounds.py` looks for such parts.
- **White lines round the edges** that shimmered with DLSS: wider gaps between the parts in the texture, duller and broken-up wear on edges, darker zinc.

### Changed

- **Weight counts.** A heavily loaded wheel that is driven on grinds the net up. A 12.6 t truck at full throttle tears it and drives away; without throttle it is stopped. Cars are held as before.
- **Textures** use photographed surfaces (scratches, chipped paint, zinc, rust, mud; CC0, see [TEXTURE_SOURCES](TEXTURE_SOURCES.md)) and more relief.
- More hardware: clevis pins with split pins, clamps, paint marks on tightened screws, grommets, hoses with pressed ends.

## 2.3

### Fixed (BeamMP, from the logs of a real two-player session)

- **Unit torn off for one player only.** The copy of the police car on the other PCs worked out its own damage. Its unit now only breaks when the real one does.
- **Net torn off seconds after a catch.** Small position corrections counted as a pull or as a lost grip. The net now takes hold again and only comes off after 2.5 s without contact.
- **Cylinder stuttering, its sound starting over and over.** Copies now follow the real cylinder instead of judging for themselves, and get its position four times a second while it moves.
- **Straps of different length on each PC.** Copies take over the strap length of the real unit.
- **Straps on the road while the arms go up.** The net is now led back into the tray rung by rung as the arms rise, and folds into layers there. Nothing touches the ground any more.
- **Twisted straps when deployed.** Net, side straps and rear loops lie flat.
- **Arm tip broken when raising the arms after a catch** (never released, found in testing the new folding): the folding only takes hold of a net that is on board.
- **Arm tips scraping along the road in fast curves (Tahoe).** When the car leans or dives, the lowered arms come up just enough and go down again slowly.
- **Used net thrown far away.** Squeezed out between two cars, the hidden used net could end up kilometres away. It is put back within a second.

### Added

- **Question when you take out a Tahoe or an Explorer**: "Do you want to equip the police grappler?" at the top of the screen, for 20 seconds, while you can already
  drive. "Equip" fits the unit to the configuration you chose. Livery, colours and all other parts stay, only a push bar is taken off.
- **Chevrolet Tahoe and Ford Explorer** (mods of other authors, needed as well) carry the unit. Fit it with "Equip" or in the parts menu. See [COMPATIBILITY](COMPATIBILITY.md).

### Removed

- **D-Series and Roamer.** The unit is now for the Tahoe and the Explorer only. Saved D-Series and Roamer configurations load without it.

### Changed

- **All eleven sounds are new**, built from real recordings in the public domain. Sources: [SOUND_SOURCES](SOUND_SOURCES.md).
- **The whole unit is modelled again from scratch** in Blender: frame, grille, net bay, release, pins, arms, cylinder, tray, tips, struts, net and straps. Rounded edges, weld beads,
  real hole patterns, nuts and washers, hydraulic fittings. No floating parts left (checked by `tools/check_model.py`).
- **New textures**: one large texture set baked for all steel parts, with wear on the edges, dirt in the corners, scratches and zinc; woven straps with visible twill and stitching.
- The ZIP grew to about 41 MB because of them.

## 2.2.1

### Fixed

- **None of the eight keys worked.** The game drops the key of a vehicle action that no part lists in `actionsEnabled`, and the unit's part did not list them.
  2.2 has this fault for certain; the list was never there in 2.0 and 2.1 either. The old test only looked whether the keys were registered, not whether they were active.
  It now checks both, the static check looks for the list, and `tools/devtest/key_press_test.py` presses the keys for real.

## 2.2

### Added

- **BeamMP**: arms, cylinder, net, catch and release are passed on to the other players, and the caught driver's own wheel and car are really held.
  Simulated with BeamMP's own scripts, not yet played by two people. See [MULTIPLAYER](MULTIPLAYER.md).
- The caught driver gets a message.
- Between players the net latches from further away the faster they drive (1 m at most), because the two PCs never agree exactly on where a car is.

### Changed

- Without BeamMP the unit behaves as in 2.1.

## 2.1

### Added

- **Arm extension**: a hydraulic cylinder pushes the lowered arms out by up to 40 cm (Alt+K), for cars whose wheels sit far from the bumper.
  A game feature, not copied from a real unit. New sound, new line in the panel.
- **Straps against bodywork**: black and yellow straps now go round bumpers and body corners and pull on them. Passing through is much rarer, not ruled out.

### Changed

- **Arms** are stiff: fully braced parts, and held down while lowered. They no longer wobble.
- Net and tether have about twice as many nodes, so they bend round corners more closely.
- The tether tears at the same load as before, but only if the load lasts. Single computing steps no longer count.
- Collision surfaces follow real sheet metal only. The open space between the arms is open.
- Textures ship as DDS.

### Fixed

- The anchor of the tether at the truck could shake itself loose during hard swerves.
- The rear loops of the net were under tension while folded.
- After a hard pull the net could peel off the tire point by point before its fuse opened. The tether is now the weakest link.
- A folded net is checked strap by strap. Any that ended up outside the tray is put back, so it cannot block the arms.

## 2.0

Complete rebuild. Full list of v1 problems: [AUDIT_REPORT.md](AUDIT_REPORT.md).

### Changed

- **Detection**: only rear wheels; a capture counts only when the engine reports attached couplers on at least two rungs.
- **Arms**: fall by gravity and gas struts against real stops instead of following a timer. They can be blocked and bent.
- **Net**: 6 webbing rungs that take tension only, packed in a tray, pulled out by cables from the arm tips.
- **Tether**: 14 physical segments that tear open at about 10 kN from 4.55 to 9.1 m, with a fuse. Force is read, not estimated.
- **Wheel lock**: builds up over about one turn and depends on the contacts.
- **Used net**: can never be used again. Removal 30 s and a new net 300 s, both adjustable.
- **Model**: new Blender project with separate, named parts. New textures.
- G only lowers the arms now. Raising is K. Shift+H removes the used net, Alt+H fits a new one.

### Added

- Panel with state, wheel, tension and payout; ten original sounds; a status key.
- Static check and 40 in-game test cases.
- Reports a bent arm tip instead of claiming that the net is ready.

### Removed

- The separately drawn strap (`art/shapes/`), replaced by the physical tether.
