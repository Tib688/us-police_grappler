# Changelog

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
