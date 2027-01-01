# Mechanical documentation

No public installation manual, exploded view or wiring diagram was found. The manufacturer supplies manuals to agencies only (S04). This architecture is built from manufacturer text, manufacturer photos and agency documents.

## 1. Overall architecture

```
 vehicle frame rails
   └─ bolted side plates (fixed)
        ├─ upper cross tube + lower cross tube + perforated grille guard (fixed)
        ├─ angled cover shelf, "GRAPPLER" lettering (fixed)
        ├─ tether bundle + release unit behind the shelf (fixed)
        ├─ central actuator and latch (fixed)
        └─ low transverse pivot
             └─ U-frame (moving): front plate/tray + two channel arms + cross tube
                  └─ arm tips: separate channels bolted at the elbow
                       └─ snap hooks → ladder net → yellow tether → release unit
```

## 2. Components

| # | Component | Finding | Source | Class | Confidence |
|---|---|---|---|---|---|
| 1 | Side plates | Flat vertical plates, several large hex bolts low down, angled outward toward the top | S02 | M/V | High |
| 2 | Chassis mount | Full-frame vehicles only; loads go to the frame | S02, S25 | M/R | High (bracket shape **unknown**) |
| 3 | Grille guard | Two cross tubes, round-hole perforated sheet, two slanted stiffeners. An open-centre variant exists | S02 | M/V | High |
| 4 | Cover shelf | Folded sheet carrying the GRAPPLER lettering; stays on the vehicle | S02 | M/V | High |
| 5 | Front plate | Stowed: closes the net bay. Deployed: lies flat as a tray. It moves with the arms | S02 (stowed and deployed compared) | V | High |
| 6 | Arms | Folded steel channel, open side visible when deployed, with a bend ("V-shaped arms") | S02, S17 | M/P | High |
| 7 | Arm tips | Separate channels bolted at the elbow, with a small strut across the joint on each side | S02 close-up | V | High that they are separate; **travel unknown** |
| 8 | Arm cross tube | Joins both arms at the elbow | S02 | V | High |
| 9 | Pivot | Transverse bolts at the bottom corners of the side plates | S02 | V | High |
| 10 | Struts at pivots | Bright cylindrical struts by each pivot; "spring-loaded" (S18), "gas springs" (S29) | S02, S18, S29 | V/P/A | Medium |
| 11 | Actuator | Horizontal cylindrical unit with a rod, centre, behind the net bay | S02 | V | Medium (reads as an electric linear actuator on the latch) |
| 12 | Lower centre latch | Small bracket and hook at bottom centre when stowed | S02 | V | Medium |
| 13 | Safety pins | Red-flag pins, one each side, on lanyards. "Insert safety pins before the pre-shift check… Remove … to arm" | S02, S08 | M/P | High |
| 14 | Finish | Matte/satin black on all steel; bare zinc-look fasteners | S02 | V | High (exact process **unknown**) |

## 3. Net

| Property | Finding | Source | Confidence |
|---|---|---|---|
| Material | Polyester and nylon webbing | S03, S12 | High |
| Layout | Ladder: two side straps joined by cross straps | S02, S29 | High |
| Cross straps | About 7 visible, including the leading edge | S02 | Medium (S29 says 6 rungs) |
| Leading edge | Doubled or padded, bound with ties | S02, S29 | Medium |
| Rings | Metal D/rectangular rings at each strap junction | S02 | High |
| Attachment | Snap hooks at both arm tips; smaller ties at the rear corners | S02 | High |
| Size | 1.5 m sides × 1.32 m rungs, 2 in strap, 9,070 kg | S29 | **Low, unsourced** |

## 4. Tether

| Property | Finding | Source | Confidence |
|---|---|---|---|
| Colour/form | Yellow flat strap folded into an accordion bundle held by ties | S02 | High |
| Function | "Energy-absorbing break-away tether" | S03 | High |
| Length | 30 ft (9.1 m) | S12 (officer running the programme) | High; S29 says 9–12 m |
| Energy absorption | Stitching tears progressively | S29, and consistent with S02/S03 | Medium |
| Release | Interior switch, at any time | S03, S08, S09, S12 | High |
| Peak/plateau force | **Unknown** | n/a | n/a |

## 5. Electrical and controls

Three cab switches: **arm**, **fire (deploy)**, **release tether** (S25, S30). Louisville and NLR policies confirm the release function (S08, S09). Wiring, fusing and current draw: **unknown**. No hydraulics are visible on the current unit; the 2010 patent did use them (S06).

## 6. Dimensions

No official dimension was published. Scaled from the S02 front view against the vehicle, and used for the model:

| Dimension | Model value | Basis |
|---|---|---|
| Pivot width | 0.92 m | V, photo ratio 510 px |
| Arm height, stowed | 0.95 m | V, photo ratio 540 px |
| Top width | 1.20 m | V, photo ratio 670 px |
| Elbow position | 60 % up the arm | V |
| Tray depth | 22 % of arm length | V |
| Reach of net edge | about 1.5 m ahead of the car | S12 ("five feet") |

Treat these as **estimates of ±10 % or worse**.

## 7. Still unknown

Mass, steel grade and thickness, bracket design, strut ratings, tip-segment travel, tether force curve, latch detail, wiring.
