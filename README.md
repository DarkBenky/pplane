# pplane — ducted fan parts

STL models, parametric generators and sliced files for the ducted-fan assembly
(fan rotor, duct covers, stator cross and duct extension).

## Layout

```
models/
  fan/      fanV2.stl, fanV2.3mf, Propeller Generator.stl
  covers/   male-cover.stl, female-cover.stl (+ -fixed versions), female-cover.3mf
  cross/    cross.stl (original), cross_v2.stl, cross_v2_assembly.stl
  duct/     extension_tube.stl, tube_fit_test.stl
  hardware/ spacers/ (M2-M6, 12 heights), screws/ (M2-M6, 7 lengths),
            nuts/ (M2-M6), heat_inserts/ (M2-M6), washers/ (M3),
            servos/ (kavan_go17mg_servo.stl, kavan_go9mg_servo.stl)
  test-stand/ motor_test_stand_base.stl, motor_test_stand_lid.stl
  battery/  lead_acid_12v_7.2ah.stl, lipo_6s_113x43x37.stl
  buck-boost-converter/ buck_boost_case_body.stl, _lid.stl, _assembly.stl
  reference/ build_volume_256.stl, build_volume_256_frame.stl
  boat/     bow/stern foam-fill caps, thin_end_plates/ (legacy), benches
scripts/    cross_generator.py, fix_cover_pins.py, tube_generator.py,
            hardware_generator.py, servo_generator.py, test_stand_generator.py,
            battery_generator.py, lipo_battery_generator.py,
            build_volume_generator.py, buck_boost_case_generator.py,
            boat_bow_stern_generator.py, boat_end_cap_generator.py,
            boat_inside_split_generator.py
backups/    pre-edit copies of the models above (not printed)
prints/     sliced gcode, PLA
cad/        engine.blend — Blender assembly / inspection scene
docs/photos reference photos of the printed parts and caliper/protractor measurements
```

## Scripts

All scripts read and write inside `models/`, so they can be run from anywhere.
Python: `/home/user/miniconda3/bin/python` (needs `numpy`, `scipy`, `trimesh`, `manifold3d`).

| script | reads | writes |
| --- | --- | --- |
| `scripts/cross_generator.py` | – | `models/cross/cross_v2.stl`, `cross_v2_assembly.stl` |
| `scripts/fix_cover_pins.py` | `models/covers/male-cover.stl`, `female-cover.stl` | `models/covers/*-fixed.stl` |
| `scripts/tube_generator.py` | `models/covers/*-cover.stl` | `models/duct/extension_tube.stl`, `tube_fit_test.stl` |
| `scripts/hardware_generator.py` | – | `models/hardware/{spacers,screws,nuts,heat_inserts,washers}/*.stl` |
| `scripts/servo_generator.py` | – | `models/hardware/servos/kavan_go17mg_servo.stl`, `kavan_go9mg_servo.stl` |
| `scripts/test_stand_generator.py` | – | `models/test-stand/motor_test_stand_*.stl` |
| `scripts/battery_generator.py` | – | `models/battery/lead_acid_12v_7.2ah.stl` |
| `scripts/lipo_battery_generator.py` | – | `models/battery/lipo_6s_113x43x37.stl` |
| `scripts/build_volume_generator.py` | – | `models/reference/build_volume_256*.stl` |
| `scripts/buck_boost_case_generator.py` | – | `models/buck-boost-converter/buck_boost_case_*.stl` |
| `scripts/boat_bow_stern_generator.py` | – | `models/boat/boat_bow_stern_cap_*.stl` |
| `scripts/boat_end_cap_generator.py` | `models/boat/boatend.stl` | `models/boat/thin_end_plates/boat_bow_stern_cap_*.stl` (legacy) |
| `scripts/boat_inside_split_generator.py` | `models/boat/boatinside*.stl` | `models/boat/*_optimized.stl`, `models/boat/legs_inside/*.stl` |

`fix_cover_pins.py` is **not idempotent** — run it on the *original* covers only
(the `-fixed` files already in the repo are the result; running it again adds the
pins a second time).

## Key dimensions

**Fan (`fanV2.stl`)** — bore enlarged from 12.0 to **12.6 mm** (r 6.3, 90-sided).
Bottom opening stays 12.8 mm. Watertight, ~84k triangles.

