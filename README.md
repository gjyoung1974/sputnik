# Sputnik-1 beacon transmitter, 12 m band (24.906 MHz)

A KiCad 9 project for a three-tube transmitter modeled on the Sputnik-1 beacon, moved from the original 20.005 MHz to the amateur 12 m band.
The crystal oscillator of the original is replaced by a Si5351 clock module under a Raspberry Pi Pico, so the first tube works as a tuned amplifier and the other two as a push-pull power amplifier.

Sputnik-1, the first artificial satellite, was launched by the Soviet Union on October 4, 1957.
Its only payload was a pair of one-watt beacon transmitters on 20.005 and 40.002 MHz, frequencies chosen so that radio amateurs and anyone with a shortwave receiver could hear it pass overhead.
The transmitters keyed each other alternately to produce the famous "beep-beep", and the length of the pulses carried crude telemetry on the temperature and pressure inside the sphere.
They ran from silver-zinc batteries for three weeks before falling silent, and the satellite burned up on re-entry on January 4, 1958.
Each transmitter used three 2P19B rod pentodes, the same subminiature tubes this board is built around.

![Original Sputnik-1 transmitter schematic](sputnik.jpg)
Original 1950's schematic

![Top side of the board](docs/board-top.png)
PCB render of this project


## Board DRC validation

