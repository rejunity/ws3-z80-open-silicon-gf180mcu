# Can a pad switch twice?

A CMOS replica of an NMOS processor can be right cycle by cycle and still upset a board, because
its pins are faster and stronger than the original's. The known case is the 6510 in a Commodore 64:
R/W is told to go low on the same clock edge on which AEC turns its driver off. The NMOS part is
too slow for the dip to reach a TTL level before the pin is let go; a replica with larger drivers
takes the line to 0 V first, and the board sees a write that never was.

This directory asks the same of this chip on the machines it will be plugged into: can a pin, or
the board's logic behind it, switch twice where it should switch once, or move when it should hold?
What it found is in [`docs/circuits/README.md`](../docs/circuits/README.md), which `run.py` writes.

For each scenario `run.py` leaves in `docs/circuits/`: its verdicts and figures (`results.json`), its
circuit drawn (`<name>.circuit.svg`, from `circuits.py` with `draw.py`'s symbols; a dot on every node
that is plotted, in its trace's colour), its waveforms as a figure of the three corners
(`<name>.svg`) and as numbers (`<name>.json`: the same windows, thinned to what a plot shows), which
the [site](https://rejunity.github.io/z80-from-schematics/#boards) draws as one plot with a switch
for the corner and for the case.

## The checks

| | Asks | On | Run by |
|---|---|---|---|
| `cones.py` | Can a pad's data, enable or input-enable pin change twice after one clock edge? Each must be one XOR of a rising-edge and a falling-edge flip-flop (one input moves per edge), or tied. | the final netlist | CI's chip job, `make circuits-cones` |
| `arrivals.py` | Which is first at each pad after a clock edge, its data or its enable, and by how much? All 32 bus pads, 9 corners. Kept in `arrivals.json`, which the board runs take their timing from. | the latest LibreLane run, OpenSTA | CI's chip job, `make circuits-arrivals` |
| `census.py` | Whenever a pad group's enable changes: does its data change on that edge (the 6510's case)? And which control pins change together on one edge? Kept in `census.json`. | the RTL, RZ80's pin sweep (BUSREQ, RESET, WAIT, INT, NMI at every half T-state, and random mixes) | `circuits.yml`, `make circuits-rtl` |
| `nmi_window.py` | When does a second edge on NMI make a second NMI? After the chip leaves HALT (the ZX81 couples HALT into NMI): never within the response. After NMI is let go and dips again (the Spectrum's pull-up): whenever a clock edge lies between. | the RTL | `circuits.yml`, `make circuits-rtl` |
| `run.py` | The pads on the machines' circuits: does a watched node switch more often than it should, or leave its level when it should hold? | the PDK's pad netlists in ngspice, three corners | `circuits.yml`, `make circuits` |

`run.py` gives each watched node a verdict, with TTL's levels (low under 0.8 V, high over 2.0 V):
**clean**; **runt**, a node that should hold enters the band between and comes back; **double**, a
node switches more often than it should. A scenario declares the verdict it is known to have
(`expect=` in `scenarios.py`); a run fails when the worst verdict over tt, ss and ff is another, and
`--check` fails when any verdict or figure has moved from `docs/circuits/results.json`.

## The scenarios

The chip's side of every scenario is the pad itself at transistor level (`gf180mcu_fd_io__bi_t`
set as on the chip: weakest drive, slow slew; `in_c`, `in_s`), driven on its core side at the
times `arrivals.json` gives for that pad and corner. The board's side is read from the machine's
schematic; what is quoted from the drawing and what is assumed is in each scenario's `source`.

| Machine | Scenario | The circuit | Read from |
|---|---|---|---|
| chip | `chip_data_release` | a data pad let go as its image changes (the one place where enable and data move together) | - |
| chip | `chip_address_takeup` | an address pad taken up with a new address | - |
| chip | `chip_strobe_grant` | MREQ IORQ RD WR let go and taken up in a bus grant | - |
| chip | `chip_clock_slow_edge` | the CLK pad's Schmitt trigger on slow, noisy edges | - |
| chip | `chip_ground_bounce` | 8 or 16 pads switching through the die's three ground pads, on leads of their own (5 nH) or joined into one socket pin (15 nH): a pad holding low, one holding high, the CLK pad and a plain input pad beside them. Extra edges with 16 pads, and through 15 nH an extra core clock at the fast corner | - |
| chip | `chip_neighbour_pins` | an input on a 10 or 1 kohm pull-up between two outputs that fall together, coupled by 3 or 8 pF and their leads | - |
| chip | `chip_same_edge_order` | a rising and a falling pad from one clock edge: which is first at a TTL input | - |
| ZX80 | `zx80_clock` | clock from two 74LS05 open-collector outputs on R20 330 Ω | Sinclair ZX80 circuit diagram |
| ZX80 | `zx80_reset` | RESET on a bare 220 kΩ and 1 µF | Sinclair ZX80 circuit diagram |
| ZX80 | `zx80_load_pulse` | the video shift register's load pulse (C11, R25) against MREQ rising as a fetch ends: a dip at the fast corner with fast TTL; 150 Ω in series or a diode and 1 kΩ in MREQ hold it back by 1 to 2 ns only; an NMOS Z80 is 38 to 66 ns clear | Sinclair ZX80 circuit diagram; gate delays are assumptions |
| ZX81 | `zx81_clock` | TR2 clock stage (R5, R6, C7) | Sinclair drawing SRC 049 |
| ZX81 | `zx81_halt_nmi_wait` | HALT through R1, C1 and TR1 onto NMI and WAIT | Sinclair drawing SRC 049 |
| ZX Spectrum issues 2 (modified), 3 | `spectrum_clock` | TR3 clock stage with the ULA holding the clock | service manual |
| ZX Spectrum issue 2 | `spectrum2_clock` | the clock stage as issue 2 was built: R24 3k3 with D14 across it, no pull-up | service manual, issue 2 drawing |
| ZX Spectrum issue 2 | `spectrum2_rfsh_ras` | RFSH with C54 joined to the lower RAM's RAS by R57 | service manual, issue 2 drawing; the ULA's RAS output is a guess |
| ZX Spectrum issues 2, 3, 128K | `spectrum_data_bus` | data bus behind R1-R8 against the video RAM | service manuals |
| ZX Spectrum issues 2, 3, 128K | `spectrum_iorq_gate` | IORQ to the ULA through R27 with TR6 from A0; issue 2's diode in TR6's place | service manuals |
| ZX Spectrum issues 2, 3 | `spectrum_upper_ram` | upper RAM's RAS, address select and CAS from MREQ, RD, WR and A15 (IC23, IC24, R70 / C64, R71 / C63) | service manual, Fig. 1.2 |
| ZX Spectrum 128K | `spectrum128_upper_ram` | the same from the ZX8401: RAS through two 74LS04, a delayed MREQ on R88 / R89 / C103, CAS on C105 | I. Worsley's redraw; inside the ZX8401 a third party's reconstruction |
| ZX Spectrum issues 2, 3, 128K, +2A | `spectrum_nmi_release` | NMI let go on its 10k pull-up as MREQ falls on a neighbouring track, with the chip and with an NMOS Z80 | service manuals; the coupling is a guess |
| ZX Spectrum 128K | `spectrum128_ay` | sound chip's BDIR from RD through R124 and D27 | I. Worsley's redraw (rev 2.0), service manual text |
| ZX Spectrum +2A | `plus2a_clock` | clock from the gate array through R45 | Amstrad service manual, Z70830 |
| ZX Spectrum +2A | `plus2a_int_wait` | INT and WAIT pulled low by the gate array through D3 and D4 | Amstrad service manual, Z70830 |
| ZX Spectrum +2A | `plus2a_printer_latch` | printer latch IC14 clocked by the gate array at the end of an I/O write | Amstrad service manual, Z70830; the strobe's timing is assumed |
| MSX | `msx_inta_decode` | I/O decoder U22 from IORQ and buffered M1 | Philips VG8020 service manual |
| Amstrad CPC464 | `cpc464_expansion_line` | IORQ down the unbuffered expansion connector | Amstrad service manual (1985) |
| Amstrad CPC464 | `cpc464_printer_latch` | printer latch IC106 clocked two gates after the end of an I/O write | Amstrad service manual (1985) |
| TRS-80 Model I | `trs80_halt_nmi` | HALT through Z53 and Z37 into the chip's own NMI | Technical Reference Handbook, sheet 1 |
| TRS-80 Model I | `trs80_port_ff_latch` | port FF latch Z59 clocked three gates after the end of an I/O write | Technical Reference Handbook, sheets 1 and 2 |
| Luxor ABC 80 | `abc80_clock` | clock from F6 (7474) with R8 330 ohm, which also clocks the PIO | Luxor service manual, circuit diagram |
| Luxor ABC 80 | `abc80_ram_strobes` | RAS, the address select flip-flop and the delayed CAS of the 16K RAM, for an opcode from RAM and from ROM | Luxor service manual; the decoder PROM is taken as settled |
| Luxor ABC 80 | `abc80_nmi` | the 50 Hz tick: V-sync through R14, C44 and a 74LS132 onto NMI | Luxor service manual |
| Luxor ABC 80 | `abc80_sound_latch` | sound latch G7 clocked by the 8205's OUT 6 at the end of an I/O write | Luxor service manual; the decoder's enables not followed pin by pin |
| Santaka-002 | `santaka_clock` | clock from an open-collector PLA output on pull-up R18, tried as 330 ohm and 1 kohm | factory drawing ЦЮ5.195.048; no values or part types printed |
| Santaka-002 | `santaka_reset` | RESET on a bare resistor and capacitor, into the Schmitt pad | factory drawing; values not printed; the noise is an assumption |
| Santaka-002 | `santaka_port_fe` | border and sound latch D66 clocked by WR after two gates at the end of a write to port FE | factory drawing; part types told from pinouts |
| Sam Coupé | `sam_clock` | 6 MHz straight from the ASIC | MGT drawing 100889 rev. C; the ASIC's output is a model |
| Sam Coupé | `sam_reset` | RESET on a bare 10 kohm and 47 uF | MGT drawing; the noise is an assumption |
| Sam Coupé | `sam_sound_write` | SAA1099 and disk drives written by the CPU's own WR | MGT drawing; the hold asked is an assumption |
| MSX (Yamaha YIS-503) | `yis503_clock` | clock from a 75451 with 82 ohm up and 68 ohm in series, with and without the 270 pF filter | CX5M / YIS-503F service manual and Technical Summary; the 75451 is a model |
| MSX (Yamaha YIS-503) | `yis503_m1_wait` | the opcode fetch's wait state from the YM5214's two flip-flops, WAIT on 680 ohm | Yamaha Technical Summary Fig. 2-4-14 |
| MSX (Yamaha YIS-503) | `yis503_printer_latch` | printer latch 7A clocked through a 74LS367 and two 74LS32 at the end of an I/O write | service manual |
| MSX (Casio MX-10) | `mx10_clock` | clock straight from the TMS9118 with only 100 kohm to +5 V | schematic redrawn from a board (D. Padilla); the output is a model |
| MSX (Casio MX-10) | `mx10_wait` | the wait state, WAIT on 2 kohm and through a 74LS08 | redrawn schematic; the wait generator is Yamaha's, an assumption |
| MSX2 (Philips NMS 8245) | `nms8245_clock` | clock from the S-3527 through two 47 ohm resistors | Philips service manual; the S-3527's output is a model |
| MSX2 (Philips NMS 8245) | `nms8245_fdc_write` | WD2793 written by the CPU's own WR | Philips service manual; the 70 ns hold is the FD179X's |
| MSX2 (Panasonic FS-A1) | `fsa1_clock` | clock from a 74LS367 with 270 ohm up and 100 pF down | schematic redrawn from a board (BABAX) |
| MSX2 (Panasonic FS-A1) | `fsa1_wait` | the wait state, WAIT on 1.5 kohm | redrawn schematic; the wait generator is Yamaha's, an assumption |
| MSX2 (Sony HB-F1XD) | `hbf1xd_clock` | clock straight from the V9938 on 680 ohm | Sony service manual; the V9938's output is a model |
| MSX2 (Sony HB-F1XD) | `hbf1xd_wait` | the wait state, WAIT on 4.7 kohm, with the chip and with an NMOS Z80 | Sony service manual; the wait generator is Yamaha's, an assumption |
| Sharp MZ-80K | `mz80k_clock` | clock from a 74LS244 with R43 330 ohm at 2 MHz | Sharp service manual |
| Sharp MZ-80K | `mz80k_ram_strobes` | RAS of three RAM banks, the multiplexer flip-flop and CAS through an opcode fetch, every strobe through IC35 | Sharp service manual; gate delays are typicals |
| Sharp MZ-80K | `mz80k_vram_write` | the end of a video RAM write: write enable against the address multiplexers | Sharp service manual; gate delays are typicals |
| Sega Master System | `sms_clock` | clock straight from the 315-5124 video chip | Sega service manual, PAL board 171-5534; the output is a model |
| Sega Master System | `sms_reset` | RESET on a bare 100 kohm and 10 uF | Sega service manual; the noise is an assumption |
| Sega Master System | `sms_ram_refresh` | RFSH straight to the uPD4168's refresh pin against MREQ, with and without C125 | Sega service manual; the custom chips' delays are not published |
| Pentagon 128K | `pentagon_clock` | clock from a 74ALS04 with only 10 kohm to +5 V | SKS schematic album, 1994; no factory drawing exists |
| Pentagon 128K | `pentagon_reset` | RESET on a bare 10 kohm and 10 uF | SKS album; the noise is an assumption |
| Pentagon 128K | `pentagon_dos_latch` | the TR-DOS latch's preset from M1, MREQ and A14 / A15 as an opcode fetch ends | SKS album; 74ALS delays are typicals |
| Pentagon 128K | `pentagon_ay_strobes` | the sound chip's BDIR and BC1 from IORQ, WR and M1 by 74ALS gates, with no RD in them | SKS album, addition 1; 74ALS delays are typicals |
| Spectravideo SV-328 | `sv328_clock` | clock from a 7406 with R1 220 ohm | Spectravideo circuit diagrams v. 1.5 (Mk I board); the 7406 is a model |
| Spectravideo SV-328 | `sv328_m1_wait` | the opcode fetch's wait state from IC19, clocked ahead of the CPU, straight onto WAIT | Spectravideo circuit diagrams |
| Spectravideo SV-328 | `sv328_vdp_write` | the video chip's CSW made from IORQ alone, four gates after it | Spectravideo circuit diagrams; one gate is lettered twice; the 30 ns hold is an assumption |
| ColecoVision | `coleco_clock` | clock from a 74LS74 with the PNP pull-up Q2 and R60 47 ohm | schematic redrawn from a board (ChildOfCV), Coleco's parts list; Q2's type is an assumption |
| ColecoVision | `coleco_wait` | the wait state from a flip-flop that toggles on the clock's falling edges, through a 74LS05 onto 2.7 kohm | redrawn schematic, Coleco's scope pictures; delays are typicals |
| ColecoVision | `coleco_io_decoder` | I/O decoder U6 with WR on a select input: the video chip's CSR as a write begins and ends | redrawn schematic |
| BBC Micro (Acorn Z80 Second Processor) | `bbcz80_clock` | 6 MHz from a 74S04 with a 2N3906 pull-up, no series resistor | Acorn drawing A1/0109,000/C; the 74S outputs are models |
| BBC Micro (Acorn Z80 Second Processor) | `bbcz80_rom_wait` | the boot ROM's wait state through a 74LS74, a 74LS00 and two 74LS132 in half a clock | Acorn drawing |
| BBC Micro (Acorn Z80 Second Processor) | `bbcz80_rom_latch` | the ROM paging latch's clear from M1, MREQ and A15 as an opcode fetch ends | Acorn drawing; the I register's value is not checked |
| Heathkit H89 | `h89_clock` | clock from a 7492 with R503 330 ohm, shared with four flip-flops and the card connectors | Zenith Z-89/90 schematic, part 3 of 3, 1981 |
| Heathkit H89 | `h89_nmi_decoder` | NMI from the I/O decoder PROM, enabled by IORQ low and M1 high, as an interrupt acknowledge ends | Zenith schematic; the PROM's contents and type are not on it |
| Heathkit H89 | `h89_write_enable` | the RAM's write enable from a PROM that sees RD and MREQ but not WR, as a read begins and ends | Zenith schematic; the PROM's delays are assumptions |
| Heathkit H89 | `h89_gp_latch` | the general purpose port's latch clocked by WR through a buffer and a 74LS32 | Zenith schematic |
| Pac-Man, Galaxian | `arcade_clock` | clock from a 3-state buffer with 220 ohm to +5 V | Midway manuals, Dec. 1980 and Feb. 1980 |
| Pac-Man | `pacman_int_ack` | the vector latch's clock from IORQ and M1 as an interrupt acknowledge ends | Midway's TTL substitute board for the custom chip 6D |
| Pac-Man | `pacman_vector_latch` | the vector latch clocked by the end of an OUT | Midway's substitute board |
| Galaxian | `galaxian_write_enable` | a video RAM write that must wait: WEN against WR at the write decoder, with the chip and with an NMOS Z80 | Midway manual, Feb. 1980; delays are datasheet typicals and extremes |
| Galaxian | `galaxian_latch_write` | control latch 9N closed by WR through a buffer and a decoder | Midway manual, Feb. 1980 |
| NEC PC-8801 | `pc8801_dma_handover` | MREQ handed to the 8257 and back | the trace in "PC-8801 N88-BASIC" (Shuwa); not NEC's drawing |
| Sharp X1 | `x1_dram_strobes` | RAS from MREQ, CAS flip-flops' preset from MREQ and RFSH | CZ-800C schematic, sheet 1 |
| Commodore 128 | `c128_bus_handover` | address bus between Z80 and 8502 through BUSAK; WR into U31's latch | schematic 310378 rev 7A |
| Z-80 SoftCard | `softcard_bus_enable` | the card's bus enable from RFSH and BUSAK | rev E schematic |

Where a scenario has a choice of two things (this chip or an NMOS Z80; a weak or a strong ULA), its
cases are named by both, "this chip, 2 pF", and the site offers each choice by itself.

A scenario whose circuit the chip does not pass also runs it with fixes to try, and with every
set of them, each a case named "this chip + 150 Ω in series + ...":

- "Schmitt pad": a Schmitt pad where the chip has a plain input pad (a change to the chip, for a later one);
- "150 Ω in series" with the output pin: slower edges, less current;
- "diode and 1 kΩ": 1 kΩ in series with the output pin and a Schottky diode (BAT85) across it, cathode to the pin: the
  pin pulls low through the diode and high through the 1 kΩ only, as weakly as an NMOS Z80's pin;
- "2.2 kΩ pull-up": on the NMI line, 2.2 kΩ to +5 V in place of 10 kΩ.

The middle two are parts an adapter under the chip could carry (`bench.Deck.adapter`). They are
tried only on the circuits that fail: what they do to the circuits that pass is not simulated. The
figure "fixes that leave it clean" names the smallest sets that do.

Each case of a plot carries a verdict of its own in `<scenario>.json`, which the site marks the
case's button with. An NMOS Z80's case is judged as the chip's is, but does not count in the
scenario's verdict: that one is about the chip.

A case that is not clean also carries where in its plot it goes wrong (`marks`: from and to, in the
plot's nanoseconds, and the signal), which the site shades. `watch()` flags these itself: for a
node that should hold its level, the stretches in which it is off it; for one that switches too
often, its shortest pulses, taken to be the ones too many. A check that is a level at the moment
something looks at it, or a hold time, is written with `timed()` and names its own stretch.

A circuit that several boards share is one scenario, listed under each of them (`scenario()` takes
the boards; `ABOUT` says which build of a board was read). The Spectrum's boards differ on the
CPU's pins in few places: the clock stage, the upper RAM's strobes, issue 2's RFSH resistor, and
what Amstrad's gate array took inside itself on the +2A. Two boards were read and have no entry,
since nothing there is theirs alone: issue 6A is issue 3 with the 128K's upper RAM circuit, and the
grey +2 is a 128K with a 74HCU04 and 47 ohm in the clock (simulated once: clean).

Looked for and not simulated, for want of a drawing: the Casio PV-7 (only board photographs were
found, and its circuit is not the MX-10's), Torch's Z80 card for the BBC Micro, and the Texas
Instruments calculators. The early TI-81, TI-82, TI-83 and TI-83 Plus have a Z80 of their own (a
Toshiba T84C00 or a Zilog Z84C00 beside a gate array) but no published schematic; in the TI-85, the
TI-86, the later TI-82 and TI-83 and every TI-84 Plus the Z80 is inside an ASIC, and there is no
socket for this chip. Where a drawing is not the maker's (ColecoVision, Pentagon 128K, Casio MX-10)
the scenario's source says so.

A reconstruction of the two calculator boards from photographs was tried and gave no circuit to
simulate. On the TI-82 (T84C00AM-8 beside a TC14L010AF gate array; the same chips are in the late
TI-81 and the TI-83 of 1996) the best photographs found, TI-Planet's at about 15 pixels to a CPU
lead, show the CPU's control pins leaving as two bundles of traces straight to the gate array, with
no resistor, capacitor, gate or flip-flop on the way: which trace is which pin cannot be told, and
RESET, NMI, WAIT and BUSRQ were not followed to their ends. The clock comes from the gate array,
whose oscillator is R4 2.2 kohm and C7, 27 pF by the overclockers' account, at about 6 MHz. Of the
first TI-83 Plus (Z84C0008FEC beside TI's ASIC 9815455) only small photographs exist; nothing sits
in the gap between its two chips either, but no trace could be read. What a faster pad could upset
on these boards is inside the gate array, and what that does is known only by its ports.

How each was chosen: for every machine the Z80's pins were followed on the schematic to whatever
they reach without a buffer, and to every input that acts on an edge or a level at once (a
flip-flop's clock, preset or clear, a latch, a decoder's enable, a strobe of an LSI part). The
scenario is the one where a faster or stronger pin, or two pins changing on one clock edge, could
make that input see something a slow NMOS pin would not.

## Models, and what they leave out

- **The pads** are the PDK's netlists with its ngspice models at tt 25 °C 5 V, ss 125 °C 4.5 V and
  ff -40 °C 5.5 V. The core behind them is not simulated: its timing is OpenSTA's (`arrivals.json`),
  and that no pad pin changes twice is `cones.py`'s.
- **The board's logic** is macromodels (`bench.py`): an LS-TTL input (Schottky diode to an 18 kohm
  pull-up, clamp, 3 pF, threshold 1.3 V), a gate as its logic function with a delay, a totem-pole
  output (35 ohm low; 120 ohm and 1.4 V under the supply high), open collector, NMOS LSI outputs,
  lossless lines. Delays are typical values; the 74LS132 is taken without its hysteresis. The
  board's diodes and transistors stay at 25 °C at every corner.
- **Parasitics.** Every scenario runs twice: as its schematic draws it, and with what stands between
  the die and the board (`bench.WIRING`). Behind every pad of the chip: 15 nH and 2 pF for its lead
  (a bond wire, the trace of an adapter to the DIP-40 footprint, a pin in its socket; a moulded
  DIP-40's own leads are 4 nH in the middle of a side to 18 nH at its ends), then 60 nH for 6 cm of
  track on a two-layer board with no ground plane (10 nH/cm), each inductance with 1 kohm across it
  for the losses that give a board's ringing a Q of 10 to 30. The scenario's own capacitances sit at
  the far end. These are estimates of a typical board, not measurements of any: no board's layout
  was read. The second run's verdicts are the last column of `docs/circuits/README.md`, and each
  plot on the site switches between the two. A scenario declares the second run's verdict with
  `wired=` where it is not the first's.
  Two scenarios are about parasitics alone and bring their own. `chip_ground_bounce`: the die's
  ground and supply each behind 5 nH (its three ground pads and three supply pads on a 15 nH lead
  each) or 15 nH (those joined on an adapter into a 40-pin socket's one ground pin and one supply
  pin), 200 pF between them on the die (a guess: the layout's was not extracted), 8 or 16 pads
  switching together, and beside them a pad holding low, one holding high, the CLK pad and a
  plain input pad. `chip_neighbour_pins`: an input on a
  pull-up between two outputs that fall together, coupled to each by 3 pF and a factor of 0.3
  (6 cm side by side) or 8 pF and 0.4 (15 cm).
  Rails that move need two things of the pad models (`bench.py`): the PDK's rail capacitors, which
  are C(V) expressions ngspice cannot start a transient on once their voltage is free, become
  plain capacitors of their value in inversion; and every pin carries the clamp from 30 mV outside
  each rail that the slow corner always has.
  The same clamp is the last resort of any run at the typical and fast corners that ngspice cannot
  finish without it: behind a lead's inductance some pins ring further outside the rails than the
  pad models follow. `run.py` names those runs when it ends; in them the ringing outside the rails
  is cut short, between the rails it is the pads' own.
- **The NMOS Z80** that some scenarios compare against is a reference driver, not a characterised
  part: twice the datasheet's guaranteed drive (2.0 mA at 0.4 V, 0.25 mA at 2.4 V) with a
  source-follower pull-up. No typical output curves are published, and real parts are stronger:
  on the Spectrum 128 the reference cannot hold RD at a TTL high against R124 and D27, which every
  NMOS Z80 in a working machine does. Where a scenario compares, the true difference is smaller.
  Where the circuit is a race against a clock edge (`zx80_load_pulse`, `galaxian_write_enable`,
  `hbf1xd_wait`), its strobes move at half the latest time the Z80A's datasheet gives (MREQ 42 ns,
  WR 40 ns, M1 50 ns after the edge); the datasheet gives no earliest, so that is an assumption.
  Its WAIT input is read twice. As the datasheet asks: at 2.0 V 70 ns before the falling clock
  edge; short of that the case is amber, "tight timing", because a real part needs less, by how
  much is not published. And as a typical part is taken to behave: switching at 1.4 V, read at the
  edge; not there by then is a second wait state, red.
  Its NMI input (`spectrum_nmi_release`) is the die's own circuit, from the switch-level netlist
  that perfectz80 simulates: two inverters, a stage that passes a low only once it has lasted, two
  latches that take NMI by its edge. The netlist has no device sizes, so those are assumed (a
  depletion-load process of the time, a 1.4 V threshold): it takes a clean edge after 45 ns and
  catches a low pulse from 30 ns, against the datasheet's 80 ns.
- **Unknown parts.** The Ferranti ULAs' output strengths are not published: both ZX81 and Spectrum
  scenarios run with a weak and a strong guess, and `spectrum2_rfsh_ras`, whose verdict hangs on
  what the ULA's RAS output can sink, with 12 and 30 mA. The ZX8401's inside is a third party's
  reconstruction with 10 ns taken for each gate. The +2A's gate array is an output resistance and
  a delay: its strobe to the printer latch is assumed to end with the write. The 8502's and 8257's outputs, the 4116's, the Spectrum 128's PAL delay
  (25 ns) and the AY's input are estimates. Cable and bus capacitances are
  estimates. Each is named in the scenario's `source`.
- **Schematics.** The PC-8801's is a third-party trace with duplicate part numbers, read in part;
  the Spectrum 128's is a redraw, and whether its C103 is fitted is not established (both are
  run); the X1's has junctions that could not be resolved. The MSX is one
  model of many.
- **At the slow corner** ngspice stops as soon as a pad's pin is taken about 90 mV outside its
  rails, so every pin there carries an ideal clamp from 30 mV outside each rail (`bench.py`).

Not covered:

- **Ground bounce and crosstalk inside a board's circuit.** Both are simulated for the chip by
  itself (`chip_ground_bounce`, `chip_neighbour_pins`), and NMI beside MREQ on the Spectrum
  (`spectrum_nmi_release`, where the coupling is a guess). No board scenario has the rest of the
  bus switching beside the pins it watches, or its tracks coupled to their neighbours: the layouts
  were not read.
- **Inputs sampled as they change** (WAIT, INT, BUSRQ, the data bus): that is a question of
  the core's flip-flops, not of the pads. NMI is the exception, and is covered: the chip takes it
  by its edge in a flip-flop clocked by the pad (`spectrum_nmi_release`, `nmi_window.py`).
- **Circuits not simulated**, though read: the Spectrum issue 2's 74LS00 on boards with the 5C102
  ULA, the 128K's clock stage (C129), the CPC464's
  gate array and its 6845 (whose R/W is an address line), the TRS-80's RAM sequencer, the MSX's RAS / CAS gates and wait generator, the PC-8801's RAS / CAS
  flip-flops and wait logic, the X1turbo's Z80 DMA, the SoftCard's R/W flip-flop on WR.
- **Drive strength as such.** The pads source far more current at a TTL high than an NMOS Z80
  (`spice/pads/`). Where a board puts a resistor between a pin and something that pulls the other
  way, levels shift: `spectrum_data_bus` and `spectrum128_ay` give two cases. This directory does
  not survey them.

## Running it

```
make circuits-cones      # after the flow: final/nl/chip_top.nl.v
make circuits-arrivals   # after the flow: the latest run, OpenSTA
make circuits-rtl        # iverilog; about 12 minutes on 8 cores
make circuits            # the PDK and ngspice (pinned, nix); close to four hours on 8 cores
make circuits-results    # ... and write docs/circuits/ anew
```

A single scenario: `python3 circuits/run.py --only zx81_halt --corners tt --out build/circuits`;
`--text` rewrites `docs/circuits/` from the text of `scenarios.py` without simulating;
`--keep DIR` leaves the decks, logs and waveforms in DIR; `--ideal` leaves the pass with parasitics
out, which halves the time. The whole set is some 1,650 simulations of about a minute each, and
`run.py` prints a line as each circuit and corner finishes. After a change to the chip that moves
`arrivals.json`, run `make circuits-results` and read the differences.

To add a machine: follow its Z80's pins on the schematic, write the circuit as a function in
`scenarios.py` (the others are ten to forty lines each), say in `source` what is from the drawing
and what is assumed, and declare the verdict it should have. Have it return, besides its figures,
the windows to plot (`view()`: a label, a window, the traces by name). Give it its line in `NOTES`
(a name for its tab, the question, the answer), its drawing in `circuits.py` with the same trace
names as its probes, and its schematic's link in `SCHEMATICS`: the results page and the
[site](https://rejunity.github.io/z80-from-schematics/#boards) are written from those. A scenario
that tries a remedy for another's finding says so in `WHATIF`, and is not counted as an issue.