**Cross (`cross_v2.stl`)** — arms 25.87 mm high, tip radius 63.25 mm,
M3 heat-insert holes **Ø4.2 × 7.5 mm** (Ø3.95 insert + 0.25 mm tolerance) with
Ø4.8 chamfer; **hole span 39.0 mm** (clear gap between chamfer rims), hole centres
at r 21.9 mm (motor bolt pattern).
**Ø7.5 mm through-hole** in the centre (5 mm shaft + clearance), reinforced by a
**Ø18 mm hub** spanning the full arm height (5.25 mm wall around the hole; the hub
top is flush with the motor mounting face).
Mid-height diamond ring at r 34 mm with a 0.8 mm web down to a 2 mm bell-mouth base
(support-free print). 37.2 cm³ ≈ 46.2 g PLA.

**Covers (`male-cover.stl` / `female-cover.stl`)** — half shells, roughly
Ø139.6 mm; wall **6.35 mm**; bore r 61.75 (male) / 64.99 (female);
top rim at z 69.105 with a **41.7° bell-mouth chamfer** running down to
(r − 6.35, z 63.454). Pins fixed to Ø2.4 / sockets Ø2.6, centred, ≈1.2 mm walls.

**Extension tube (`extension_tube.stl`)** — 25 mm tall collar added on top of the
covers. Same 6.35 mm wall, outer surface follows the real cover outline (sampled
from both halves), bottom face is the same **41.7° cone** so it seats flush in the
cover's bell mouth and is held with hot glue. 73.6 cm³ ≈ 91 g PLA.
Verified seat gap vs the cover: 0.01–0.02 mm. `tube_fit_test.stl` is an 8 mm tall
version of the same seat for a quick fit check.

**Hardware references (`models/hardware/`)** — generic M2-M6 spacers, screws,
nuts and heat inserts for fit checks in CAD/slicer, plus an M3 washer. Heat insert
(measured kit part): body Ø3.95 × 5.92 mm, Ø2.4 bore,
0.3 mm outer / 0.2 mm bore lead-in chamfers, no flange. M3×10 socket-head screw:
head Ø5.5 × 3.0 mm, 2.5 mm hex socket, 10 mm shank. Hex nut: 5.5 mm A/F ×
2.4 mm. Washer: Ø7.0 × Ø3.2 × 1.0 mm. These are reference geometry only — use
real steel hardware in the assembly. The cross's 4.2 mm insert holes are a loose
slip fit for this 3.95 mm insert (0.25 mm clearance, for easy heat-setting); if
they feel too loose after heat-setting, drip in CA glue or rerun the generator
with `M3_HOLE_CLEARANCE = 0.15`. The test stand still uses Ø4.0 mm (0.05 mm
clearance) insert holes. The test stand's Ø5.8 × 0.7 mm counterbores act as lead-ins for this
flangeless insert.

**Servo references (`models/hardware/servos/kavan_go*.stl`)** — solid fit-check models
of the two KAVAN GO micro servos, generated from KAVAN's dimension drawings.
Frame: X = long axis (cable exits at −X), Y = case width, Z = up with the case
bottom at 0 and the output shaft pointing +Z.

| | GO-17MG (analog, metal gears) | GO-9MG (digital, steel gears) |
| --- | --- | --- |
| case | 28.3 × 13.3 × 26.4 mm (29.75 boss) | 23.0 × 12.1 × 21.4 mm (26.4 boss) |
| total height | 34.0 mm over the shaft | 29.6 mm over the shaft |
| flange | 37.75 × 13.5 mm, 2 mm thick, underside z 19.4 | 31.8 × 12.1 mm, 2 mm thick, underside z 17.1 |
| mounting slots | 2 × Ø3.5, open-ended, 34.0 mm centres | 2 × Ø2.2, open-ended, 28.0 mm centres |
| output shaft | Ø4.0 / 20T, at x −5.8 | Ø5.0 / 21T, at x −5.45 |
| horn screw hole | Ø2.0 | Ø2.2 |
| real weight | 17 g | 11 g |

The 9MG's mounting pattern is asymmetric about the shaft (8.57 mm to the near
slot, 19.43 to the far one). Dimensions the drawings do not print — the 17MG's
case shoulder, its 34.0 mm slot centres and its Ø4.0 shaft, and the 9MG's boss
cone and 4 mm peg — were scaled off the drawings and are listed in the
`servo_generator.py` docstring. The cable is not modelled (the real servos have
a bare lead exiting flush at the case bottom); horns are not included either.

