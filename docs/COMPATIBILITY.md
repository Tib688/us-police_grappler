# Compatibility

Built and tested on BeamNG.drive 0.41.0.0 (build 332972), Windows. Other versions: **not verified**.

| Vehicle | Slot | Ready-made configuration |
|---|---|---|
| Gavril D-Series (`pickup`) | front bumper accessory | Ranger Tire Net |
| Gavril Roamer (`roamer`) | front bumper accessory | Sheriff Tire Net |

Since 2.3, in the slot "Additional Modification". Each was checked in the game once: height, distance to the bumper, arms down and up, one catch of a
Grand Marshal at about 12 m/s (`tools/devtest/host_tests.py`). Long or fast pursuits with them were not tested.

| Vehicle | Ready-made configuration |
|---|---|
| `bastion`, `fullsize`, `legran`, `midsize`, `lansdale`, `van`, `etk800`, `sunburst2` | Police Tire Net |
| `wendover` | Interceptor Tire Net |
| `hopper` | Sheriff Tire Net |
| Add-on zip: `ARtahoe21`, `ARexplorer18`, `ct5`, `AR14charger`, `crownvic` (cars of other authors, needed as well) | Police or Sheriff Tire Net |

On these cars take off the push bar: it stands where the unit goes. The ready configurations have none.

- Bumpers without that slot (Roamer sport and off-road) cannot carry the unit.
- The unit takes the place of other front accessories such as bull bars.
- These are stand-ins for the full-frame trucks the real unit is sold for. Nothing here means the manufacturer approves them.
- **Targets**: any vehicle with two axles, tires and tread nodes. All rear axles count on trucks with more than two axles. Trailers, props and vehicles lying on their side are ignored.
- **Keys**: G, K and their Shift/Alt variants with G, H and K (Alt+K since 2.1) are free in the stock keyboard map. They can be changed under Options > Controls.
- **Other mods**: all names carry `tib688`. The mod changes no game file.
- **Multiplayer**: BeamMP is supported since 2.2, tested in a simulation only. Several players on one PC should work, not tested. Setup and limits: [MULTIPLAYER.md](MULTIPLAYER.md).
