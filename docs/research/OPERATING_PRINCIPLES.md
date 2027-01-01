# Operating principles

## Sequence

| Step | What happens | Source | Class | Confidence |
|---|---|---|---|---|
| 0. Pre-shift | Pins in, function test, pins out to arm | S08 | P | High |
| 1. Arm | First cab switch arms the system | S25, S30 | R | Medium |
| 2. Approach | Close to within a few feet, lined up with one rear wheel. A cover car may hide the deployment | S08, S12, S13 | P | High |
| 3. Deploy | One switch unlocks the arms; they drop forward and stop just above the road | S01, S12, S17 | M/P | High |
| 4. Contact | The net's leading edge is pushed under a **rear** tyre | S12, S17 | P | High |
| 5. Wrap | The **turning wheel pulls the net in** and around tyre, axle and suspension | S12, S13, S28 | P | High |
| 6. Lock | The wheel stops turning | S15, S25 | R | High |
| 7. Pay-out | The net leaves the arms; the tether extends to 30 ft, absorbing energy | S03, S12 | M/P | High |
| 8. Stop | The police vehicle brakes and slows both | S08, S09, S12 | P | High |
| 9. Release (optional) | Third switch drops the tether if the officer is in danger | S03, S09, S12 | M/P | High |
| 10. Recover | Wheel removed to take the net off; car not driven with the net on; warning sticker fitted | S08, S09 | P | High |
| 11. Reload | New net, about 5 min, cutters and adjustable wrench | S01, S03 | M | High |

**It is not a gun.** "Fires" and "shoots" are press language. The arms fall; the wheel does the wrapping.

## Operating envelope

| Parameter | Value | Source |
|---|---|---|
| Minimum target speed | 5 mph (S08, S09, S12); 15 mph at Missoula (S10) | P |
| Maximum by policy | 75 mph (S09, S10, S11); 105 mph (S08); "best below 70" (S30) | P/R |
| Highest reported use | 106 mph, Riverside County | S13 |
| Stopping distance | about 225 ft (69 m) from 45 mph, Frisco PD | S24 |
| Surface | Best on dry, hard pavement | S08, S09 |
| Supporting units | 3 officers recommended; 2 extra units for FWD targets | S09 |

Check on the Frisco figure: 20.1 m/s over 69 m is an average of **2.9 m/s² (0.30 g)**. This is a gentle, controlled stop, and it is the main calibration target for the mod.

## Drivetrain dependence

- **RWD**: a locked driven wheel removes most drive, and often stops the car alone (S15).
- **FWD**: the front wheels keep pulling. The maker warns the net may only flatten the tyre, and advises keeping the tether attached (S16). Louisville policy calls FWD cars unpredictable when grappled (S09).
- Some differentials also lock the other rear wheel (S15).

So the mod must lock **only the captured wheel** and let BeamNG's drivetrain do the rest.

## Avoid on

Fewer than four wheels, ATVs, box trucks, semis, RVs, and vehicles whose rear axle sits deep behind the bumper (S08, S09). The net cannot reach those wheels: this should emerge from geometry in the mod, not from a scripted ban.