**Battery (`models/battery/lead_acid_12v_7.2ah.stl`)** — 12 V 7.2 Ah SLA
reference: **151.2 × 65.6 × 99.4 mm** overall (L × W × H). Case is 94.4 mm
tall; two 5 mm terminal posts bring the overall height to 99.4 mm. 3 mm corner
radius, 1 mm top/bottom edge chamfers, six vent-cap recesses, 0.8 mm recessed
bottom, and raised +/− marks. Terminals are at x +55 mm, y ±20 mm, with
10 × 1.2 mm spade tabs (positive at −Y). 99.4 mm is treated as the overall
height including terminals; if it is the case-only height, set `CASE_HEIGHT`
to 99.4 in `scripts/battery_generator.py`.

**6S LiPo (`models/battery/lipo_6s_113x43x37.stl`)** — hardcase reference:
**113 × 43 × 37 mm** (L × W × H), 4 mm corner radius, 1.2 mm top / 0.8 mm bottom
edge chamfers, 0.5 mm top label recess with six cell dots, and a 0.8 mm recessed
bottom. The +X end has a recessed XT90-style socket (20 × 12 × 8 mm) with two
Ø5.5 mm bullet holes and a recessed 22 × 8 × 5 mm balance socket with seven
1.2 mm pins. Connectors are recessed so the outer envelope stays exactly
113 × 43 × 37 mm; add external lead loops if you need wire clearance in a
holder.

**Motor test stand (`models/test-stand/`)** — plus-shaped sand-ballast base
180 × 180 mm, 40 mm tall, 3 mm walls, ~446 cm³ cavity (~713 g dry sand), four
Ø10 mm columns at r 75 with Ø4.0 × 7.5 mm heat-insert holes and Ø5.8 × 0.7 mm
lead-in counterbores. Plus-shaped lid 180 × 180 × 8 mm with the same 4 × M3
motor pattern as the cross: holes at r 21.9 mm (same 43.8 mm centers; 39 mm
clear between the cross's chamfer rims), 8 mm deep with Ø5.8 × 0.7 mm lead-in counterbores, 3.5 mm bosses, a
Ø16 × 2.5 mm centering pocket, and a 2 mm lip that seats inside the cavity to
align and seal the lid. Four Ø3.4 through-holes with Ø6 × 3 mm counterbores at
r 75. Base ≈164 g PLA, lid ≈143 g PLA; ≈1.02 kg with sand. Motor screws
M3 × 8; base screws M3 × 10.

**Buck-boost converter case (`models/buck-boost-converter/`)** — body + lid from
the supplied drawing. Outer **79.7 × 54 × 44 mm** (2 mm floor + 40 mm inside +
2 mm lid), **side walls 1.2 mm, back wall 2 mm, floor 2 mm**, inside
**77.3 × 52 × 40 mm** — the drawing's 75.7 × 50 assumed 2 mm walls all round, so
thinning the sides buys 1.6 mm of width and the open front adds the 2 mm of
front-wall thickness to the depth. The **front is completely open** (77.3 × 40)
so the converter slides in and its terminals
stay accessible; the top is closed by a **2 mm plate with a 3 mm locating lip**
that is **U-shaped — sides and back only, nothing across the front**, so no
finger of plastic hangs down into the open front and the lid's front edge is
flush with the opening. Lip 76.9 × 51.8 mm overall with 0.2 mm clearance per
side; the two arms run the full 54 mm depth (glue or tape the lid down). A
**24 × 35 mm window** in the floor is centred, rear edge flush with the inside
back face (front edge 15 mm behind the drawing's inside front face, 17 mm behind
the actual open front) for heatsink/connector pass-through. **Four
flared feet** (10 mm at the top → **14 mm at the bottom**, 9 mm tall) spread the
load out instead of in: their bottom faces are flush with the case outline, so
the standing footprint is still exactly 79.7 × 54 mm but the contact area is
4 × 14 × 14 = **784 mm²** (vs 196 mm² for an inward taper) — the case no longer
rocks or tips when the converter is pulled out through the open front. Body
≈29.3 g, lid ≈12.0 g PLA. Front is at −Y, feet down.
Tune `LID_CLEARANCE` (lid fit), `WALL_SIDE` (1.0 mm still prints as
2.5 perimeters at 0.4 mm), `FOOT_BOTTOM` (stability) or `FOOT_OVERHANG` (let the
pads stick out past the outline) in `scripts/buck_boost_case_generator.py`.

**Lid/body compatibility — the two generations do not mix.** Thinning the side
walls moved the inner faces 0.6 mm/side outward, so the lid lip had to grow with
them. The lip of `buck_boost_case_lid.stl` is 0.6 mm/side too wide for the first
generation body (2 mm walls, inner 75.7 × 50) — it physically interferes (3349
lip vertices inside the wall). If the body was already printed from that version,
use `buck_boost_case_lid_for_2mm_body.stl` instead (made by
`... --legacy-lid`); it has the same 0.20 mm/side clearance the original design
had.

| lid | body inside | lip | fit |
| --- | --- | --- | --- |
| `buck_boost_case_lid.stl` | **77.3 × 52** (current, 1.2 mm sides) | 76.9 × 51.8 | 0.20 mm/side |
| — same lid on the old 75.7 × 50 body | | | **−0.60 mm/side, won't fit** |
| `buck_boost_case_lid_for_2mm_body.stl` | 75.7 × 50 (old, 2 mm sides) | 75.3 × 51.8 | 0.20 mm/side |
| — same lid on the current 77.3 × 52 body | | | +1.00 mm/side, loose |

**Build volume (`models/reference/`)** — 256 × 256 × 256 mm envelope for a
256 mm-class printer. `build_volume_256.stl` is the solid cube;
`build_volume_256_frame.stl` is a 12-edge cage with 3 mm square beams inside the
same envelope (250 mm clear inside the beams). Both are centred on X/Y and sit
on Z=0, so their bounds are X/Y −128…+128 mm and Z 0…256 mm.

**Boat caps (`models/boat/`)** — `boat_bow_stern_cap_*.stl` are the current
foam-fill bow/stern caps: 1.5 mm skin, 2.5…3 mm outside the original hull, with
the hull's flat-pad/V front section (188 mm half-width, pads at y 60…133 /
z 145, keel at z 108) and 1.5 mm clearance to the inside liner. The cap starts
at x = 255 over the front of the liner and runs to x = 500, with a straight
plan taper from x = 340 to a 0.5 % tip, a 70 mm keel rocker and a solid tip
raked back 15 mm at the bottom. Open inboard end; Ø24 fill + Ø8 vent per half;
no deck recess. Printable port/starboard halves are 245 × 192.25 × 198 mm and
fit the 256 mm build cube; the full cap is 245 × 384.5 × 198 mm. Use the same
pair at bow and stern and rotate 180° for the stern. Details in
`models/boat/README.md`.