| Check | Result |
|---|---|
| Schematic ERC | 0 errors, 0 warnings |
| Board DRC | 0 errors, 0 unconnected pads, 0 schematic parity issues, 138 silkscreen warnings (see [Board style](#board-style)) |
| Board | 216 × 146 mm, two layers, through-hole, fully routed, no copper pours |
| Pico firmware | Not in this repository |
| Low-pass filter | Not on the board; needed before going on the air |

## Repository contents

| Path | What it is |
|---|---|
| `sputnik-12m.kicad_pro` | KiCad project; open this one |
| `sputnik-12m.kicad_sch` | Schematic, one A3 sheet, with build notes on the sheet |
| `sputnik-12m.kicad_pcb` | Routed board |
| `docs/schematic.pdf` | Schematic exported for reading without KiCad |
| `docs/board-top.png`, `docs/board-bottom.png` | Renders of both sides |
| `tools/retro_fit.py`, `tools/retro_tracks.py` | Round the track corners and widen the tracks after routing |
| `sputnik.jpg` | The published Russian schematic the design follows |
| `sputnik.gif` | The same drawing rotated a quarter turn |
| `formers/coil_former.scad` | OpenSCAD source for the printed coil formers |
| `formers/L4_former.stl`, `L6_former.stl` | Printable formers for the two tank coils, with preview images |
| `sym-lib-table`, `fp-lib-table` | Point at the shared `sputnik` symbol and footprint libraries |
| `sputnik-12m-backups/` | KiCad's automatic backup archives |

## Circuit

Reference designators follow the original schematic (`sputnik.jpg`).
Parts added for this version are A1, D1, J2–J4, L7, R6 and C25–C27.

**Clock and control.**
A Raspberry Pi Pico (A1) programs a Si5351 breakout plugged into J3 over I2C: SDA on GP4, SCL on GP5.
CLK0 carries the transmit frequency, 24.906 MHz or anywhere else in the band.
GP15 is brought out on J4 as a logic-level key signal for an external high-voltage keying stage.
The Pico runs from 5 V on J2 through Schottky diode D1 into VSYS, and the Si5351 module runs from the Pico's 3.3 V pin.

**Driver, VL1.**
L7, trimmer C25 and R6 form a resonant step-up network that raises the 3.3 V clock roughly tenfold at the grid of VL1, coupled through C26.
The anode works into tank coil L4 (1.02 µH), tuned by C7 and trimmer C9, with about 40 pF in total across the coil.
C9 covers roughly 22.9–26.4 MHz.

**Power amplifier, VL2 and VL3.**
Two grid taps on L4, two turns either side of the center tap, drive the push-pull pair through C11 and C12.
The anodes work into tank coil L6 (1.32 µH), tuned by C18, C19 and the butterfly capacitor C20, with about 31 pF in total across the coil.
A two-turn link over the center of L6 feeds the BNC socket XW1.

**Keying.**
The KEY terminal supplies the screen grids of VL2 and VL3, so switching +90 V onto it keys the amplifier.
The board has no keying stage of its own.

**Filaments.**
The three directly heated filaments are in series between COM and −7V5: COM – L1 – VL1 – L2 – VL2 – VL3 – −7V5.
The resistance of L1 and L2 sets the filament voltage, and R4 and R5 shunt the VL2 and VL3 filaments.

### Changes from the original drawing

- Crystal ZQ1 and C2 are removed, and VL1 is driven from the Si5351.
- C3 and C4 become filament and COM bypasses.
- L1–L6, C7, C9, C18, C19 and C20 have new values for 24.906 MHz.
- The capacitors left blank on the drawing (C1, C6, C17, C21) are given values.
- The two tapped antenna outputs are replaced by one link-coupled BNC output.
- C8 is still selected on test, as on the original.

## Connectors

**J1, power and key (7-way 5.08 mm screw terminal)**

| Pin | Net | Use |
|---|---|---|
| 1 | GND | Chassis and RF ground |
| 2 | −7V5 | Negative end of the filament string |
| 3 | COM | Common battery rail: HV negative, filament positive |
| 4 | KEY | Keyed +90 V to the PA screen grids |
| 5 | +10V | PA suppressor grids |
| 6 | +90V | Driver screen grid |
| 7 | +130V | Anode supply for all three tubes, through chokes L3 and L5 |

Voltages are labeled relative to COM.

| Connector | Pins |
|---|---|
| J2, 5 V in (2-way screw terminal) | 1 GND, 2 +5 V |
| J3, Si5351 module (1×7 socket) | 1 CLK0, 2 CLK1, 3 CLK2, 4 SCL, 5 SDA, 6 GND, 7 VIN |
| J4, key output (1×2 header) | 1 GP15, 2 GND |
| XW1, antenna (BNC) | Center to the L6 link, shell to GND |

CLK1 and CLK2 are not connected.
Si5351 breakouts differ in pin order, so check the module against J3 before plugging it in.

### Grounds

GND is the chassis, RF and logic ground.
It is a 3 mm bus that runs around the edge of the board on the bottom side, with tracks from it to each ground point; there are no copper pours.
The PA bypass capacitors C13–C17 sit directly over the bus, and the PA tank ground (C18, C19, C20 rotor, L6 link, BNC shell) reaches it through a 2.4 mm track from C19.
COM is a separate rail, joined to GND on this board only through capacitors.
The companion power supply ties GND to the −7V5 rail, which puts COM at +7.5 V above chassis.

## Parts

| Reference | Value | Notes |
|---|---|---|
| VL1–VL3 | 2P19B (2П19Б) | Rod pentode with flying leads |
| A1 | Raspberry Pi Pico | Through-hole mounting |
| J3 | Si5351 breakout | Plugs into a 1×7 socket |
| L4 | 1.02 µH, 10 turns | Air core, see [Coils](#coils) |
| L6 | 1.32 µH, 12 turns | Air core with 2-turn output link |
| L1, L2 | 33 µH | Filament chokes |
| L3, L5 | 22 µH | Anode chokes |
| L7 | 3.3 µH | Clock step-up |
| C9, C25 | 3–15 pF | Air trimmers |
| C20 | 2 × 3–25 pF | Butterfly variable |
| C7 | 27 pF | |
| C8 | 7 pF | Selected on test |
| C18, C19 | 39 pF | |
| C11, C12, C26 | 100 pF | |
| C5, C6, C10 | 1200 pF | |
| C1, C13, C15–C17, C21 | 3600 pF | |
| C3, C4, C14 | 10 nF | |
| C27 | 100 nF | |
| R1 | 130 k | |
| R2, R3 | 22 k | |
| R4 | 240 Ω | |
| R5 | 91 Ω | |
| R6 | 5.1 k | |
| D1 | 1N5817 | |
| J1, J2 | Phoenix MKDS 1,5 | 7-way and 2-way, 5.08 mm pitch |
| XW1 | BNC, vertical | TE 1478204 footprint |

Capacitors on the +130 V and +90 V rails need a voltage rating to match.
The schematic does not specify ratings.

### Tube leads

The tube symbol's pin numbers are functional (1 F1, 2 G1, 3 G2, 4 G3, 5 A, 6 F2) and are not the lead order of the tube.
The footprint follows the data sheet: five leads leave the base, and the anode is the lead on top of the envelope.

| Base lead | Electrode | Silkscreen |
|---|---|---|
| 1 | Filament | F |
| 2 | G3 | G3 |
| 3, 5 | Not used, or cut off at the factory | no pad |
| 4 | G1 | G1 |
| 6 | G2 | G2 |
| 7 | Filament | F |
| Top of envelope | Anode | A |

The base pads are in lead order, with the lead number printed between each pad and the envelope.
The anode pad is on the tube axis, 4 mm past the tip.
The data sheet guarantees only 20 mm of anode lead, so each tank sits at its tube's tip: L4 below VL1, and C20 and L6 above VL2 and VL3.

## Board style

The copper is drawn to look like a hand-taped board of the early 1960s.

- No ground plane: an edge ground bus with large-radius corners, and tracks to it.
- The board corners are rounded to a 21.3 mm radius, concentric with the bus, and the four M3 mounting holes sit inside the bus corners, 12 mm in from each edge.
- Round pads of 2.5–2.8 mm on everything except the Pico and the two pin headers, which keep their library pads because of the 2.54 mm pitch.
- Tracks of 1.2–2.8 mm with every corner rounded. The I2C, clock, 3.3 V and VSYS tracks near the Pico and the antenna track where it leaves the BNC stay at 0.8–1.0 mm.
- The title is СПУТНИК-1 in osifont italic, an ISO 3098 drafting face that matches the GOST lettering on the original drawing.

The enlarged pads touch the silkscreen outlines of their footprints, which gives the 138 `silk_over_copper` warnings; the board house clips silkscreen off the pads.
Because every enlarged footprint differs from its library copy, the project sets the `lib_footprint_mismatch` check to ignore.
The font is not embedded in the board file: KiCad needs `osifont` installed (Debian package `fonts-osifont`) to show the title as intended.

## Coils

Both tank coils are wound with 1 mm wire at 16 mm mean diameter.
The values come from Wheeler's formula, so expect to trim the turn spacing with a dip meter.

| Coil | Turns | Winding length | Pitch | Pins |
|---|---|---|---|---|
| L4 | 10 | 18 mm | 1.8 mm | Ends 1 and 5, center tap 3, grid taps 2 and 4 |
| L6 | 12 | 20 mm | 1.67 mm | Ends 1 and 5, center tap 3, link on 2 (BNC) and 4 (GND) |

The grid taps on L4 sit two turns either side of the center tap; move them to adjust drive.
The link on L6 is two turns of insulated wire over the center of the coil; adjust its turns and position for loading into 50 Ω.

### Printed formers

`formers/` holds a grooved former for each coil.
The groove sets the pitch and puts the wire center at 16 mm diameter.
One side of the former is flat and faces the board.
The wire crosses the flat in free air, so the ends and taps can be soldered there without touching the plastic.
A small notch on the flat marks the center-tap turn, and a 1.4 mm hole at each end of the winding anchors the wire.

`coil_former.scad` defaults to L4.
To regenerate the files:

```sh
openscad -o formers/L4_former.stl formers/coil_former.scad
openscad -D turns=12 -D 'pitch=20/12' -o formers/L6_former.stl formers/coil_former.scad
```

The formers sit next to the tank circuit, so print them in a material that tolerates soldering heat nearby and has low RF loss.

## Bring-up

1. Set the filament supply before connecting the tubes. Measure each filament and pad with series resistance until it matches the data-sheet voltage; directly heated filaments burn out easily.
2. Program the Pico to set Si5351 CLK0 to the transmit frequency.
3. Peak C25 for maximum drive at the VL1 grid.
4. Peak C9 for resonance of the L4 tank.
5. Tune C20 and adjust the L6 link for output into a 50 Ω dummy load.
6. Select C8 on test.
7. Fit a 25 MHz low-pass filter between XW1 and the antenna before transmitting.

## Safety

The board carries 130 V DC, which is dangerous.
Bypass capacitors can stay charged after power-off; discharge them before touching the board.

## Working with the files

The project was made with KiCad 9.0.
The schematic and board embed their symbols and footprints, so they open on their own.
The library tables point at `../sputnik.kicad_sym` and `../sputnik.pretty`, which live in the parent Sputnik project and not in this repository.
KiCad reports those libraries as missing when this folder is cloned alone, and updating a symbol or footprint from its library needs the parent project.

To re-run the checks and refresh the exports:

```sh
kicad-cli sch erc sputnik-12m.kicad_sch
kicad-cli pcb drc sputnik-12m.kicad_pcb
kicad-cli sch export pdf -o docs/schematic.pdf sputnik-12m.kicad_sch
kicad-cli pcb render --side top --width 1600 --height 1100 -o docs/board-top.png sputnik-12m.kicad_pcb
kicad-cli pcb render --side bottom --width 1600 --height 1100 -o docs/board-bottom.png sputnik-12m.kicad_pcb
```

The schematic and board were generated by scripts in the parent project's `tools/` directory, with this variant's values defined in `tools/variants.py`.
The board style (pad sizes, ground bus, router track classes) is set in the parent's `tools/retro_board.py`; after routing, `tools/retro_fit.py` in this folder rounds the corners and widens each track as far as the 0.6 mm clearance rule allows.
Regenerating from those scripts overwrites edits made in the KiCad GUI.

## Related projects

These live alongside this folder in the parent Sputnik project.

- **Power supply (`psu/`):** makes +130 V, +90 V, +10 V, the filament rail and +5 V from 12–14 V DC, and includes the keyed +90 V stage this board lacks. Its J2 mates with J1 here pin for pin, its J3 takes the key signal from J4, and its J4 supplies J2.
- **6 m variant (`ham-6m/`):** the same circuit with values for 50.070 MHz. Its board is a copy of this one, made by `tools/make_variant_pcb.py 6m`, and still has the earlier poured layout until that is run again.
- **Original (`sputnik.kicad_pro`):** the crystal-controlled circuit as drawn.

---