The earlier **thin 2 mm end plates** (flat plates with no sleeve or nose) are
kept in `models/boat/thin_end_plates/` and are regenerated by
`scripts/boat_end_cap_generator.py`. The current caps come from
`scripts/boat_bow_stern_generator.py`, which writes the same base file names in
`models/boat/`.

**Optimized boat benches (`models/boat/`)** — `boatinside_optimized.stl`,
`boatinside2_optimized.stl`, `boatinside_hole_optimized.stl` and
`boatinside_hole2_optimized.stl` are the bench bodies with all lower supports
removed. The separate leg pieces are in `models/boat/legs_inside/` (two leg
frames for the regular benches, three pieces for each hole bench). Each body
has 0.2 mm deep alignment pockets with 0.5 mm clearance; matching keys and 1–4
dot codes identify the positions. Print the long leg pieces on their sides.
Details in `models/boat/README.md`.

## Printing notes

* Duct parts: print the tube **upside down** (flat top face on the bed); the seat
  cone then becomes a ~42° overhang — fine on most printers, add support if needed.
* The cross prints support-free upright; the 2 mm base needs a brim.
* Test-stand base: print upright as modeled, no supports. Test-stand lid: print
  **flipped** (motor face on the bed, bosses up); the Ø16 × 2.5 mm center pocket
  bridges at 2.5 mm — fine on most printers, or drill it out afterwards.
* Buck-boost case body: print **upside down** (open top on the bed, feet up),
  with a brim — the first layer is only the 2 mm top rim. The only bridging is
  the 2 mm floor, which is supported on the left, right and back walls (a 75.7 mm
  bridge); 3 perimeters and 4 top layers handle it. Printing it feet-down would
  put the whole floor in mid-air, so don't. The flared feet become a 2 mm / 12.5°
  overhang at the very top of the print, which needs no support.
  The lid prints plate-down with the lip up — **flip it over in the slicer** (as
  exported the lip is on the bed, which leaves the 2.2 mm plate rim overhanging).
* Fill the test-stand cavity with dry sand (or lead shot for more mass) before
  screwing the lid down. A plastic bag liner keeps sand contained and dry.
* Fan blades are thin (median ~0.8 mm, some edges ~0.3 mm). SLM in AlSi10Mg is
  risky at that wall thickness — MJF/SLS PA12 or SLA works better.
* Battery and build-volume STLs are reference envelopes for holder/part design,
  not functional objects to print.
