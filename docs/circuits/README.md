# Can a pad switch twice?

What `circuits/` found, as `circuits/run.py` wrote it (do not edit: `make circuits-results`). What the scenarios are,
how the boards were read from their schematics and what the models leave out: [`circuits/README.md`](../../circuits/README.md).

ngspice 45, PDK `354ca965b3ea`; corners tt 25 °C 5 V, ss 125 °C 4.5 V, ff -40 °C 5.5 V.

Each scenario runs twice: as its schematic draws it, and with what a pin's lead and track add (`bench.WIRING`:
the last column, tt / ss / ff).

| Machine | Scenario | tt | ss | ff | Expected | With parasitics |
|---|---|---|---|---|---|---|
| chip | [data pad let go while its image changes](#chip_data_release) | clean | clean | clean | clean | runt / clean / runt |
| chip | [address pad taken up with a new address](#chip_address_takeup) | clean | clean | clean | clean | clean / clean / clean |
| chip | [MREQ IORQ RD WR let go and taken up in a bus grant](#chip_strobe_grant) | clean | clean | clean | clean | clean / clean / clean |
| chip | [BUSAK falling against the bus pads letting go](#chip_busak_release) | clean | clean | clean | clean | clean / clean / clean |
| chip | [CLK pad on slow and noisy edges](#chip_clock_slow_edge) | clean | clean | clean | clean | clean / clean / clean |
| chip | [two pins changing on one clock edge: which reaches a TTL input first](#chip_same_edge_order) | clean | clean | clean | clean | clean / clean / clean |
| chip | [ground bounce: the address pads switching through the die's ground pads](#chip_ground_bounce) | double | clean | double | double | - / - / - |
| chip | [crosstalk: an input resting on a pull-up beside two outputs that fall together](#chip_neighbour_pins) | clean | clean | clean | clean | - / - / - |
| ZX80 | [clock from two 74LS05 outputs on R20 330 ohm](#zx80_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX80 | [RESET on a bare 220 kohm and 1 uF](#zx80_reset) | clean | clean | clean | clean | clean / clean / clean |
| ZX80 | [the video shift register's load pulse against MREQ as an opcode fetch ends](#zx80_load_pulse) | clean | clean | runt | runt | clean / clean / runt |
| ZX81 | [clock stage TR2 into the CLK pad](#zx81_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX81 | [HALT through TR1 onto the NMI and WAIT pins](#zx81_halt_nmi_wait) | double | double | double | double | double / double / double |
| ZX Spectrum Issue 2 | [clock stage TR3 into the CLK pad, with the clock held](#spectrum_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 2 | [clock stage TR3 as issue 2 was built: a diode across R24](#spectrum2_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 2 | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 2 | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 2 | [upper RAM's RAS, address select and CAS through an opcode fetch](#spectrum_upper_ram) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 2 | [RFSH tied to the lower RAM's RAS through R57](#spectrum2_rfsh_ras) | runt | clean | runt | runt | runt / clean / runt |
| ZX Spectrum Issue 2 | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double | double / double / double |
| ZX Spectrum Issue 3 | [clock stage TR3 into the CLK pad, with the clock held](#spectrum_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 3 | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 3 | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 3 | [upper RAM's RAS, address select and CAS through an opcode fetch](#spectrum_upper_ram) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum Issue 3 | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double | double / double / double |
| ZX Spectrum 128K | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum 128K | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum 128K | [upper RAM's RAS and CAS from the ZX8401 through an opcode fetch](#spectrum128_upper_ram) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum 128K | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double | double / double / double |
| ZX Spectrum 128K | [sound chip's BDIR behind R124 and D27 at the end of a register read](#spectrum128_ay) | double | double | double | double | double / double / double |
| ZX Spectrum +2A | [clock from the gate array through R45 into the CLK pad](#plus2a_clock) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum +2A | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double | double / double / double |
| ZX Spectrum +2A | [INT and WAIT pulled low by the gate array through diodes](#plus2a_int_wait) | clean | clean | clean | clean | clean / clean / clean |
| ZX Spectrum +2A | [printer latch IC14 clocked by the gate array at the end of an I/O write](#plus2a_printer_latch) | clean | clean | clean | clean | clean / clean / clean |
| Santaka-002 (ZX Spectrum clone) | [clock from a PLA's open-collector output on its pull-up into the CLK pad](#santaka_clock) | clean | clean | clean | clean | clean / clean / clean |
| Santaka-002 (ZX Spectrum clone) | [RESET on a bare resistor and capacitor](#santaka_reset) | clean | clean | clean | clean | clean / clean / clean |
| Santaka-002 (ZX Spectrum clone) | [border and sound latch D66 clocked by the end of a write to port FE](#santaka_port_fe) | clean | clean | clean | clean | clean / clean / clean |
| Pentagon 128K | [clock from a 74ALS04 with only 10 kohm to +5 V into the CLK pad](#pentagon_clock) | clean | clean | clean | clean | clean / clean / clean |
| Pentagon 128K | [RESET on a bare 10 kohm and 10 uF](#pentagon_reset) | clean | clean | clean | clean | clean / clean / clean |
| Pentagon 128K | [the TR-DOS latch: set by M1, MREQ and the address as a fetch ends](#pentagon_dos_latch) | clean | clean | clean | clean | clean / clean / clean |
| Pentagon 128K | [the sound chip's BDIR and BC1: plain gates on IORQ, WR and M1](#pentagon_ay_strobes) | clean | clean | clean | clean | clean / clean / clean |
| Sam Coupé | [6 MHz straight from the ASIC into the CLK pad](#sam_clock) | clean | clean | clean | clean | clean / clean / clean |
| Sam Coupé | [RESET on a bare 10 kohm and 47 uF](#sam_reset) | clean | clean | clean | clean | clean / clean / clean |
| Sam Coupé | [sound chip and disk drives written by the CPU's own WR](#sam_sound_write) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Philips VG8020) | [I/O decoder U22 at the end of an interrupt acknowledge](#msx_inta_decode) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Yamaha YIS-503) | [clock from a 75451 with R31 82 ohm and R34 68 ohm into the CLK pad](#yis503_clock) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Yamaha YIS-503) | [the wait state of every opcode fetch: WAIT on R71 680 ohm](#yis503_m1_wait) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Yamaha YIS-503) | [printer latch 7A clocked by the end of an I/O write](#yis503_printer_latch) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Casio MX-10) | [clock straight from the video chip on 100 kohm into the CLK pad](#mx10_clock) | clean | clean | clean | clean | clean / clean / clean |
| MSX (Casio MX-10) | [the wait state of every opcode fetch: WAIT on 2 kohm, through a 74LS08](#mx10_wait) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Philips NMS 8245) | [clock from the S-3527 through R82 and R2 into the CLK pad](#nms8245_clock) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Philips NMS 8245) | [floppy controller U8 written by the CPU's own WR](#nms8245_fdc_write) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Panasonic FS-A1) | [clock from a 74LS367 with R18 270 ohm and C61 100 pF into the CLK pad](#fsa1_clock) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Panasonic FS-A1) | [the wait state of every opcode fetch: WAIT on R29 1.5 kohm](#fsa1_wait) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Sony HB-F1XD) | [clock straight from the V9938 on R59 680 ohm into the CLK pad](#hbf1xd_clock) | clean | clean | clean | clean | clean / clean / clean |
| MSX2 (Sony HB-F1XD) | [the wait state of every opcode fetch: WAIT on 4.7 kohm](#hbf1xd_wait) | clean | clean | clean | clean | clean / double / clean |
| Spectravideo SV-328 | [clock from a 7406 with R1 220 ohm into the CLK pad](#sv328_clock) | clean | clean | clean | clean | clean / clean / clean |
| Spectravideo SV-328 | [the wait state of every opcode fetch: IC19 straight onto WAIT](#sv328_m1_wait) | clean | clean | clean | clean | clean / clean / clean |
| Spectravideo SV-328 | [the video chip's write strobe: made from IORQ alone, four gates late](#sv328_vdp_write) | clean | clean | clean | clean | clean / clean / clean |
| Amstrad CPC464 | [IORQ down the unbuffered expansion connector](#cpc464_expansion_line) | clean | clean | clean | clean | clean / clean / clean |
| Amstrad CPC464 | [printer latch IC106 clocked by the end of an I/O write](#cpc464_printer_latch) | clean | clean | clean | clean | clean / clean / clean |
| TRS-80 Model I | [HALT back into the chip's own NMI](#trs80_halt_nmi) | clean | clean | clean | clean | clean / clean / clean |
| TRS-80 Model I | [port FF latch Z59 clocked by the end of an I/O write](#trs80_port_ff_latch) | clean | clean | clean | clean | clean / clean / clean |
| Heathkit H89 | [clock from a 7492 with R503 330 ohm into the CLK pad](#h89_clock) | clean | clean | clean | clean | clean / clean / clean |
| Heathkit H89 | [NMI from the I/O decoder PROM as an interrupt acknowledge ends](#h89_nmi_decoder) | clean | clean | clean | clean | clean / clean / clean |
| Heathkit H89 | [the RAM's write enable from a PROM that sees RD but not WR](#h89_write_enable) | clean | clean | clean | clean | clean / clean / clean |
| Heathkit H89 | [the general purpose port's latch clocked by the end of an OUT](#h89_gp_latch) | clean | clean | clean | clean | clean / clean / clean |
| Luxor ABC 80 | [clock from a 7474 with R8 330 ohm into the CLK pad](#abc80_clock) | clean | clean | clean | clean | clean / clean / clean |
| Luxor ABC 80 | [RAS, address select and CAS of the 16K RAM through an opcode fetch](#abc80_ram_strobes) | clean | clean | clean | clean | clean / clean / clean |
| Luxor ABC 80 | [NMI from the vertical sync through R14, C44 and a 74LS132](#abc80_nmi) | clean | clean | clean | clean | clean / clean / clean |
| Luxor ABC 80 | [sound latch G7 clocked by the end of an I/O write](#abc80_sound_latch) | clean | clean | clean | clean | clean / clean / clean |
| Sharp MZ-80K | [clock from a 74LS244 with R43 330 ohm into the CLK pad](#mz80k_clock) | clean | clean | clean | clean | clean / clean / clean |
| Sharp MZ-80K | [RAS of three RAM banks, the multiplexer flip-flop and CAS through an opcode fetch](#mz80k_ram_strobes) | clean | clean | clean | clean | clean / clean / clean |
| Sharp MZ-80K | [the end of a write to the video RAM: write enable against the address switch](#mz80k_vram_write) | clean | clean | clean | clean | clean / clean / clean |
| Sega Master System | [clock straight from the video chip into the CLK pad](#sms_clock) | clean | clean | clean | clean | clean / clean / clean |
| Sega Master System | [RESET on a bare 100 kohm and 10 uF](#sms_reset) | clean | clean | clean | clean | clean / clean / clean |
| Sega Master System | [RFSH straight to the work RAM's refresh pin, against MREQ](#sms_ram_refresh) | clean | clean | clean | clean | clean / clean / clean |
| ColecoVision | [clock from a 74LS74 with a PNP pull-up and R60 47 ohm into the CLK pad](#coleco_clock) | clean | clean | clean | clean | clean / clean / clean |
| ColecoVision | [the wait state of every opcode fetch: a flip-flop that toggles on the edge the CPU looks on](#coleco_wait) | clean | clean | clean | clean | clean / clean / clean |
| ColecoVision | [the I/O decoder with WR on a select input: a read strobe inside every write](#coleco_io_decoder) | clean | clean | clean | clean | clean / clean / clean |
| NEC PC-8801 | [MREQ handed to the 8257 and back](#pc8801_dma_handover) | clean | clean | clean | clean | clean / clean / clean |
| Sharp X1 | [RAS and the CAS flip-flops' preset through an opcode fetch](#x1_dram_strobes) | clean | clean | clean | clean | clean / clean / clean |
| Commodore 128 | [address bus between the Z80 and the 8502, and WR while the Z80 is off](#c128_bus_handover) | clean | clean | clean | clean | clean / clean / clean |
| Z-80 SoftCard (Apple II) | [the card's bus enable from RFSH and BUSAK](#softcard_bus_enable) | clean | clean | clean | clean | clean / clean / clean |
| BBC Micro (Acorn Z80 Second Processor) | [6 MHz from a 74S04 with a PNP pull-up straight into the CLK pad](#bbcz80_clock) | clean | clean | clean | clean | clean / clean / clean |
| BBC Micro (Acorn Z80 Second Processor) | [the wait state of every read from the boot ROM: four parts in half a clock](#bbcz80_rom_wait) | clean | clean | clean | clean | clean / clean / clean |
| BBC Micro (Acorn Z80 Second Processor) | [the boot ROM's paging latch: cleared by M1, MREQ and A15 as a fetch ends](#bbcz80_rom_latch) | clean | clean | clean | clean | clean / clean / clean |
| Pac-Man (arcade) | [clock from a 3-state buffer with a 220 ohm pull-up into the CLK pad](#arcade_clock) | clean | clean | clean | clean | clean / clean / clean |
| Pac-Man (arcade) | [the vector latch's clock at the end of an interrupt acknowledge](#pacman_int_ack) | clean | clean | clean | clean | clean / clean / clean |
| Pac-Man (arcade) | [the interrupt vector latch clocked by the end of an OUT](#pacman_vector_latch) | clean | clean | clean | clean | clean / clean / clean |
| Galaxian (arcade) | [clock from a 3-state buffer with a 220 ohm pull-up into the CLK pad](#arcade_clock) | clean | clean | clean | clean | clean / clean / clean |
| Galaxian (arcade) | [a video RAM write that must wait: the write enable against WR](#galaxian_write_enable) | clean | clean | double | double | clean / clean / double |
| Galaxian (arcade) | [control latch 9N closed by the end of a write](#galaxian_latch_write) | clean | clean | clean | clean | clean / clean / clean |

Schematics the boards were read from:

- ZX80: [Sinclair circuit diagram](https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX80/Tech%20specs/ZX80%20Schematics.gif), [redrawn by Grant Searle](http://searle.x10host.com/zx80/zx80.pdf). Read from Sinclair's own drawing, checked against Grant Searle's redrawing and a photograph of a board. There is no ULA: 21 TTL chips, and the picture is made by the CPU fetching it, so the CPU's strobes are in the video path. NMI, WAIT and BUSRQ rest on 1 kΩ with nothing else on them, and INT is address line A6. The forced NOPs (eight open-collector outputs against 1 kΩ in each data line) let go three gates after M1 rises, and the character latch is shut by the clock divider before the CPU sees the edge: neither depends on how fast the CPU's pads are, and they are not simulated.
- ZX81: [Sinclair circuit diagram](https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX81/Service%20and%20Assembly%20Manual/ZX81%20Circuit%20Diagram.gif), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZX81_ServiceManualAndAssemblyInstructions.pdf)
- ZX Spectrum Issue 2: [circuit diagram, issue 2](https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf). As built, and with Sinclair's "mandatory modification", which makes its clock stage issue 3's. Boards with the 5C102 ULA and its added 74LS00 are not simulated.
- ZX Spectrum Issue 3: [circuit diagrams, issues 3 and 3B](https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf). Issue 3B is the same on every net here; issues 4A and 4B differ by C64 (180 pF). Issue 6A with a Ferranti ULA is this board with the 128K's upper RAM circuit.
- ZX Spectrum 128K: [circuit diagrams (I. Worsley's redraw)](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/Circuit%20Diagrams/), [the ZX8401 reconstructed (J. L. Novellon), not Mullard's](https://trastero.speccy.org/cosas/JL/pcf1306p/PCF1306P.html), [service manual](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/). Its clock stage has 100 pF more on TR3's base (C129) and is not simulated. What is inside the ZX8401 is a third party's reconstruction. The grey +2 (Z70500) is this board with a 74HCU04 and 47 ohm in the clock, which the chip's pad takes cleanly.
- ZX Spectrum +2A: [circuit diagram, +2A / +3](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Circuit%20Diagrams/XL/), [Amstrad service manuals, +2A / +3 and the +2B / +3B amendment](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Service%20Manuals/). Board Z70830, the +3's without the disk parts; the +2B (Z70833) is the same on these nets. The data bus split, the paging latches, the RAM's strobes and the sound chip's control are inside the gate array: what the CPU's pins meet there is not published.
- Santaka-002 (ZX Spectrum clone): [factory drawing ЦЮ5.195.048, sheets 31 and 32](https://github.com/0ddjob/Santaka002_PLA). A Lithuanian clone with its video timing in three programmed logic arrays. The factory drawing prints neither resistor values nor part types: types are told from pinouts, and two values are tried for the clock's pull-up. The upper RAM's strobes pass two RC delays of unknown value and are not simulated. NMI rests on a bare pull-up as on Sinclair's boards: what the Spectrum's NMI tab shows applies here as far as the tracks run alike, and was not tried on this board. RFSH goes to the connector only, and there is no sound chip.
- Pentagon 128K: [schematic album, S. V. Gushchin, SKS, Moscow 1994](https://web.archive.org/web/20060507221614id_/http://www.zxspectrum.it/doc/Pentagon.pdf). Read from a publisher's album of 1994: no factory drawing exists for this board, and its logic is Soviet 74ALS. The RAM runs one cycle in every clock period, gated by a flip-flop that looks at RFSH and MREQ just before each rising clock edge: not simulated. NMI is driven by a one-shot (its trigger is the MAGIC button on the M1 pin itself), so it is not left to rise on a pull-up as on Sinclair's boards; RFSH does not touch RAS. WAIT and BUSRQ rest on 10 kΩ, and the clock is never stopped.
- Sam Coupé: [MGT drawing 100889 rev. C, at World of Sam](https://www.worldofsam.org/products/internal-pcb). Only the ASIC stands between the CPU and the rest: paging, the RAM's strobes, WAIT (through 330 Ω) and INT (through 330 Ω, no pull-up) are made inside it and are not simulated. NMI is a bare button to ground on 4.7 kΩ.
- MSX (Philips VG8020): [Philips VG 8020/00 service manual](https://archive.org/details/philipsvg8020sm)
- MSX (Yamaha YIS-503): [Yamaha CX5M / YIS-503F service manual](https://archive.org/details/yamahacx5myis503sm), [Technical Summary (the wait generator)](https://archive.org/details/yamahacx5myis503ts). Read from the service manual of the CX5M / YIS-503F, the same computer with the sound-module connector; the plain YIS-503's own manual was not found. The slot selects and the RAM's strobes are made inside the YM5214 and are not simulated. NMI and BUSRQ rest together on 1 kΩ.
- MSX (Casio MX-10): [schematic redrawn from a board by Daniel Padilla, 2020; not Casio's](https://github.com/dproldan/Casio-MX-10-MSX). Read from a schematic that a hobbyist redrew from a board; no Casio drawing was found. MREQ, RD and WR go straight to the two RAM chips' RAS, output enable and write enable, with CAS from the gate array: not simulated. NMI and BUSRQ are tied to +5 V. The Casio PV-7 is a different board, and no schematic of it was found.
- MSX2 (Philips NMS 8245): [Philips NMS 8245 service manual](http://www.msxarchive.nl/pub/msx/mirrors/hanso/service_manuals/philipsnms8245sm.pdf). Every CPU strobe goes only into the S-3527, the M60003A gate array and the cartridge slots: the wait state, the memory mapper and the RAM's strobes are made inside them and are not simulated. NMI and BUSRQ are tied to +5 V.
- MSX2 (Panasonic FS-A1): [schematic redrawn from a board by BABAX, 2015; not Matsushita's](https://web.archive.org/web/2020/http://niga2.sytes.net/msx/FS-A1_PWB-REV02_schematic_REV01a.pdf). Read from a schematic that a hobbyist redrew from a board; no Matsushita drawing was found. The address and data lines carry 100 to 240 pF to ground each, which slows the pads' edges and is not simulated; the mapper and the RAM's strobes are inside the S1985 and a gate array.
- MSX2 (Sony HB-F1XD): [Sony HB-F1XD service manual](https://archive.org/details/sonyhbf1xdsm). The mapper, the RAM's strobes and the wait state are inside the S1985 and a gate array: what the wait generator does there is an assumption. INT and BUSRQ rest on 4.7 kΩ.
- Spectravideo SV-328: [Spectravideo SVI 318/328 circuit diagrams, v. 1.5 (the Mk I board)](https://archive.org/details/STMASVI318328). The Mk I board of discrete TTL, drawn in its 16K form; the Mk II with a gate array was not read. The RAM's strobes come from three flip-flops on the two clock phases, and its write enable from RD alone (WR goes only to the expansion connector): not simulated. NMI comes from a 74LS32, INT from a 74LS08 on 3.3 kΩ.
- Amstrad CPC464: [Amstrad service manual, 1985](https://archive.org/details/Amstrad_CPC464_Service_Manual_1985_Amstrad_Consumer_Electronics)
- TRS-80 Model I: [Technical Reference Handbook, 2nd edition](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_2nd_1982_Radio_Shack), [1st edition (sheet 1)](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_1st_1978_Radio_Shack)
- Heathkit H89: [Zenith Data Systems Z-89/90 schematic, part 3 of 3 (CPU logic board), 1981](https://archive.org/details/z8990schematics). Read from Zenith's own drawing of the 1981 CPU logic board, the one with PROM decoders; the terminal board, which has a Z80 of its own, was not read. Every address passes two transparent latches that IORQ or a delayed MREQ closes. The PROMs' contents are not on the drawing. CAS comes from a flip-flop on the CPU's clock: not simulated. RESET comes from a gate, timed to M1; INT straight from a 74LS148; WAIT and BUSRQ rest on 1 kΩ; HALT and BUSAK are not connected.
- Luxor ABC 80: [Luxor service manual, circuit diagram on p. 51](https://www.abc80.net/archive/luxor/ABC80/ABC80-servicemanual.pdf). The RAM's write strobe, the video RAM's switch between the CPU and the picture, the keyboard PIO's interrupt and the bus connector's drivers are not simulated.
- Sharp MZ-80K: [Sharp MZ-80K service manual](https://archive.org/details/mz-80k-service-manual-eu). Every control output of the CPU passes one 74LS244 before it meets the board. NMI, BUSRQ and WAIT are tied together on 1 kΩ; INT comes from a 7406 on 3.3 kΩ. The RAM's write enable, the 8255 and the 8253 are not simulated.
- Sega Master System: [Sega Master System service manual, PAL board 171-5534](http://www.smspower.org/uploads/Development/SegaMasterSystemServiceManual.pdf). Every CPU strobe goes only into the video chip, the I/O chip, the RAM, the ROM and the connectors: the board has no gate, decoder or latch of its own on them. NMI and INT come from the video chip, with no pull-up drawn; WAIT and BUSRQ rest on 4.7 kΩ.
- ColecoVision: [console schematic redrawn from a rev. J board by ChildOfCV, 2021; not Coleco's](https://colecovisionadam.com/Coleco/adam/Documents/Manual/Console-Schematic.pdf), [Coleco's Technical Manual (parts list and scope pictures; its schematic sheet is missing)](https://cvaddict.com/manuals/Colecovision_Technical_Manual.pdf). Read from a schematic that a hobbyist traced from a board, checked against a second trace and against the parts list and scope pictures of Coleco's own Technical Manual, whose schematic sheet is missing from every scan found. RD goes nowhere on the board; the video chip's interrupt is wired straight to NMI with no pull-up.
- NEC PC-8801: [the trace in "PC-8801 N88-BASIC" (Shuwa), not NEC's drawing](https://archive.org/details/PC-8801N88-BASIC)
- Sharp X1: [CZ-800C schematic](https://eaw.app/sharpx1-manuals)
- Commodore 128: [schematic 310378 rev 7A](http://www.zimmers.net/anonftp/pub/cbm/schematics/computers/c128/), [Programmer's Reference Guide, ch. 16](https://www.pagetable.com/docs/Commodore%20128%20Programmer's%20Reference%20Guide.pdf)
- Z-80 SoftCard (Apple II): [rev E schematic](https://mirrors.apple2.org.za/Apple%20II%20Documentation%20Project/Interface%20Cards/Z80%20Cards/Microsoft%20SoftCard/)
- BBC Micro (Acorn Z80 Second Processor): [Acorn Z80 Second Processor service manual](https://acorn.huininga.nl/pub/docs/manuals/Acorn/Z80%20Second%20Processor/Z80%20Second%20Processor%20Service%20Manual.pdf), [Acorn Information vol. 1 (the drawing on one page)](https://4corn.co.uk/archive/docs/Acorn%20Information%20-%20Volume%201-opt.pdf). The BBC Micro itself has a 6502: this is Acorn's Z80 Second Processor, which it runs CP/M on over the Tube. The RAM's strobes are made from M1, MREQ and the clock by gate delays alone, and the Tube chip takes RD and WR straight from the pins: not simulated. NMI and INT come from the Tube chip with no pull-up. No schematic of Torch's Z80 card was found.
- Pac-Man (arcade): [Midway Pac-Man parts and operating manual, Dec. 1980](https://arcarc.xmission.com/PDF_Arcade_Bally_Midway/Pac-Man_Parts_and_Operating_Manual_(Dec_1980).pdf). The custom bus controller 6D is taken to do what Midway's own TTL substitute board for it does. WR is not connected to anything: a write is "selected and not reading", timed by the video clock, and that path is not simulated. WAIT is a plain decode of the select, RD and the video phase; INT comes straight from a flip-flop that the program clears.
- Galaxian (arcade): [Midway Galaxian parts and operating manual, Feb. 1980](https://arcarc.xmission.com/PDF_Arcade_Bally_Midway/Galaxian_Parts_and_Operating_Manual_(Feb_1980).pdf). NMI comes straight from a flip-flop set by the vertical blanking and cleared by the program; IORQ and M1 are not connected to anything. RESET is a 10 kΩ and 10 µF ramp through a plain 7404 and a 7402.

## chip_data_release

**chip: data pad let go while its image changes.** Every write ends with the data pads' enable falling on the same rising clock edge on which the core's data image changes (census.py). The image is at the pad before the enable (arrivals.py), so for that long the pad pushes the pin toward the new image, then lets go. Simulated with this corner's longest such time over all eight pads and min / nominal / max wiring, into 10, 30 and 100 pF, in both directions. The verdict is read at 30 pF: a Z80's data bus carries a ROM, a RAM and its wiring at the least.

Circuit: the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board

Does a data pad drive the next value before it lets go? Yes, for 1.4 to 3.8 ns: the pin moves 0.5 to 0.6 V at 30 pF and floats there, half a clock after WR has risen. No logic level is reached. With the lead's and the track's inductance the line swings further, to a peak of 0.9 to 1.2 V at the typical and fast corners: into the band between the TTL levels, while nothing reads the bus.

![the circuit simulated](chip_data_release.circuit.svg)

![chip_data_release](chip_data_release.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| data pin at 30 pF, held high | 0 | 0 (clean), 4.46 .. 5.01 | 0 (clean), 4.00 .. 4.51 | 0 (clean), 4.92 .. 5.51 |
| data pin at 30 pF, held low | 0 | 0 (clean), -0.01 .. 0.58 | 0 (clean), -0.01 .. 0.55 | 0 (clean), -0.01 .. 0.65 |

| Figure | tt | ss | ff |
|---|---|---|---|
| longest push, ns | 2.14 | 3.76 | 1.41 |
| on pad | D4 | D4 | D4 |
| pin pushed down by, V, 10 pF | 1.40 | 1.31 | 1.54 |
| pin pushed down by, V, 30 pF | 0.54 | 0.50 | 0.58 |
| pin pushed down by, V, 100 pF | 0.17 | 0.16 | 0.18 |
| pin pushed up by, V, 10 pF | 1.50 | 1.40 | 1.69 |
| pin pushed up by, V, 30 pF | 0.58 | 0.55 | 0.65 |
| pin pushed up by, V, 100 pF | 0.18 | 0.18 | 0.20 |

The pin is pushed for 1.4 to 3.8 ns and moves 0.5 to 0.6 V at 30 pF, under 0.2 V at 100 pF, and then floats there: it does not come back by itself and does not reach a logic level. It happens half a clock after WR has risen, when nothing reads the data bus. On a bare pin (10 pF) the push reaches the 0.8 - 2.0 V band. With the lead and the track in the way the 30 pF at their far end swing past where they settle: the line peaks at 0.9 V (typical) and 1.2 V (fast) and comes to rest 0.6 to 1.0 V from its rail, inside the band at 30 pF as well; a bare pin then peaks at 1.5 to 2.4 V, past the band at the fast corner. Nothing reads the bus then.

## chip_address_takeup

**chip: address pad taken up with a new address.** After a bus grant or the RESET idle the address pads' enable rises on the same clock edge on which the address changes. The address is at the pad before the enable at every pad and corner (arrivals.py), by as little as 0.1 ns. Simulated with this corner's smallest lead: the pin rests at the level of the new address bit (10 kohm), the image before it was the other level. If the enable won, the pin would be driven to the old image first.

Circuit: the chip; a 10 kohm pull on the pin stands for whatever held the floating bus

Is the old address driven first when the address pads turn on? No: the address is at the pad 0.1 to 4.2 ns before its enable, and the pin moves under 0.1 V.

![the circuit simulated](chip_address_takeup.circuit.svg)

![chip_address_takeup](chip_address_takeup.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| address pin resting low, 10 pF | 0 | 0 (clean), -0.00 .. 0.01 | 0 (clean), 0.00 .. 0.06 | 0 (clean), -0.00 .. 0.02 |
| address pin resting low, 50 pF | 0 | 0 (clean), -0.00 .. 0.00 | 0 (clean), 0.00 .. 0.06 | 0 (clean), -0.00 .. 0.01 |
| address pin resting high, 10 pF | 0 | 0 (clean), 4.98 .. 5.00 | 0 (clean), 4.44 .. 4.50 | 0 (clean), 5.48 .. 5.50 |
| address pin resting high, 50 pF | 0 | 0 (clean), 4.99 .. 5.00 | 0 (clean), 4.44 .. 4.50 | 0 (clean), 5.49 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| smallest lead of the address over its enable, ns | 0.12 | 0.11 | 0.13 |
| pin resting low moves by, V, 10 pF | 0.01 | 0.06 | 0.02 |
| pin resting low moves by, V, 50 pF | 0.00 | 0.06 | 0.01 |
| pin resting high moves by, V, 10 pF | 0.02 | 0.06 | 0.02 |
| pin resting high moves by, V, 50 pF | 0.01 | 0.06 | 0.01 |

## chip_strobe_grant

**chip: MREQ IORQ RD WR let go and taken up in a bus grant.** The four strobes are let go and taken up high with their image unchanged (census.py), so only the pad itself could move the pin: its enable turning off and on with the data high. The pin floats high on 30 pF with nothing else on it, then is taken up again.

Circuit: the chip; no board

Do MREQ, IORQ, RD and WR dip when they are let go and taken back? No: let go high and taken up high, the pin stays at the supply.

![the circuit simulated](chip_strobe_grant.circuit.svg)

![chip_strobe_grant](chip_strobe_grant.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| strobe pin through the grant | 0 | 0 (clean), 5.00 .. 5.01 | 0 (clean), 4.45 .. 4.51 | 0 (clean), 5.50 .. 5.52 |

| Figure | tt | ss | ff |
|---|---|---|---|
| lowest level of the floating strobe, V | 5.00 | 4.45 | 5.50 |
| highest, V | 5.01 | 4.51 | 5.52 |

## chip_busak_release

**chip: BUSAK falling against the bus pads letting go.** BUSAK falls on the rising clock edge on which the chip lets its bus go (census.py), and its data is at its pad before the last bus pad's enable has fallen (arrivals.py): can the pin say "the bus is yours" while a pad still drives? BUSAK's pad at its earliest into 15 pF, against the bus pad whose enable falls last, at its latest, holding a line low against 1 kohm to +5 V and nothing else: when that line starts up, and when BUSAK passes 1.3 V.

Circuit: the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board

Does BUSAK say "the bus is yours" while a bus pad still drives? No: BUSAK is low 0.8 to 2.4 ns after the last pad has let go.

![the circuit simulated](chip_busak_release.circuit.svg)

![chip_busak_release](chip_busak_release.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| BUSAK pin | 1 | 1 (clean), 0.00 .. 5.02 | 1 (clean), 0.00 .. 4.52 | 1 (clean), 0.00 .. 5.52 |
| the bus line, let go low and pulled up by 1 kohm | 1 | 1 (clean), 0.22 .. 5.00 | 1 (clean), 0.38 .. 4.49 | 1 (clean), 0.12 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| BUSAK's data at its pad before the last bus pad's enable falls, ns | 2.79 | 4.86 | 1.85 |
| that pad | D4 | D4 | D4 |
| the pad has let go (its line at 1.0 V) after the CLK pin's edge, ns | 9.90 | 18.80 | 5.50 |
| BUSAK passes 1.3 V after the CLK pin's edge, ns | 11.20 | 21.20 | 6.30 |
| BUSAK is low after the bus is let go by, ns | 1.30 | 2.40 | 0.80 |

BUSAK reaches a TTL low 0.8 to 2.4 ns after the last pad has let go, on a light load and with the wiring's extremes against it: the pad that says so is no faster than the pads that do it. The NMOS Z80's datasheet promises no order between the two either, and whatever takes the bus has its own enable delay after BUSAK (a 7406 and a 74LS08 on the Commodore 128, a clocked 8257 on the PC-8801).

## chip_clock_slow_edge

**chip: CLK pad on slow and noisy edges.** Can the core's clock switch twice on one edge of CLK? The CLK pad is a Schmitt trigger (in_s). CLK ramps from 0.2 V to 0.2 V under the supply and back in 30 ns (the Z80A's limit), 200 ns and 2 us, with a 20 MHz sine of 0.3 V peak to peak on it the whole time. Counted on the pad's core side.

Circuit: the chip; no board

Can a slow or noisy CLK edge clock the core twice? No: one core clock per edge at 30 ns to 2 µs with 0.3 V of noise. The pad's hysteresis is 0.30 to 0.35 V.

![the circuit simulated](chip_clock_slow_edge.circuit.svg)

![chip_clock_slow_edge](chip_clock_slow_edge.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, 30 ns edges with 0.3 V of noise | 2 | 2 (clean), -0.02 .. 5.06 | 2 (clean), -0.03 .. 4.58 | 2 (clean), -0.02 .. 5.54 |
| core clock, 200 ns edges with 0.3 V of noise | 2 | 2 (clean), -0.03 .. 5.06 | 2 (clean), -0.03 .. 4.57 | 2 (clean), -0.02 .. 5.54 |
| core clock, 2000 ns edges with 0.3 V of noise | 2 | 2 (clean), -0.03 .. 5.04 | 2 (clean), -0.03 .. 4.56 | 2 (clean), -0.02 .. 5.52 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK level where the core clock rises, V | 1.65 | 1.58 | 1.71 |
| where it falls, V | 1.30 | 1.25 | 1.41 |
| hysteresis, V | 0.35 | 0.33 | 0.30 |

The pad's hysteresis is the figure to hold a board's clock against: noise on a slow edge under it cannot make a second clock.

## chip_same_edge_order

**chip: two pins changing on one clock edge: which reaches a TTL input first.** Several control pins change on the same clock edge (census.py lists them): M1, MREQ and RD rise as RFSH falls in every opcode fetch; RFSH rises as M1 falls at the next; RFSH rises as BUSAK falls in a bus grant; MREQ rises as HALT falls. A gate on a board that takes two of them sees both in their old or both in their new state for as long as one is ahead. Inside the chip all eight leave within a nanosecond or two of each other; the pad's rising and falling edges and the loads decide the rest. A rising and a falling pad into 15, 50 and 100 pF: when each passes 1.3 V, the LS-TTL threshold.

Circuit: the chip; no board

Two pins change on one clock edge in opposite directions: which gets there first? The rising one, by 4 to 8 ns at equal loads: both are high that long, and never both low.

![the circuit simulated](chip_same_edge_order.circuit.svg)

![chip_same_edge_order](chip_same_edge_order.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| falling pin, 15 pF | 1 | 1 (clean), 0.00 .. 5.02 | 1 (clean), 0.00 .. 4.52 | 1 (clean), 0.00 .. 5.52 |
| falling pin, 50 pF | 1 | 1 (clean), 0.00 .. 5.01 | 1 (clean), 0.00 .. 4.50 | 1 (clean), 0.00 .. 5.51 |
| falling pin, 100 pF | 1 | 1 (clean), 0.00 .. 5.00 | 1 (clean), 0.00 .. 4.50 | 1 (clean), 0.00 .. 5.50 |
| rising pin, 15 pF | 1 | 1 (clean), -0.02 .. 5.00 | 1 (clean), -0.02 .. 4.50 | 1 (clean), -0.02 .. 5.50 |
| rising pin, 50 pF | 1 | 1 (clean), -0.01 .. 5.00 | 1 (clean), -0.01 .. 4.50 | 1 (clean), -0.01 .. 5.50 |
| rising pin, 100 pF | 1 | 1 (clean), -0.00 .. 5.00 | 1 (clean), -0.00 .. 4.48 | 1 (clean), -0.00 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| the eight control pads' data after a rising CLK edge, ns, first to last | 5.1 .. 6.9 | 11.2 .. 14.3 | 2.1 .. 3.3 |
| falling pin at 1.3 V, ns after the CLK pin's edge, 15 pF | 11.60 | 22.00 | 6.60 |
| falling pin at 1.3 V, ns after the CLK pin's edge, 50 pF | 17.20 | 30.90 | 10.40 |
| falling pin at 1.3 V, ns after the CLK pin's edge, 100 pF | 24.90 | 43.40 | 15.90 |
| rising pin at 1.3 V, ns after the CLK pin's edge, 15 pF | 9.70 | 19.00 | 5.10 |
| rising pin at 1.3 V, ns after the CLK pin's edge, 50 pF | 12.00 | 23.10 | 6.60 |
| rising pin at 1.3 V, ns after the CLK pin's edge, 100 pF | 15.20 | 29.00 | 8.60 |
| both high for, ns, equal loads of 50 pF | 5.20 | 7.80 | 3.90 |
| both high for, ns, falling pin 100 pF and rising pin 15 pF | 15.20 | 24.40 | 10.80 |
| both low for, ns, rising pin 100 pF and falling pin 15 pF (under 0: never) | 3.60 | 7.00 | 2.10 |

A rising pin passes 1.3 V before a falling one with the same load: the active-low signal that ends is gone before the one that starts has arrived, so a gate that acts on both being low sees nothing, and a gate that acts on both being high sees them so for the time given. Only a rising pin with several times the load of the falling one turns the order round.

## chip_ground_bounce

**chip: ground bounce: the address pads switching through the die's ground pads.** When the address bus changes, its pads discharge their tracks through the chip's ground at once, and the die's ground lifts against the board's for a few nanoseconds; a pad that is holding a line low lifts with it, and every input pad sees its pin through a ground that has moved. The die has three ground pads and three supply pads for its pad ring. Two ways of bringing them out: each on a lead of its own to a ground plane (15 nH each, 5 nH together), or joined on an adapter into the one ground pin and the one supply pin a 40-pin Z80 socket has (10 nH more: 15 nH). Eight pads and sixteen (the whole address bus) fall together into 50 pF and two TTL inputs each, and rise together 60 ns later. Beside them: a pad holding low, a pad holding high, the CLK pad with its pin at the two levels Zilog allows a clock (0.45 V, and 0.6 V under the supply), and a plain input pad with its pin at a TTL low (0.4 V) and at a weak TTL high (2.4 V). Every signal pin is behind its own lead and 6 cm of track.

Circuit: the chip (three DVSS and three DVDD pads, librelane/slots/slot_0p5x0p5.yaml); no board. The leads are estimates (bench.WIRING), and so are the 200 pF between the die's rails

The address pads switch together and the die's ground moves against the board's. Does an input, or the clock, see an edge that was never on its pin? With the three ground pads joined into one socket pin (15 nH) and all sixteen switching: yes. The die's ground moves 0.8 to 2.3 V, an input resting at 2.4 V is read low for 2 to 3 ns, a line held low lifts to 1.5 to 2.5 V, and at the fast corner the core gets an extra clock pulse of 0.9 ns while CLK is low. With each ground pad on its own lead (5 nH): 0.4 to 1.4 V, the clock is not touched, and only the input at 2.4 V is misread, at the fast corner. The leads and the die's 200 pF are estimates. Fix: every ground pad on its own short path to a ground plane.

![the circuit simulated](chip_ground_bounce.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a pad holding low (8 pads, 5 nH) | 0 | 0 (clean), -0.09 .. 0.35 | 0 (clean), 0.01 .. 0.15 | 0 (clean), -0.39 .. 0.67 |
| a pad holding high (8 pads, 5 nH) | 0 | 0 (clean), 4.64 .. 5.08 | 0 (clean), 4.36 .. 4.52 | 0 (clean), 4.88 .. 5.74 |
| CLK pad's core side, pin at its highest low, 0.45 V (8 pads, 5 nH) | 0 | 0 (clean), -0.01 .. 0.00 | 0 (clean), -0.01 .. 0.00 | 0 (clean), -0.01 .. 0.01 |
| CLK pad's core side, pin at its lowest high, 0.6 V under the supply (8 pads, 5 nH) | 0 | 0 (clean), 4.99 .. 5.01 | 0 (clean), 4.49 .. 4.50 | 0 (clean), 5.48 .. 5.51 |
| plain input pad's core side, pin at a TTL low, 0.4 V (8 pads, 5 nH) | 0 | 0 (clean), -0.01 .. 0.00 | 0 (clean), -0.01 .. 0.00 | 0 (clean), -0.01 .. 0.01 |
| plain input pad's core side, pin at a weak TTL high, 2.4 V (8 pads, 5 nH) | 0 | 0 (clean), 4.99 .. 5.01 | 0 (clean), 4.49 .. 4.50 | 0 (clean), 5.48 .. 5.51 |
| a pad holding low (8 pads, 15 nH) | 0 | 0 (clean), -0.37 .. 0.78 | 0 (clean), -0.05 .. 0.39 | 0 (runt), -0.47 .. 1.37 |
| a pad holding high (8 pads, 15 nH) | 0 | 0 (clean), 4.11 .. 5.27 | 0 (clean), 4.09 .. 4.57 | 0 (clean), 4.11 .. 6.14 |
| CLK pad's core side, pin at its highest low, 0.45 V (8 pads, 15 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 |
| CLK pad's core side, pin at its lowest high, 0.6 V under the supply (8 pads, 15 nH) | 0 | 0 (clean), 4.98 .. 5.01 | 0 (clean), 4.49 .. 4.51 | 0 (clean), 5.48 .. 5.51 |
| plain input pad's core side, pin at a TTL low, 0.4 V (8 pads, 15 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.02 .. 2.20 |
| plain input pad's core side, pin at a weak TTL high, 2.4 V (8 pads, 15 nH) | 0 | 0 (clean), 4.98 .. 5.01 | 0 (clean), 4.49 .. 4.51 | 4 (double), -0.01 .. 5.56 |
| a pad holding low (16 pads, 5 nH) | 0 | 0 (clean), -0.20 .. 0.69 | 0 (clean), -0.02 .. 0.32 | 0 (runt), -0.44 .. 1.21 |
| a pad holding high (16 pads, 5 nH) | 0 | 0 (clean), 4.27 .. 5.12 | 0 (clean), 4.18 .. 4.53 | 0 (clean), 4.31 .. 5.86 |
| CLK pad's core side, pin at its highest low, 0.45 V (16 pads, 5 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 |
| CLK pad's core side, pin at its lowest high, 0.6 V under the supply (16 pads, 5 nH) | 0 | 0 (clean), 4.98 .. 5.01 | 0 (clean), 4.49 .. 4.51 | 0 (clean), 5.48 .. 5.51 |
| plain input pad's core side, pin at a TTL low, 0.4 V (16 pads, 5 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 |
| plain input pad's core side, pin at a weak TTL high, 2.4 V (16 pads, 5 nH) | 0 | 0 (clean), 4.98 .. 5.01 | 0 (clean), 4.49 .. 4.51 | 2 (double), -0.01 .. 5.52 |
| a pad holding low (16 pads, 15 nH) | 0 | 0 (runt), -0.42 .. 1.48 | 0 (clean), -0.14 .. 0.77 | 2 (double), -0.51 .. 2.48 |
| a pad holding high (16 pads, 15 nH) | 0 | 0 (clean), 3.38 .. 5.46 | 0 (clean), 3.67 .. 4.63 | 0 (clean), 3.01 .. 6.50 |
| CLK pad's core side, pin at its highest low, 0.45 V (16 pads, 15 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 2 (double), -0.02 .. 5.55 |
| CLK pad's core side, pin at its lowest high, 0.6 V under the supply (16 pads, 15 nH) | 0 | 0 (clean), 4.98 .. 5.01 | 0 (clean), 4.48 .. 4.51 | 0 (clean), 5.47 .. 5.51 |
| plain input pad's core side, pin at a TTL low, 0.4 V (16 pads, 15 nH) | 0 | 0 (clean), -0.01 .. 0.01 | 0 (clean), -0.01 .. 0.01 | 2 (double), -0.02 .. 5.56 |
| plain input pad's core side, pin at a weak TTL high, 2.4 V (16 pads, 15 nH) | 0 | 2 (double), -0.02 .. 5.09 | 0 (clean), 4.48 .. 4.51 | 4 (double), -0.01 .. 5.58 |

| Figure | tt | ss | ff |
|---|---|---|---|
| die ground against the board's, lowest / highest, V (8 pads, 5 nH) | -0.20 / 0.51 | -0.09 / 0.25 | -0.37 / 0.85 |
| the pad holding low, highest, V (8 pads, 5 nH) | 0.35 | 0.15 | 0.67 |
| the pad holding high, lowest, V (8 pads, 5 nH) | 4.64 | 4.36 | 4.88 |
| die ground against the board's, lowest / highest, V (8 pads, 15 nH) | -0.56 / 0.91 | -0.22 / 0.50 | -1.20 / 1.45 |
| the pad holding low, highest, V (8 pads, 15 nH) | 0.78 | 0.39 | 1.37 |
| the pad holding high, lowest, V (8 pads, 15 nH) | 4.11 | 4.09 | 4.11 |
| die ground against the board's, lowest / highest, V (16 pads, 5 nH) | -0.32 / 0.86 | -0.15 / 0.44 | -0.59 / 1.41 |
| the pad holding low, highest, V (16 pads, 5 nH) | 0.69 | 0.32 | 1.21 |
| the pad holding high, lowest, V (16 pads, 5 nH) | 4.27 | 4.18 | 4.31 |
| die ground against the board's, lowest / highest, V (16 pads, 15 nH) | -0.81 / 1.50 | -0.37 / 0.83 | -1.61 / 2.34 |
| the pad holding low, highest, V (16 pads, 15 nH) | 1.48 | 0.77 | 2.48 |
| the pad holding high, lowest, V (16 pads, 15 nH) | 3.38 | 3.67 | 3.01 |

Each ground pad on its own lead (5 nH together): the die's ground moves 0.3 to 0.9 V against the board's with eight pads and 0.4 to 1.4 V with sixteen. A line the chip holds low lifts with it, to 0.7 V at most with eight pads; with sixteen to 1.2 V at the fast corner, where an input resting at 2.4 V is also read low for 1.5 ns. The clock is not touched. Joined into one socket pin (15 nH): 0.5 to 1.5 V with eight pads (at the fast corner the input at 2.4 V is misread) and 0.8 to 2.3 V with sixteen. With sixteen the line held low lifts to 1.5 V (typical) and 2.5 V (fast) for a few nanoseconds, the input at 2.4 V is read low for 2 to 3 ns at both, and at the fast corner, as the sixteen rise while the CLK pin is at 0.45 V, the die's ground dips 1.6 V and the core gets a clock pulse of 0.9 ns that was never on the pin. The slow corner is clean throughout. An input at 2.4 V is the worst a TTL output may give; on a pull-up it rests at the supply, where none of this reaches it. The address pads have paths from both clock edges (arrivals.json), so the clock may be low when they switch. Sixteen pads the same way at once is the worst an address bus does, and what moves the result most are the two estimates: the inductance of the ground's path and the capacitance between the die's rails.

## chip_neighbour_pins

**chip: crosstalk: an input resting on a pull-up beside two outputs that fall together.** Three of the Z80's inputs sit between outputs on the package and often on the board: NMI between INT and HALT, WAIT between BUSAK and BUSRQ, CLK between A15 and D4. An input that rests on a pull-up is held only by that resistor, and a neighbour's falling edge pulls it down through the capacitance between the tracks and, at the chip's end, through their mutual inductance as well. Two outputs fall together, each behind 75 nH of lead and track into 30 pF and two TTL inputs; between them an input pad on 15 pF with a pull-up of 10 kohm (NMI on a Spectrum) or 1 kohm (the ZX80's WAIT). Coupling to each neighbour: 3 pF and a coupling factor of 0.3 (tracks side by side for 6 cm, and the package), or 8 pF and 0.4 (15 cm). Counted on the input pad's core side, which should not move.

Circuit: the chip; no board. The couplings are estimates: 0.5 pF/cm between neighbouring tracks on a two-layer board

An input rests on a pull-up between two outputs that fall together. Do their edges pull it through the pad's threshold? No. On 10 kΩ it dips to 3.4 V at the lowest with 6 cm of track side by side and to 2.4 V with 15 cm; on 1 kΩ to 3.0 V. The pad's core side does not move. The couplings are estimates: 0.5 pF/cm and a factor of 0.3 to 0.4.

![the circuit simulated](chip_neighbour_pins.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| the input pad's core side (10 kΩ, 6 cm) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |
| the input pad's core side (10 kΩ, 15 cm) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |
| the input pad's core side (1 kΩ, 6 cm) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |
| the input pad's core side (1 kΩ, 15 cm) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| the input's pin, lowest, V (10 kΩ, 6 cm) | 3.71 | 3.38 | 3.86 |
| its line on the board, lowest, V (10 kΩ, 6 cm) | 3.72 | 3.38 | 3.98 |
| the input's pin, lowest, V (10 kΩ, 15 cm) | 2.61 | 2.42 | 2.71 |
| its line on the board, lowest, V (10 kΩ, 15 cm) | 2.61 | 2.42 | 2.73 |
| the input's pin, lowest, V (1 kΩ, 6 cm) | 4.06 | 3.77 | 3.86 |
| its line on the board, lowest, V (1 kΩ, 6 cm) | 4.01 | 3.76 | 4.24 |
| the input's pin, lowest, V (1 kΩ, 15 cm) | 3.14 | 3.04 | 3.30 |
| its line on the board, lowest, V (1 kΩ, 15 cm) | 3.04 | 3.00 | 3.03 |

## zx80_clock

**ZX80: clock from two 74LS05 outputs on R20 330 ohm.** The ZX80 has no ULA and, unlike the ZX81, no transistor in its clock: IC18 halves 6.5 MHz, and two open-collector outputs of a 74LS05 wired together pull the CPU's clock low, 15 mA between them. R20 330 ohm to +5 V makes the rising edge. Nothing else is on the net: the expansion connector gets the flip-flop's own output. Into the chip's CLK pad with 15 pF of track: the levels, the edges, and whether the core's clock switches once per edge.

Circuit: Sinclair ZX80 circuit diagram (IC18 74LS74 pin 8, IC15 74LS05 pins 10 and 12, R20 330), checked against Grant Searle's redrawing. An open-collector output is a model: 35 ohm when on

No transistor here: two open-collector 74LS05 outputs pull the clock low and 330 Ω pulls it up. One core clock per edge? Yes. The pin swings from 0.25 V to the supply, rising in 15 ns, and the core's halves are 158 and 150 ns of 308.

![the circuit simulated](zx80_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.25 / 5.00 | 0.23 / 4.50 | 0.28 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 15.50 | 15.50 | 15.40 |
| core clock low / high, ns of 308 (as drawn) | 158 / 150 | 158 / 149 | 157 / 150 |

## zx80_reset

**ZX80: RESET on a bare 220 kohm and 1 uF.** R21 220 kohm to +5 V and C10 1 uF to ground, with nothing else on the pin but the expansion connector: no diode, no switch, no gate. The ramp, shortened to 20 us, with a 3.25 MHz sine of 0.3 V peak to peak between the board and the pad; the Schmitt pad's core side should rise once.

Circuit: Sinclair ZX80 circuit diagram (R21 220K, C10 1 uF, CPU pin 26); the noise is an assumption

RESET sits on a bare 220 kΩ and 1 µF: does the core see one edge as the capacitor charges? Yes, once, when the pin passes 1.6 V. A plain input pad in its place would switch 7 to 9 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated.

![the circuit simulated](zx80_reset.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RESET pad's core side while the reset capacitor charges | 1 | 1 (clean), -0.02 .. 5.01 | 1 (clean), -0.02 .. 4.51 | 1 (clean), -0.02 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RESET level where the core side rises, V | 1.59 | 1.56 | 1.65 |
| the core side switches, times | 1 | 1 | 1 |
| with a plain input pad (in_c) in its place, times | 9 | 9 | 7 |

## zx80_load_pulse

**ZX80: the video shift register's load pulse against MREQ as an opcode fetch ends.** The picture is clocked out by the CPU fetching it. IC18's Q-bar output is the CPU's clock, through the two 74LS05 outputs on R20; its Q output, through C11 47 pF onto R25 470 ohm, makes a pulse of some 20 ns at every rising clock edge. IC16 lets that pulse load the video shift register IC9 when MREQ is high: true as T1 begins, when the pattern of the last character is waiting. As T3 begins the same pulse comes with MREQ still low, and MREQ rises from that very edge. The board counts on the CPU being slow: its clock is one flip-flop output, one inverter and the pull-up's rise behind the pulse, and the CPU's own delay comes on top. A CPU that raises MREQ before the pulse has died would load the shift register in the middle of a character, and set the latch for inverse video by the same pulse through IC11. MREQ's pad at its earliest; with typical parts (Q-bar falls 12 ns after Q rises, the inverter lets go in 8 ns) and fast ones (6 and 5 ns). Tried as fixes on MREQ: 150 ohm in series, a diode and 1 kohm, and both.

Circuit: Sinclair ZX80 circuit diagram (IC18 pins 8 and 9, IC15 pins 10 to 13, R20, C11, R25, IC16 74LS10 pins 8 to 11, IC9 74LS165 pin 1), checked against Grant Searle's redrawing. The delays are assumptions: a 74LS74's outputs 13 and 25 ns typical, a 74LS05 without its pull-up's rise

A pulse of 23 to 33 ns at every rising clock edge loads the video shift register unless MREQ is low. As T3 begins MREQ is still low, but rises from that very edge. Is the pulse over before it does? With typical parts, just: by 7 ns at the typical corner and 22 ns at the slow one; at the fast corner the two overlap by 2.5 ns, which the gate swallows. With a fast flip-flop and inverter they overlap by up to 12 ns and the load line dips to 0.9 V: on such a board the shift register may be loaded in the middle of every character. The board counts on a CPU slow to raise MREQ, and this chip does it 5 to 20 ns after its clock edge. An NMOS Z80A taken to do it after 42 ns, half of what its datasheet allows, is 38 to 66 ns clear of the pulse. Fix: none to count on. 150 Ω in series with MREQ or a diode and 1 kΩ hold it back by 1 to 2 ns, which keeps the load line over 2.0 V here with 10 ns of overlap left.

![the circuit simulated](zx80_load_pulse.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| IC9's load line (typical parts) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| IC9's load line (fast flip-flop and inverter) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (runt), 0.92 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| the pulse is over (under 1.3 V) after Q rises, ns (typical parts) | 28.10 | 23.00 | 32.50 |
| the chip sees its clock edge after Q rises, ns (typical parts) | 25.00 | 25.60 | 24.60 |
| MREQ passes 1.3 V after the pulse is over, ns (typical parts) | 7.20 | 22.40 | -2.50 |
| the pulse's peak, V (typical parts) | 2.53 | 2.19 | 2.88 |
| MREQ passes 1.3 V after the pulse is over, ns (typical parts, 150 Ω in series) | 7.80 | 23.00 | -1.80 |
| MREQ passes 1.3 V after the pulse is over, ns (typical parts, diode and 1 kΩ) | 8.90 | 24.50 | -1.10 |
| MREQ passes 1.3 V after the pulse is over, ns (typical parts, 150 Ω in series + diode and 1 kΩ) | 9.10 | 24.70 | -0.90 |
| the pulse is over (under 1.3 V) after Q rises, ns (fast flip-flop and inverter) | 28.10 | 23.00 | 32.50 |
| the chip sees its clock edge after Q rises, ns (fast flip-flop and inverter) | 15.80 | 16.40 | 15.40 |
| MREQ passes 1.3 V after the pulse is over, ns (fast flip-flop and inverter) | -2.00 | 13.20 | -11.70 |
| the pulse's peak, V (fast flip-flop and inverter) | 2.53 | 2.19 | 2.88 |
| MREQ passes 1.3 V after the pulse is over, ns (fast flip-flop and inverter, 150 Ω in series) | -1.40 | 13.80 | -11.00 |
| MREQ passes 1.3 V after the pulse is over, ns (fast flip-flop and inverter, diode and 1 kΩ) | -0.30 | 15.30 | -10.30 |
| MREQ passes 1.3 V after the pulse is over, ns (fast flip-flop and inverter, 150 Ω in series + diode and 1 kΩ) | -0.10 | 15.50 | -10.10 |
| MREQ passes 1.3 V after the pulse is over, ns (typical parts, NMOS Z80) | 55.40 | 65.60 | 47.60 |
| MREQ passes 1.3 V after the pulse is over, ns (fast flip-flop and inverter, NMOS Z80) | 46.20 | 56.40 | 38.30 |

With typical parts the pulse is over 7 ns (typical corner) or 22 ns (slow) before MREQ passes 1.3 V; at the fast corner the two overlap by 2.5 ns and the gate does not answer. With a fast flip-flop and inverter they overlap by up to 12 ns, and at the fast corner the load line dips to 0.9 V. This chip raises MREQ 5 to 20 ns after it sees the clock edge; Zilog gives an NMOS Z80A up to 85 ns and no minimum, so the original has more room, though no more of a guarantee. The NMOS Z80 case takes half of that, 42 ns after the CLK pin is at half the supply, as an assumption: MREQ then passes 1.3 V 38 to 66 ns after the pulse is over, with either set of parts. How long the pulse lasts follows from the flip-flop's high level and the gate's threshold, both of them models. The fixes tried hold MREQ back by 1 to 2 ns only. In that fast case it is enough for the load line to stay over 2.0 V (it dips to 2.3 V with 150 Ω in series, 3.7 V with a diode and 1 kΩ, 3.9 V with both), but 10 ns of overlap remain against a gate modelled at 10 ns: the model's margin, not the board's. A Schmitt pad is not among them: the one input in this circuit, CLK, already is one. What the board wants is MREQ 12 ns later.

## zx81_clock

**ZX81: clock stage TR2 into the CLK pad.** The ULA's phi-bar drives TR2 (ZTX313) through R6 2k2 with C7 47 pF across it; the collector, pulled to +5 V by R5 330 ohm, is the CPU's clock at 3.25 MHz. Into the chip's CLK pad and 15 pF of track: the level the pin reaches, its edges, and whether the core's clock switches once per edge.

Circuit: Sinclair drawing SRC 049 (TR2, R5, R6, C7); the ULA's output is a model, weak and strong

Does TR2's clock stage give the core one clock per edge? Yes: full swing, 14 ns rise.

![the circuit simulated](zx81_clock.circuit.svg)

![zx81_clock](zx81_clock.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over three periods (weak ULA) | 6 | 6 (clean), -0.02 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.57 |
| core clock over three periods (strong ULA) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak ULA) | 0.10 / 5.04 | 0.09 / 4.53 | 0.10 / 5.54 |
| CLK rise 10-90 %, ns (weak ULA) | 14.00 | 14.10 | 13.90 |
| CLK pin low / high, V (strong ULA) | 0.07 / 5.07 | 0.02 / 4.53 | 0.09 / 5.57 |
| CLK rise 10-90 %, ns (strong ULA) | 13.60 | 13.70 | 13.60 |

## zx81_halt_nmi_wait

**ZX81: HALT through TR1 onto the NMI and WAIT pins.** SLOW mode. HALT reaches TR1's base through R1 10k with C1 47 pF across it; TR1's emitter is on the NMI line that the ULA drives, its collector is WAIT with R17 1k to +5 V. The CPU waits in HALT, the ULA pulls NMI low, the CPU leaves HALT: HALT rises while NMI is low, and C1 passes the edge's current through the base into the NMI line. Later the ULA lets NMI go high and the CPU halts again. Watched: the NMI pad's core side, which must fall once and rise once (a second fall is a second NMI), and WAIT's. The chip's HALT pad against the NMOS reference driver, with the ULA's NMI output weak and strong.

Circuit: Sinclair drawing SRC 049 (TR1 ZTX313, R1, C1, R17); the ULA's NMI output is a model

HALT's edge reaches the NMI line through C1 and TR1 while the ULA holds it low: a second edge on NMI? Yes: NMI is lifted to 1.7 to 2.8 V for 19 to 36 ns and the pad follows. The core takes no second NMI: no clock edge sees so short a high (checked on the RTL). Fix: a diode and 1 kΩ in HALT; 150 Ω in series or a Schmitt pad is not enough.

![the circuit simulated](zx81_halt_nmi_wait.circuit.svg)

![zx81_halt_nmi_wait](zx81_halt_nmi_wait.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMI pad's core side (chip, weak ULA) | 2 | 4 (double), -0.03 .. 5.07 | 4 (double), -0.03 .. 4.59 | 4 (double), -0.02 .. 5.54 |
| WAIT pad's core side (chip, weak ULA) | 2 | 2 (clean), -0.02 .. 5.03 | 2 (clean), -0.03 .. 4.56 | 2 (clean), -0.02 .. 5.52 |
| NMI pad's core side (chip, strong ULA) | 2 | 2 (clean), -0.02 .. 5.09 | 2 (clean), -0.03 .. 4.61 | 4 (double), -0.02 .. 5.57 |
| WAIT pad's core side (chip, strong ULA) | 2 | 2 (clean), -0.02 .. 5.06 | 2 (clean), -0.03 .. 4.60 | 2 (clean), -0.02 .. 5.54 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI line lifted to, V, as HALT rises (chip, weak ULA) | 2.29 | 1.70 | 2.83 |
| NMI line 300 ns later, V, TR1 on (chip, weak ULA) | 0.64 | 0.56 | 0.73 |
| NMI pad's core side high for, ns (chip, weak ULA) | 27.60 | 18.70 | 35.90 |
| NMI line lifted to, V, as HALT rises (chip, strong ULA) | 1.29 | 0.87 | 1.74 |
| NMI line 300 ns later, V, TR1 on (chip, strong ULA) | 0.16 | 0.14 | 0.17 |
| NMI pad's core side high for, ns (chip, strong ULA) | 0 | 0 | 1.30 |
| NMI line lifted to, V, as HALT rises (NMOS reference, weak ULA) | 0.81 | 0.65 | 0.99 |
| NMI line 300 ns later, V, TR1 on (NMOS reference, weak ULA) | 0.61 | 0.54 | 0.70 |
| NMI line lifted to, V, as HALT rises (NMOS reference, strong ULA) | 0.27 | 0.21 | 0.34 |
| NMI line 300 ns later, V, TR1 on (NMOS reference, strong ULA) | 0.15 | 0.14 | 0.17 |
| fixes that leave it clean (weak ULA) | diode and 1 kΩ | diode and 1 kΩ; Schmitt pad + 150 Ω in series | diode and 1 kΩ |

The chip's HALT edge puts its charge through C1 and TR1's base into the NMI line within a few nanoseconds, where the reference driver takes tens: the line is lifted to the figure given while the ULA holds it low, and with the weak ULA model (and with the strong one at the fast corner) the NMI pad's core side goes high and low again: a second falling edge on NMI. The weak model is the floor: the board itself asks the ULA to sink 5.4 mA here through R17 and R1. The second edge does nothing in this chip, for two reasons that nmi_window.py checks on the RTL: the lift is over within tens of nanoseconds of the clock edge that raised HALT, so neither of the core's samplers sees NMI high, and a fall with no high seen before it is no new edge; and for the first ten T-states after HALT rises (the NMI response) the core holds its NMI latch clear, as the NMOS Z80 does. Of the fixes tried, only the diode and 1 kΩ in HALT removes the second edge at every corner: the lift is then 1.0 to 1.4 V, and HALT rests at 3.1 to 4.1 V. 150 Ω in series lowers the lift to 1.5 to 2.3 V, which is not enough alone, nor is a Schmitt pad on NMI; the two together are enough at the slow corner only. With the strong ULA model any one of the three is enough.

## spectrum2_clock

**ZX Spectrum Issue 2: clock stage TR3 as issue 2 was built: a diode across R24.** Issue 2 before its "mandatory modification": the ULA's phi-CPU-bar reaches TR3's base through R24 3k3 with D14 (1N4148) across it, anode at the ULA, and has no pull-up; R25 180 ohm is the collector's load as later. The diode turns TR3 on hard and only 3k3 turns it off: the clock's rising edge waits for the transistor to come out of saturation. Sinclair's manual calls it "this very unreliable circuit" and replaces it (spectrum_clock). The same clock with a hold as there, into the chip's CLK pad and 15 pF.

Circuit: Sinclair service manual drawing, issue 2 (TR3, R24 3k3, D14, R25; no R73); the ULA's output is a model; the transistor is a 2N2369-class model with 12 ns of storage, not a characterised ZTX313

TR3 is turned on through a diode and off through 3.3 kΩ: one core clock per edge? Yes, one per edge, but late and lopsided: the pin rises in 44 to 48 ns and the clock's high lasts 121 to 129 ns of 143 with a weak ULA output, 74 to 80 ns with a strong one (the Z80A asks 30 ns and 110 ns). That is the transistor model's storage time, not a measured ZTX313. Sinclair's modification, the tab Clock, removes it.

![the circuit simulated](spectrum2_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, seven periods and a hold (weak ULA) | 13 | 13 (clean), -0.03 .. 5.09 | 13 (clean), -0.03 .. 4.61 | 13 (clean), -0.02 .. 5.56 |
| core clock, seven periods and a hold (strong ULA) | 13 | 13 (clean), -0.03 .. 5.09 | 13 (clean), -0.03 .. 4.61 | 13 (clean), -0.02 .. 5.58 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak ULA) | 0.13 / 5.03 | 0.12 / 4.52 | 0.14 / 5.52 |
| CLK rise 10-90 %, ns (weak ULA) | 46.20 | 44.50 | 47.70 |
| core clock low / high, ns of 286 (weak ULA) | 160 / 125 | 164 / 121 | 157 / 129 |
| CLK pin low / high, V (strong ULA) | 0.08 / 5.04 | 0.07 / 4.53 | 0.09 / 5.54 |
| CLK rise 10-90 %, ns (strong ULA) | 45.50 | 43.80 | 47.10 |
| core clock low / high, ns of 286 (strong ULA) | 208 / 77 | 212 / 74 | 206 / 80 |

## spectrum2_rfsh_ras

**ZX Spectrum Issue 2: RFSH tied to the lower RAM's RAS through R57.** On issues 1 and 2 the CPU's RFSH pin, with C54 470 pF on it, is joined by R57 330 ohm to the ULA's RAS output, which is the RAS of the eight 4116s (and, through R32, the select of their address multiplexers): each refresh cycle of the CPU pulls RAS low. Two outputs on one net. While RFSH is high and the ULA takes RAS low for the screen, the CPU's pin feeds current into the ULA's output: an NMOS Z80's high is a milliamp or two once C54 has emptied into the ULA, the chip's pad is the 5 V rail behind 90 ohm for as long as RAS is low. The ULA's RAS output is taken as a transistor to ground with a 3k3 pull-up that can sink 30 mA, or only 12 mA: a RAS pulse of 150 ns from the ULA with RFSH high, then RFSH low for a refresh. How low does RAS get in the ULA's pulse and how soon (the 4116 wants 0.8 V), and what do RFSH's edges look like on 470 pF?

Circuit: Sinclair service manual drawing, issue 2 (R57 330R, C54 470 pF on pin 28, R32 330R drawn and 100R listed); later issues have neither part. The ULA's RAS output is not published: that it is a pull-down with a weak pull-up is inferred from the manual's own modification for National RAMs (1k from RAS to +12 V, R57 removed); what it can sink is two guesses. 60 pF on the RAS net

RFSH is tied to the lower RAM's RAS through 330 Ω: can the ULA still pull RAS low against the chip's pad? It depends on the ULA, and that is not published. If its RAS output sinks 30 mA: yes, 0.3 to 0.5 V. If only 12 mA: RAS stays at 0.9 to 1.5 V at the typical and fast corners against the pad's 9 to 13 mA, where an NMOS Z80 lets it under 0.8 V after 60 to 110 ns. Fix: a diode and 1 kΩ in RFSH.

![the circuit simulated](spectrum2_rfsh_ras.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS at a low level by the end of the ULA's pulse (this chip, ULA sinks 12 mA) | 0 | 0 (runt), 0.85 .. 0.85 | 0 (clean), 0.47 .. 0.47 | 0 (runt), 1.52 .. 1.52 |
| RFSH pin on C54 (this chip, ULA sinks 12 mA) | 2 | 2 (clean), 0.09 .. 4.94 | 2 (clean), 0.21 .. 4.27 | 2 (clean), 0.06 .. 5.49 |
| RAS at a low level by the end of the ULA's pulse (this chip, ULA sinks 30 mA) | 0 | 0 (clean), 0.41 .. 0.41 | 0 (clean), 0.33 .. 0.33 | 0 (clean), 0.49 .. 0.49 |
| RFSH pin on C54 (this chip, ULA sinks 30 mA) | 2 | 2 (clean), 0.09 .. 4.93 | 2 (clean), 0.21 .. 4.25 | 2 (clean), 0.06 .. 5.48 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RAS at the end of the ULA's pulse, RFSH high, V (this chip, ULA sinks 12 mA) | 0.85 | 0.47 | 1.52 |
| RAS under 0.8 V after the ULA's edge, ns (this chip, ULA sinks 12 mA) | never | 63.70 | never |
| into the ULA's RAS output through R57, mA, 20 ns into the pulse / at its end (this chip, ULA sinks 12 mA) | 6.2 / 10.0 | 6.2 / 8.7 | 6.2 / 10.3 |
| RAS in the CPU's refresh, V (this chip, ULA sinks 12 mA) | 0.67 | 0.79 | 0.70 |
| RFSH pin falling 90-10 % on C54, ns (this chip, ULA sinks 12 mA) | 111.90 | 200.30 | 72.90 |
| RAS at the end of the ULA's pulse, RFSH high, V (this chip, ULA sinks 30 mA) | 0.41 | 0.33 | 0.49 |
| RAS under 0.8 V after the ULA's edge, ns (this chip, ULA sinks 30 mA) | 15.90 | 13.60 | 18.50 |
| into the ULA's RAS output through R57, mA, 20 ns into the pulse / at its end (this chip, ULA sinks 30 mA) | 12.7 / 10.9 | 11.4 / 8.7 | 13.8 / 12.9 |
| RAS in the CPU's refresh, V (this chip, ULA sinks 30 mA) | 0.67 | 0.79 | 0.70 |
| RFSH pin falling 90-10 % on C54, ns (this chip, ULA sinks 30 mA) | 111.90 | 200.30 | 72.90 |
| RAS at the end of the ULA's pulse, RFSH high, V (NMOS Z80, ULA sinks 12 mA) | 0.37 | 0.29 | 0.49 |
| RAS under 0.8 V after the ULA's edge, ns (NMOS Z80, ULA sinks 12 mA) | 83.40 | 58.50 | 112.50 |
| into the ULA's RAS output through R57, mA, 20 ns into the pulse / at its end (NMOS Z80, ULA sinks 12 mA) | 6.1 / 7.2 | 6.1 / 6.3 | 6.1 / 8.1 |
| RAS in the CPU's refresh, V (NMOS Z80, ULA sinks 12 mA) | 0.79 | 0.70 | 0.90 |
| RAS at the end of the ULA's pulse, RFSH high, V (NMOS Z80, ULA sinks 30 mA) | 0.26 | 0.23 | 0.29 |
| RAS under 0.8 V after the ULA's edge, ns (NMOS Z80, ULA sinks 30 mA) | 15.80 | 13.60 | 18.40 |
| into the ULA's RAS output through R57, mA, 20 ns into the pulse / at its end (NMOS Z80, ULA sinks 30 mA) | 12.5 / 6.4 | 11.3 / 5.7 | 13.6 / 7.1 |
| RAS in the CPU's refresh, V (NMOS Z80, ULA sinks 30 mA) | 0.78 | 0.70 | 0.87 |
| fixes that leave it clean (ULA sinks 12 mA) | 150 Ω in series; diode and 1 kΩ | - | diode and 1 kΩ |

With RFSH high the ULA's RAS output must sink what R57 brings. From the chip's pad that is 9 to 13 mA for as long as RAS is low. From an NMOS Z80 it is mostly C54's charge: as much at first, 6 to 8 mA left at the end of a 150 ns pulse and falling, since the pin's own pull-up gives under 1 mA. A ULA that can sink 30 mA holds RAS at 0.2 to 0.5 V with either. One that can sink only 12 mA gets RAS under 0.8 V after 60 to 110 ns with the NMOS reference; with the chip it does so only at the slow corner (4.5 V) and stays at 0.9 to 1.5 V at the other two. What a Ferranti 5C102 or 5C112 sinks there is not published, hence the verdict. RAS in the CPU's own refresh (0.7 to 0.9 V) is set by the 3k3 taken for the ULA's pull-up, not by the CPU. Issue 3 and later have neither R57 nor C54. On an adapter, a diode and 1 kΩ in RFSH (the pin then pulls high about as weakly as an NMOS pin) lets the 12 mA ULA take RAS to 0.3 to 0.55 V at every corner; 150 Ω in series is enough at the typical corner and not at the fast one (0.9 V).

## spectrum_clock

**ZX Spectrum Issue 3, 2: clock stage TR3 into the CLK pad, with the clock held.** The ULA's phi-CPU-bar (R73 1k to +5 V) drives TR3 (ZTX313) through R24 1k with C67 100 pF across it; the collector, R25 180 ohm to +5 V, is the CPU's clock at 3.5 MHz. Issue 3 and 3B; issue 2 once it has its "mandatory modification" (as built: spectrum2_clock). Two periods, then the ULA holds the clock high for a contended access (three periods), then two more. Into the chip's CLK pad and 15 pF: levels, edges, and one switch of the core's clock per edge.

Circuit: Sinclair service manual drawings, issues 2 (the modification's box), 3 and 3B (TR3, R24, R25, R73, C67); the ULA's output is a model

One core clock per edge from TR3, also while the ULA holds the clock? Yes: full swing, 8 ns rise.

![the circuit simulated](spectrum_clock.circuit.svg)

![spectrum_clock](spectrum_clock.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, six periods and a hold (weak ULA) | 11 | 11 (clean), -0.03 .. 5.09 | 11 (clean), -0.03 .. 4.62 | 11 (clean), -0.02 .. 5.57 |
| core clock, six periods and a hold (strong ULA) | 11 | 11 (clean), -0.03 .. 5.10 | 11 (clean), -0.03 .. 4.61 | 11 (clean), -0.03 .. 5.58 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak ULA) | 0.11 / 5.03 | 0.10 / 4.52 | 0.12 / 5.52 |
| CLK rise 10-90 %, ns (weak ULA) | 8.40 | 8.30 | 8.50 |
| CLK pin low / high, V (strong ULA) | 0.10 / 5.05 | 0.09 / 4.53 | 0.11 / 5.55 |
| CLK rise 10-90 %, ns (strong ULA) | 7.60 | 7.60 | 7.50 |

## spectrum_data_bus

**ZX Spectrum Issue 3, Issue 2, 128K: data bus behind R1-R8: the end of a write, and a write against the video RAM.** The CPU's side of a data line carries the ROM, eight upper RAMs, the edge connector (60 pF taken) and an 8k2 pull-up; R1-R8, 470 ohm, lead to the ULA and the lower RAM (40 pF). First the end of a write: the pad lets go as its image changes (chip_data_release) on this bus, low and high. Then the CPU writes a 1 while a 4116 on the far side drives a 0 for the ULA: the level the ULA reads, the chip against the NMOS reference.

Circuit: Sinclair service manual drawings, issues 2, 3 and 3B, and the 128K's (R1-R8 470R, R9-R16 8k2); capacitances estimated; the 4116's output from its datasheet's 4.2 mA at 0.4 V (the 128K has 4164s there)

Behind R1-R8: extra switching as a write ends, or a wrong level against the video RAM? No. With the RAM driving 0 against the chip's 1 the ULA reads 0.6 to 0.9 V (0.2 V with an NMOS Z80), 6 to 9 mA through the resistor.

![the circuit simulated](spectrum_data_bus.circuit.svg)

![spectrum_data_bus](spectrum_data_bus.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| data line, CPU side, written high | 0 | 0 (clean), 4.73 .. 5.01 | 0 (clean), 4.25 .. 4.50 | 0 (clean), 5.20 .. 5.51 |
| data line, ULA side, written high | 0 | 0 (clean), 4.85 .. 5.00 | 0 (clean), 4.36 .. 4.50 | 0 (clean), 5.34 .. 5.50 |
| data line, CPU side, written low | 0 | 0 (clean), 0.03 .. 0.42 | 0 (clean), 0.04 .. 0.40 | 0 (clean), 0.02 .. 0.46 |
| data line, ULA side, written low | 0 | 0 (clean), 0.03 .. 0.30 | 0 (clean), 0.05 .. 0.29 | 0 (clean), 0.02 .. 0.32 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CPU side pushed down by, V, as the write ends | 0.27 | 0.25 | 0.30 |
| CPU side pushed up by, V, as the write ends | 0.42 | 0.40 | 0.46 |
| ULA side reads a RAM 0 at, V, CPU writing 1 (chip) | 0.79 | 0.62 | 0.94 |
| current through R, mA (chip) | 7.50 | 6.20 | 8.70 |
| ULA side reads a RAM 0 at, V, CPU writing 1 (NMOS reference) | 0.21 | 0.17 | 0.25 |

## spectrum_iorq_gate

**ZX Spectrum Issue 3, Issue 2, 128K: IORQ to the ULA behind R27, with TR6 from A0.** The ULA must see IORQ only for even ports. The CPU's IORQ reaches it through R27 470 ohm, and TR6 (ZTX313), base straight on A0 and collector on +5 V, holds the ULA's side up whenever A0 is high: two CPU pins on one net, and the IORQ pin sinking what TR6 delivers. An I/O cycle at an odd port (the ULA's IORQ must stay high) and at an even one (it must follow), the chip against the NMOS reference. Some issue 2 boards have, in TR6's place, 4k7 from +12 V on A0 and a diode from A0 to the ULA's side, with R27 680 ohm: then the +12 V rail feeds the A0 pin whenever it is high.

Circuit: Sinclair service manual drawings: R27 and TR6 on issues 2 and 3 and the 128K; the box 'alternative to TR6' on the issue 2 drawing. 15 pF on the ULA's side. Issue 2 boards with the 5C102 ULA have a 74LS00 on A14, A15 and RFSH there instead: not simulated

TR6 holds the ULA's IORQ high from A0 while the IORQ pin pulls it down through R27: does it stay high at an odd port? Yes: 3.8 to 4.8 V at the ULA (2.4 to 3.3 V with the NMOS reference), the IORQ pin sinking 7 to 10 mA; at an even port it follows, once each way. With issue 2's diode 3.4 to 4.6 V, and the +12 V rail feeds 1.5 mA back through the A0 pad, lifting the pin 0.03 to 0.11 V over its supply.

![the circuit simulated](spectrum_iorq_gate.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| IORQ at the ULA, this chip, odd port | 0 | 0 (clean), 4.20 .. 5.00 | 0 (clean), 3.73 .. 4.50 | 0 (clean), 4.67 .. 5.50 |
| IORQ at the ULA, this chip, even port | 2 | 2 (clean), -0.00 .. 5.00 | 2 (clean), 0.00 .. 4.50 | 2 (clean), -0.00 .. 5.50 |
| IORQ at the ULA, this chip with issue 2 diode, odd port | 0 | 0 (clean), 4.00 .. 5.00 | 0 (clean), 3.45 .. 4.50 | 0 (clean), 4.56 .. 5.50 |
| IORQ at the ULA, this chip with issue 2 diode, even port | 2 | 2 (clean), -0.00 .. 5.00 | 2 (clean), 0.00 .. 4.50 | 2 (clean), -0.00 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| IORQ at the ULA while the CPU's is low, V (this chip, odd port) | 4.27 | 3.78 | 4.77 |
| into the IORQ pin then, mA (this chip, odd port) | 8.10 | 6.60 | 9.50 |
| IORQ at the ULA while the CPU's is low, V (this chip, even port) | 0.00 | 0.00 | 0.00 |
| into the IORQ pin then, mA (this chip, even port) | 0.00 | 0.00 | 0.00 |
| IORQ at the ULA while the CPU's is low, V (NMOS Z80, odd port) | 2.82 | 2.36 | 3.29 |
| into the IORQ pin then, mA (NMOS Z80, odd port) | 4.90 | 4.10 | 5.70 |
| IORQ at the ULA while the CPU's is low, V (NMOS Z80, even port) | 0.00 | 0.00 | 0.00 |
| into the IORQ pin then, mA (NMOS Z80, even port) | 0.00 | 0.00 | 0.00 |
| IORQ at the ULA while the CPU's is low, V (this chip with issue 2 diode, odd port) | 4.00 | 3.45 | 4.56 |
| into the IORQ pin then, mA (this chip with issue 2 diode, odd port) | 5.50 | 4.40 | 6.40 |
| A0 pin with IORQ high, V (this chip with issue 2 diode, odd port) | 5.11 | 4.53 | 5.57 |
| from the +12 V rail into the A0 pin then, mA (this chip with issue 2 diode, odd port) | 1.50 | 1.60 | 1.40 |
| IORQ at the ULA while the CPU's is low, V (this chip with issue 2 diode, even port) | 0.00 | 0.00 | 0.00 |
| into the IORQ pin then, mA (this chip with issue 2 diode, even port) | 0.00 | 0.00 | 0.00 |
| A0 pin with IORQ high, V (this chip with issue 2 diode, even port) | 0.13 | 0.23 | 0.08 |
| from the +12 V rail into the A0 pin then, mA (this chip with issue 2 diode, even port) | 2.50 | 2.50 | 2.50 |

## spectrum_upper_ram

**ZX Spectrum Issue 3, 2: upper RAM's RAS, address select and CAS through an opcode fetch.** The upper 32K gets all its strobes from the CPU's pins: RAS is MREQ through IC23 (74LS32); the address multiplexers' select is IC23's OR of MREQ delayed by R71 / C63 (220 ohm, 47 pF) and IC24's NAND of A15 with the NAND of WR and RD; CAS is IC23's OR of RAS and the select delayed by R70 / C64 (220 ohm, 100 pF). An opcode fetch from the upper RAM at 3.5 MHz and its refresh with A15 low: A15 rises, MREQ and RD fall on one clock edge, MREQ and RD rise as A15 falls on another, then MREQ's refresh pulse. RAS must fall and rise twice, the select and CAS once; and the select must leave the row address on the RAMs long enough after RAS.

Circuit: Sinclair service manual drawings, issues 2 and 3, and Fig. 1.2 (IC23 74LS32, IC24 74LS00, R70, R71, C63, C64 100 pF; IC15-IC22 4532 / 3732). The issue 2 drawing has RAS and CAS crossed at the RAMs, taken as a slip of the pen; C64 is overstruck on the 3B drawing and 180 pF from issue 4. Gate delays 10 ns; capacitances of the RAS and CAS lines are assumptions

MREQ, RD and A15 change on one clock edge: a sliver on RAS, the address select or CAS? No: RAS switches twice a fetch, the select and CAS once. The select follows RAS by 26 to 29 ns, CAS the select by 44 to 50 ns.

![the circuit simulated](spectrum_upper_ram.circuit.svg)

![spectrum_upper_ram](spectrum_upper_ram.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS | 4 | 4 (clean), 0.02 .. 4.93 | 4 (clean), 0.02 .. 4.43 | 4 (clean), 0.02 .. 5.42 |
| address select | 2 | 2 (clean), 0.01 .. 4.91 | 2 (clean), 0.01 .. 4.41 | 2 (clean), 0.01 .. 5.40 |
| CAS | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| select falls after RAS (the row address stays that long, and the multiplexers' delay), ns | 27.50 | 26.20 | 28.70 |
| CAS falls after the select, ns | 46.90 | 43.90 | 49.60 |
| CAS through the refresh, lowest, V | 3.57 | 2.91 | 4.09 |

## spectrum_nmi_release

**ZX Spectrum Issue 3, Issue 2, 128K, +2A: NMI let go on its 10k pull-up while MREQ falls beside it.** NMI on a Spectrum is R28, 10k to +5 V, the CPU pin and the edge connector: whatever pulls it low (a snapshot button, an interface's open collector) lets it rise on that resistor, about 20 mV a nanosecond through the pad's threshold. If the chip's MREQ pin falls just then, capacitance between the two tracks takes the line back down. Sixteen copies of the line (15 pF), let go 4 ns apart around that MREQ edge, with 1, 2 and 4 pF to MREQ (and 8 pF, to find where an NMOS Z80 gives in): does the NMI pad's core side fall a second time, and has the chip's falling-edge sampler seen it high first (OpenSTA: when that sampler takes the pad)? That is a second NMI from one press. Then the same board with an NMOS Z80 in the chip's place: its MREQ pin the reference driver, its NMI input the die's own circuit.

Circuit: Sinclair and Amstrad service manual drawings: NMI is 10k to +5 V, the CPU pin and the edge connector on every one of these boards (R28; R1 on the +2A); the coupling capacitance is not on any drawing: 1 to 4 pF is a guess at two tracks that run from the CPU to the edge connector (pins 17 and 19, HALT between them). The NMOS Z80's NMI input is the die's switch-level netlist (the one perfectz80 simulates): two inverters, a stage that passes a low only once it has lasted, and two latches that take NMI by its edge, without a clock. That netlist has no device sizes: a depletion-load process of the time is assumed, with a 1.4 V threshold; so built it takes a clean edge after 45 ns and catches a low pulse from 30 ns (the datasheet promises 80 ns)

NMI rises slowly on its 10 kΩ pull-up; MREQ falling on the next track pulls it back: a second NMI? Yes, from 2 pF between the tracks (a window of 8 to 12 ns of release timing, typical and fast corners); never at 1 pF. An NMOS Z80, its NMI input rebuilt from the die's netlist with assumed sizes, does so only from 4 pF up. The coupling is a guess. Fix: a Schmitt pad on NMI, or 2.2 kΩ in the pull-up's place.

![the circuit simulated](spectrum_nmi_release.circuit.svg)

![spectrum_nmi_release](spectrum_nmi_release.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMIs from one release, 2 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |
| NMIs from one release, 4 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |
| NMIs from one release, 8 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI line taken down by, V (1 pF) | 0.11 | 0.04 | 0.17 |
| release timings that give the pad's core side a second falling edge, ns wide (1 pF) | 0.00 | 0.00 | 8.00 |
| of those seen high first, a second NMI, ns wide (1 pF) | 0.00 | 0.00 | 0.00 |
| core side low for, ns (1 pF) | - | - | 4.6 to 11.6 |
| MREQ pin falls by (this chip) | 5.0 V in 7.1 ns | 4.5 V in 12.2 ns | 5.5 V in 4.7 ns |
| NMI line taken down by, V (2 pF) | 0.33 | 0.22 | 0.42 |
| release timings that give the pad's core side a second falling edge, ns wide (2 pF) | 16.00 | 8.00 | 16.00 |
| of those seen high first, a second NMI, ns wide (2 pF) | 8.00 | 0.00 | 12.00 |
| core side low for, ns (2 pF) | 5.9 to 22.6 | 8.1 to 18.0 | 7.5 to 20.8 |
| NMI line taken down by, V (4 pF) | 0.73 | 0.57 | 0.87 |
| release timings that give the pad's core side a second falling edge, ns wide (4 pF) | 36.00 | 36.00 | 28.00 |
| of those seen high first, a second NMI, ns wide (4 pF) | 28.00 | 24.00 | 24.00 |
| core side low for, ns (4 pF) | 18.7 to 48.4 | 8.8 to 47.1 | 24.8 to 45.8 |
| NMI line taken down by, V (8 pF) | 1.35 | 1.11 | 1.56 |
| release timings that give the pad's core side a second falling edge, ns wide (8 pF) | 36.00 | 48.00 | 28.00 |
| of those seen high first, a second NMI, ns wide (8 pF) | 28.00 | 36.00 | 24.00 |
| core side low for, ns (8 pF) | 68.9 to 93.0 | 58.7 to 93.3 | 72.2 to 89.9 |
| NMI line taken down by, V (NMOS Z80, 1 pF) | 0.04 | 0.04 | 0.03 |
| release timings at which it takes an NMI again, ns wide (NMOS Z80, 1 pF) | 0.00 | 0.00 | 0.00 |
| MREQ pin falls by (NMOS Z80) | 3.8 V in 10.2 ns | 3.3 V in 9.5 ns | 4.3 V in 10.9 ns |
| NMI line taken down by, V (NMOS Z80, 2 pF) | 0.20 | 0.18 | 0.21 |
| release timings at which it takes an NMI again, ns wide (NMOS Z80, 2 pF) | 0.00 | 0.00 | 0.00 |
| NMI line taken down by, V (NMOS Z80, 4 pF) | 0.50 | 0.45 | 0.55 |
| release timings at which it takes an NMI again, ns wide (NMOS Z80, 4 pF) | 4.00 | 0.00 | 0.00 |
| NMI line taken down by, V (NMOS Z80, 8 pF) | 0.97 | 0.86 | 1.08 |
| release timings at which it takes an NMI again, ns wide (NMOS Z80, 8 pF) | 40.00 | 44.00 | 40.00 |
| fixes that leave it clean (2 pF) | Schmitt pad; 150 Ω in series; 2.2 kΩ pull-up | - | Schmitt pad; 2.2 kΩ pull-up |
| fixes that leave it clean (4 pF) | 2.2 kΩ pull-up; Schmitt pad + 150 Ω in series; Schmitt pad + diode and 1 kΩ | Schmitt pad; 2.2 kΩ pull-up | 2.2 kΩ pull-up; Schmitt pad + 150 Ω in series + diode and 1 kΩ |
| fixes that leave it clean (8 pF) | Schmitt pad + 2.2 kΩ pull-up; 150 Ω in series + 2.2 kΩ pull-up | 2.2 kΩ pull-up | Schmitt pad + 150 Ω in series + 2.2 kΩ pull-up; Schmitt pad + diode and 1 kΩ + 2.2 kΩ pull-up; 150 Ω in series + diode and 1 kΩ + 2.2 kΩ pull-up |

Found by a ChatGPT review of this chip and reproduced here. The chip takes NMI as the NMOS Z80 does, in a flip-flop clocked by the pin, so a dip of a few nanoseconds counts once a sampler has seen the pin high (nmi_window.py); and its input pad has no hysteresis. The line rises 20 mV a nanosecond and MREQ's edge takes it down by 0.04 to 0.17 V with 1 pF between them, 0.2 to 0.4 V with 2 pF and 0.6 to 0.9 V with 4 pF. With 1 pF no release timing gives a second NMI. With 2 pF a window of 8 to 12 ns of release timing does at the typical and fast corners, none at the slow one; with 4 pF one of 24 ns or more at every corner. MREQ falls every 600 ns or so while a program runs, so that is one or two releases in a hundred at 2 pF, if nothing else falls beside NMI. The coupling is a guess: the tracks have not been measured. With 8 pF, twice the guess, the window is 24 to 36 ns. An NMOS Z80 on the same board is less exposed, as far as it can be modelled: its MREQ pin swings 3.3 to 4.3 V in about 10 ns and takes the line down half as far (0.2 V with 2 pF), and its input wants a low to last before it passes it on. It takes no second NMI with 1 or 2 pF at any corner, with 4 pF in one 4 ns step of release timing at the typical corner only, and with 8 pF over 40 ns: it gives in at about twice the coupling. Its device sizes are assumed, so that factor is an indication, not a measurement. Only a board that lets NMI rise on the pull-up is exposed (a button, an open collector); a totem-pole output is not. Of the fixes tried, at the 2 pF guess a Schmitt pad on NMI or a 2.2 kΩ pull-up in R28's place each removes it at every corner; 150 Ω in series with MREQ does at the typical and slow corners and not at the fast one; the diode and 1 kΩ does nothing here, since MREQ still falls through the diode at the pad's full speed. With 4 pF the pull-up alone still does, and the Schmitt pad needs both adapter parts beside it; with 8 pF it takes the pull-up and any two of the other three.

## spectrum128_upper_ram

**ZX Spectrum 128K: upper RAM's RAS and CAS from the ZX8401 through an opcode fetch.** One Mullard chip, the ZX8401, makes the strobes of the RAM above 8000h (it came with issue 5 of the 48K board, in place of six 74LS). RAS is MREQ through two 74LS04 inverters. That RAS, through R88 1k with R89 8k2 to +5 V and C103 25 pF, is the chip's "delayed MREQ"; the chip also takes MREQ and RD straight from the CPU, A15 through the PAL and WR through two more inverters, and gives CAS onto 180 pF (C105) and the eight RAMs. C103 is on the drawing; the 48K's parts list has it "not used" and a third party reports it not fitted on the 128K: both are run. The same opcode fetch and refresh as spectrum_upper_ram: RAS must fall and rise twice, CAS once, and CAS must come late enough after RAS for the row address.

Circuit: Spectrum 128 schematic (IC27 ZX8401, IC28 74LS04, R88, R89, C103, C105), which is the 48K issue 6A's on these parts but for the PAL; the grey +2 has the same as R68, R69, C61, C80. What is inside the ZX8401 is J. L. Novellon's reconstruction from the issue 4 and 5 drawings, not Mullard's; its gates are taken as 10 ns each and its outputs as LS-TTL; without C103, 6 pF of pin and track; the PAL as 25 ns

The ZX8401 makes CAS from MREQ, RD, A15 and a delayed MREQ: a sliver on RAS or CAS? No: RAS falls and rises twice, CAS once. CAS follows RAS by 65 to 75 ns with C103 and by 37 to 40 ns without; the row address stays 47 to 55 ns, or 18 to 20 ns. All with 10 ns taken for each gate inside the ZX8401.

![the circuit simulated](spectrum128_upper_ram.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS (with C103) | 4 | 4 (clean), 0.02 .. 5.00 | 4 (clean), 0.02 .. 4.50 | 4 (clean), 0.02 .. 5.50 |
| CAS (with C103) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| RAS (without C103) | 4 | 4 (clean), 0.02 .. 5.00 | 4 (clean), 0.02 .. 4.50 | 4 (clean), 0.02 .. 5.50 |
| CAS (without C103) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| address select (inside the ZX8401) falls after RAS: the row address stays that long, ns (with C103) | 50.80 | 46.70 | 54.70 |
| CAS falls after RAS, ns (with C103) | 69.80 | 64.80 | 74.60 |
| delayed MREQ, low level, V (with C103) | 0.56 | 0.50 | 0.62 |
| CAS through the refresh, lowest, V (with C103) | 3.56 | 3.04 | 4.06 |
| address select (inside the ZX8401) falls after RAS: the row address stays that long, ns (without C103) | 19.40 | 18.50 | 20.30 |
| CAS falls after RAS, ns (without C103) | 38.50 | 36.70 | 40.20 |
| delayed MREQ, low level, V (without C103) | 0.56 | 0.50 | 0.62 |
| CAS through the refresh, lowest, V (without C103) | 3.56 | 3.04 | 4.06 |

## spectrum128_ay

**ZX Spectrum 128K: sound chip's BDIR behind R124 and D27 at the end of a register read.** The AY-3-8912's BDIR is RD through R124 470 ohm, held down by D27 (1N4148) into the PAL's PSG output: a diode-resistor AND (BC1 is the same from A14 with R125 and D26). While a register is read RD is low and PSG high. At the end RD and IORQ rise from one clock edge, and PSG falls one PAL delay (25 ns taken) after IORQ: until then BDIR follows RD up. On the AY that is BDIR = BC1 = 1, 'latch address', with the register's own value on the bus. The chip's RD pad against the NMOS reference: how high BDIR gets and for how long, and where BDIR rests afterwards (RD high, PSG low, the current through R124 and D27).

Circuit: Spectrum 128 schematic (R124, R125 470R; D26, D27 1N4148; PAL PSG); the PAL's delay and output, the AY's 10 pF and RD's other loads (40 pF) are estimates

RD reaches BDIR through R124, and the PAL pulls it down one delay late: a BDIR pulse after every register read? Yes: BDIR goes to 3.4 to 5.0 V, over 2.0 V for 15 to 20 ns (under 1.7 V with the NMOS reference), and rests at 0.8 V. What the AY does with it is not known. No fix removes it: 150 Ω in series plus a diode and 1 kΩ in RD keeps it under 2.0 V, as an NMOS Z80 does.

![the circuit simulated](spectrum128_ay.circuit.svg)

![spectrum128_ay](spectrum128_ay.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| BDIR as the read ends (chip) | 0 | 1 (double), -0.00 .. 4.34 | 2 (double), 0.00 .. 3.44 | 1 (double), 0.00 .. 5.03 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RD at rest, V (chip) | 4.33 | 3.56 | 5.00 |
| BDIR at the end of a read, highest, V (chip) | 4.34 | 3.44 | 5.03 |
| BDIR over 2.0 V for, ns (chip) | 18.00 | 15.10 | 19.60 |
| BDIR at rest (RD high, PSG low), V (chip) | 0.83 | 0.79 | 0.87 |
| current out of RD at rest, mA (chip) | 7.50 | 5.90 | 8.80 |
| RD at rest, V (NMOS reference) | 1.35 | 1.17 | 1.56 |
| BDIR at the end of a read, highest, V (NMOS reference) | 1.48 | 1.37 | 1.62 |
| BDIR over 2.0 V for, ns (NMOS reference) | 0 | 0 | 0 |
| BDIR at rest (RD high, PSG low), V (NMOS reference) | 0.64 | 0.62 | 0.66 |
| current out of RD at rest, mA (NMOS reference) | 1.50 | 1.20 | 1.90 |
| fixes that leave it clean | none of those tried | none of those tried | none of those tried |

The board makes this pulse with any Z80: the question is its height. The chip's pad takes BDIR to the rail for the PAL's delay. The reference driver gets it to the figure given, but it is too weak a reference here: it cannot hold RD itself at a TTL high against R124 and D27 (RD at rest), which every NMOS Z80 in a working Spectrum 128 does, so a real NMOS part makes a higher pulse than the reference's and the difference to the chip is smaller than these figures. The AY's datasheet asks for strobes hundreds of nanoseconds long; a pulse of one PAL delay is far outside what it promises to act on or to ignore. At rest the chip holds RD at the supply and R124 passes the current given into the PAL, with BDIR at about 0.8 V, the limit of a TTL low. BC1 does the same from A14. No fix tried removes the pulse, since the board makes it. 150 Ω in series with RD lowers it to 3.0 to 4.1 V, still over 2.0 V; a diode and 1 kΩ lowers it to 1.8 to 2.05 V, and both together to 1.7 to 1.95 V, under 2.0 V at every corner like the reference's. The price of the diode and 1 kΩ: RD then rests at 1.8 to 2.2 V while PSG is low, at the limit of a TTL high for everything else that reads RD.

## plus2a_clock

**ZX Spectrum +2A: clock from the gate array through R45 into the CLK pad.** On the +2A (and the +3, one board) the gate array's clock output reaches the CPU's pin through R45 47 ohm and nothing else. The same clock with a hold, at 3.55 MHz, into the chip's CLK pad and 15 pF.

Circuit: Amstrad Spectrum +3 / +2A service manual, Z70830 (gate array pin 87, R45 47R); the gate array's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken

One core clock per edge from the gate array through R45? Yes: full swing, 4 to 8 ns rise.

![the circuit simulated](plus2a_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, seven periods and a hold (weak gate array) | 12 | 12 (clean), -0.03 .. 5.08 | 12 (clean), -0.03 .. 4.61 | 12 (clean), -0.03 .. 5.56 |
| core clock, seven periods and a hold (strong gate array) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.61 | 12 (clean), -0.03 .. 5.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak gate array) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (weak gate array) | 8.00 | 8.10 | 8.00 |
| core clock low / high, ns of 282 (weak gate array) | 138 / 144 | 138 / 144 | 138 / 144 |
| CLK pin low / high, V (strong gate array) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (strong gate array) | 4.40 | 4.40 | 4.40 |
| core clock low / high, ns of 282 (strong gate array) | 139 / 142 | 140 / 142 | 139 / 143 |

## plus2a_int_wait

**ZX Spectrum +2A: INT and WAIT pulled low by the gate array through diodes.** On the +2A the gate array does not drive INT and WAIT: each has a pull-up (R5 10k on INT, R6 1k on WAIT) and a 1N4148 from the CPU's pin to the gate array's output, so that the expansion connector can pull them too. The CPU's pin never sees less than the gate array's low plus a diode, and rises on the resistor when the gate array lets go. One low pulse on each, with 25 pF of pin, track and connector: the low level at the pin, and whether the pad's core side falls and rises once.

Circuit: Amstrad Spectrum +3 / +2A service manual, Z70830 (R5, R6, D3, D4; gate array pins 88 and 89); the gate array's output is taken as 50 ohm to ground

The gate array pulls INT and WAIT low through diodes: a low enough level, and one edge each way? Yes for this chip, one edge each way. INT rests at 0.57 V, WAIT at 0.83 to 0.89 V: over a TTL low of 0.8 V, and the pad reads a low up to 1.4 V. Let go, INT is seen high after 25 to 32 ns on its 10 kΩ.

![the circuit simulated](plus2a_int_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| INT pad, core side | 2 | 2 (clean), -0.01 .. 5.07 | 2 (clean), -0.02 .. 4.59 | 2 (clean), -0.01 .. 5.54 |
| WAIT pad, core side | 2 | 2 (clean), -0.03 .. 5.06 | 2 (clean), -0.03 .. 4.58 | 2 (clean), -0.02 .. 5.54 |

| Figure | tt | ss | ff |
|---|---|---|---|
| INT pin held low at, V | 0.57 | 0.57 | 0.58 |
| INT: core side high after the gate array lets go, ns | 28.10 | 31.50 | 24.50 |
| the pad takes its pin as high from, V (INT's slow rise) | 1.50 | 1.44 | 1.55 |
| WAIT pin held low at, V | 0.86 | 0.83 | 0.89 |
| WAIT: core side high after the gate array lets go, ns | 2.90 | 3.80 | 2.40 |

## plus2a_printer_latch

**ZX Spectrum +2A: printer latch IC14 clocked by the gate array at the end of an I/O write.** The +2A's printer port is IC14 (74HCT273) on the data bus, clocked by the gate array's PRNT output. If PRNT ends with the write, as such strobes do, the latch takes the bus one gate array delay after IORQ and WR rise and relies on the CPU holding its data, as on the CPC464. At 3.55 MHz: how long is the data still there when the latch's clock arrives, against the 5 ns taken for the 74HCT273?

Circuit: Amstrad Spectrum +3 / +2A service manual, Z70830 and the +2B's sheet (IC14 74HCT273, clock from gate array pin 34 PRNT, D inputs straight from the bus). PRNT's polarity and timing are not given anywhere: the end of IORQ or WR plus 30 ns is an assumption

IC14 takes the data bus when the gate array's strobe ends, after the write: is the data still there? Yes: the latch's clock comes 43 to 58 ns after the clock edge that ends the write and the data stays another 99 to 102 ns; the latch needs 5. When the strobe ends is assumed, it is not on the drawing.

![the circuit simulated](plus2a_printer_latch.circuit.svg)

![plus2a_printer_latch](plus2a_printer_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 47.70 | 58.00 | 43.00 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 101.60 | 99.40 | 102.20 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 47.70 | 58.00 | 43.00 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 101.70 | 99.50 | 102.20 |

## santaka_clock

**Santaka-002 (ZX Spectrum clone): clock from a PLA's open-collector output on its pull-up into the CLK pad.** This clone makes its video timing, and the CPU's clock with it, in three programmed logic arrays. The CPU's pin is wired straight to output Y8 of one of them, D14, an open-collector output with pull-up R18; the same node goes back into the PLA as an input, to the edge connector and to a test point. The rising edge is the resistor's. The factory drawing prints no values: 330 ohm and 1 kohm are tried. At 3.5 MHz into the chip's CLK pad with 15 pF and 30 pF more.

Circuit: Santaka-002 factory drawing ЦЮ5.195.048, sheet 31 (D14 pin 10, R18, D19 pin 6, X1.8 Б28); no resistor value and no part type is printed on it. The PLA's output is a model of a bipolar open collector: 25 ohm

A PLA's open-collector output on a pull-up whose value the drawing does not give: one core clock per edge? Yes with 330 Ω and with 1 kΩ. The rising edge is the resistor's: with 1 kΩ the core's high half shrinks to 119 to 124 ns of 286.

![the circuit simulated](santaka_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (R18 330 Ω) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.57 |
| core clock over 3 periods (R18 1 kΩ) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (R18 330 Ω) | 0.35 / 5.00 | 0.32 / 4.49 | 0.39 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (R18 330 Ω) | 37.10 | 37.00 | 37.00 |
| core clock low / high, ns of 286 (R18 330 Ω) | 148 / 137 | 149 / 136 | 147 / 138 |
| CLK pin low / high, V (R18 1 kΩ) | 0.12 / 4.68 | 0.11 / 4.21 | 0.13 / 5.16 |
| CLK rise, 10-90 % of its swing, ns (R18 1 kΩ) | 89.40 | 89.50 | 89.40 |
| core clock low / high, ns of 286 (R18 1 kΩ) | 164 / 121 | 167 / 119 | 162 / 124 |

## santaka_reset

**Santaka-002 (ZX Spectrum clone): RESET on a bare resistor and capacitor.** R26 to +5 V, the electrolytic C3 to ground and the reset button across it: the node goes to the CPU's pin and the edge connector with no gate. As on the Master System: the ramp after power-on or after the button is let go, shortened to 20 us, with a 3.5 MHz sine of 0.3 V peak to peak between the board and the pad; the Schmitt pad's core side should rise once.

Circuit: Santaka-002 factory drawing ЦЮ5.195.048, sheet 31 (R26, C3, S1; values not printed); the noise is an assumption

RESET is a bare resistor and capacitor: does the pad's core side rise once? Yes, once, when the pin passes 1.5 to 1.6 V. A plain input pad in its place would switch 9 to 11 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated.

![the circuit simulated](santaka_reset.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RESET pad's core side while the reset capacitor charges | 1 | 1 (clean), -0.02 .. 5.01 | 1 (clean), -0.03 .. 4.51 | 1 (clean), -0.01 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RESET level where the core side rises, V | 1.61 | 1.52 | 1.62 |
| the core side switches, times | 1 | 1 | 1 |
| with a plain input pad (in_c) in its place, times | 9 | 11 | 9 |

## santaka_port_fe

**Santaka-002 (ZX Spectrum clone): border and sound latch D66 clocked by the end of a write to port FE.** Port FE is A0 low with IORQ; nothing else is decoded. The latch D66 that holds the border colour and the sound bits is clocked by WR or the inverted port select: WR through two OR gates (one used as a buffer), the select through a buffer, a NOR and an inverter, all at their slowest. At 3.5 MHz: how long is the data still there when the latch's clock arrives, against 5 ns?

Circuit: Santaka-002 factory drawing ЦЮ5.195.048, sheets 31 and 32 (D24, D27.2, D11.6, D26.4, D66); part types are not printed: by their pinouts D24 and D26 are 74LS32s, D27 a 74LS02, D11 a 74LS04, D66 a 74LS174

The border and sound latch is clocked by WR after two gates as the write ends: is the data still there? Yes: for 83 to 87 ns after the latch's clock; 5 ns is taken as its need.

![the circuit simulated](santaka_port_fe.circuit.svg)

![santaka_port_fe](santaka_port_fe.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 65.00 | 75.80 | 60.00 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 86.10 | 83.40 | 87.10 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 65.00 | 75.80 | 60.00 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 86.20 | 83.50 | 87.10 |

## pentagon_clock

**Pentagon 128K: clock from a 74ALS04 with only 10 kohm to +5 V into the CLK pad.** 14 MHz is divided by four and an inverter of the oscillator's own package, a 74ALS04, drives the CPU's pin: no series resistor, no transistor, and a pull-up of 10 kohm that lifts little. The same net is the data input of the register that times the RAM. This board never stops or stretches the clock. A TTL output's high level rests two diode drops under the supply. At 3.5 MHz into the chip's CLK pad with 15 pF and 15 pF more: is that level enough for the pad?

Circuit: "Pentagon-128" schematic album, S. V. Gushchin, SKS, Moscow 1994, part 2 (DD2, DD1 pin 8, one of R18-R22 10k); a publisher's drawing, no factory one exists. The ALS output is a model

A 74ALS04 with only 10 kΩ to +5 V: its high level stays a volt under the supply. Enough for the pad? Yes: the pin swings from 0 V to 1.0 V under the supply (3.5 to 4.5 V) and the Schmitt pad gives one core clock per edge, the halves within 6 ns of each other. The output's high level is the model's.

![the circuit simulated](pentagon_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.02 / 3.99 | 0.02 / 3.49 | 0.02 / 4.49 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 21.90 | 33.20 | 17.40 |
| core clock low / high, ns of 286 (as drawn) | 145 / 140 | 146 / 140 | 145 / 141 |

## pentagon_reset

**Pentagon 128K: RESET on a bare 10 kohm and 10 uF.** A 10 kohm pull-up and C8 10 uF to ground, with the reset button across the capacitor through the edge connector: the node goes to the CPU's pin, the paging latch and the disk interface with no gate and no diode. As on the Master System: the ramp after power-on or after the button is let go, shortened to 20 us, with a 3.5 MHz sine of 0.3 V peak to peak between the board and the pad; the Schmitt pad's core side should rise once.

Circuit: "Pentagon-128" schematic album, SKS 1994, part 1 (C8 10 uF, pull-up 10k, DD62 pin 1); the noise is an assumption

RESET sits on a bare 10 kΩ and 10 µF: does the core see one edge as the capacitor charges? Yes, once, when the pin passes 1.5 to 1.6 V. A plain input pad in its place would switch 9 to 11 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated.

![the circuit simulated](pentagon_reset.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RESET pad's core side while the reset capacitor charges | 1 | 1 (clean), -0.02 .. 5.01 | 1 (clean), -0.03 .. 4.51 | 1 (clean), -0.01 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RESET level where the core side rises, V | 1.61 | 1.52 | 1.62 |
| the core side switches, times | 1 | 1 | 1 |
| with a plain input pad (in_c) in its place, times | 9 | 11 | 9 |

## pentagon_dos_latch

**Pentagon 128K: the TR-DOS latch: set by M1, MREQ and the address as a fetch ends.** A latch (DD76.2, a 74ALS74 used for its preset and clear alone) pages the disk system's ROM in when an opcode is fetched from 3Dxxh, and out again when one is fetched from RAM: its preset is M1 or MREQ, ORed with "the address is under 4000h", three 74ALS gates deep, with C20 270 pF on the last. When a fetch from the ROM ends, M1 and MREQ rise and the address becomes the refresh address from one clock edge; with 40h or more in the I register (any program with an interrupt table) A14 or A15 rises just then. If the address won, the preset would dip and the disk ROM would be paged out under its own code. The address has one gate more to pass than M1. With the pins as timed, and with the address at its earliest, the others at their latest and fast gates (3 ns for 5).

Circuit: "Pentagon-128" schematic album, SKS 1994, part 7 (DD77 1533ЛЛ1, DD84.5, DD82.2, DD76.2 pin 10, C20 270 pF); 74ALS delays are typicals

The TR-DOS latch is preset by M1, MREQ and the address; as a fetch from the disk ROM ends the refresh address may raise A14 while the others leave. A dip? No. A14 is high 0.5 to 2.2 ns after M1 and has one gate more to pass: the preset, with 270 pF on it, does not move.

![the circuit simulated](pentagon_dos_latch.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| the latch's preset (pins as timed) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| the latch's preset (A14 earliest, M1 and MREQ latest, fast gates) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| A14 is high after M1 is, by ns; negative: before (pins as timed) | 1.30 | 2.20 | 0.90 |
| the latch's preset, lowest, V (pins as timed) | 4.11 | 3.67 | 4.56 |
| A14 is high after M1 is, by ns; negative: before (A14 earliest, M1 and MREQ latest, fast gates) | 0.80 | 1.30 | 0.50 |
| the latch's preset, lowest, V (A14 earliest, M1 and MREQ latest, fast gates) | 4.11 | 3.67 | 4.56 |

## pentagon_ay_strobes

**Pentagon 128K: the sound chip's BDIR and BC1: plain gates on IORQ, WR and M1.** On Sinclair's 128K RD reaches the sound chip's BDIR through a resistor, and a pulse comes out after every register read. The Pentagon's sound chip, an addition in the same album, is decoded by gates alone: IORQ with A15, A13 and A1 makes a select two 74ALS gates deep, BDIR is that select NORed with WR, BC1 the same select NORed with A14 and M1, and RD is not used at all. IORQ and WR fall from one clock edge and rise from another. BDIR and BC1 should each rise once as a write to port FFFDh begins and fall once as it ends; and BC1 high without BDIR, which the chip reads as "put a register on the bus", should stay far shorter than the chip can answer. With IORQ's pad at its earliest and WR's at its latest as the write begins, the other way round as it ends; gates of 5 ns (typical) and 3 ns.

Circuit: "Pentagon-128" schematic album, SKS 1994, addition 1 (DD104 1533ЛА3, DD105 1533ЛЕ1, AY-3-8910 pins 27 and 29); 74ALS delays are typicals

Sinclair's 128K lets RD onto the sound chip's BDIR and gets a pulse after every read. Does the Pentagon's decoder, plain gates on IORQ, WR and M1, do anything like it? No. RD is not in it. BDIR and BC1 each rise once as a write begins and fall once as it ends. As it ends BC1 outlasts BDIR by 7 to 12 ns, two gates' worth and the board's own: far less than the chip takes to answer a read.

![the circuit simulated](pentagon_ay_strobes.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| BDIR (a write begins, gates 5 ns) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.12 | 1 (clean), 0.00 .. 4.13 |
| BC1 (a write begins, gates 5 ns) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.12 | 1 (clean), 0.00 .. 4.13 |
| BDIR (a write begins, gates 3 ns) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.13 | 1 (clean), 0.00 .. 4.13 |
| BC1 (a write begins, gates 3 ns) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.13 | 1 (clean), 0.00 .. 4.13 |
| BDIR (a write ends, gates 5 ns) | 1 | 1 (clean), 0.00 .. 4.11 | 1 (clean), 0.00 .. 3.67 | 1 (clean), 0.00 .. 4.56 |
| BC1 (a write ends, gates 5 ns) | 1 | 1 (clean), 0.00 .. 4.11 | 1 (clean), 0.00 .. 3.67 | 1 (clean), 0.00 .. 4.56 |
| BDIR (a write ends, gates 3 ns) | 1 | 1 (clean), 0.00 .. 4.11 | 1 (clean), 0.00 .. 3.67 | 1 (clean), 0.00 .. 4.56 |
| BC1 (a write ends, gates 3 ns) | 1 | 1 (clean), 0.00 .. 4.11 | 1 (clean), 0.00 .. 3.67 | 1 (clean), 0.00 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| BC1 is high without BDIR for, ns (a write begins, gates 5 ns) | 0.00 | 0.00 | 0.00 |
| BC1 is high without BDIR for, ns (a write begins, gates 3 ns) | 0.00 | 0.00 | 0.00 |
| BC1 is high without BDIR for, ns (a write ends, gates 5 ns) | 11.70 | 12.30 | 11.40 |
| BC1 is high without BDIR for, ns (a write ends, gates 3 ns) | 7.60 | 8.20 | 7.40 |

## sam_clock

**Sam Coupé: 6 MHz straight from the ASIC into the CLK pad.** The ASIC makes the CPU's clock from a 24 MHz crystal and wires it to the CPU's pin with nothing between; the same net runs to pin 15C of the expansion connector. At 6 MHz, the fastest clock of the set, with a hold, into the chip's CLK pad with 15 pF and 15 pF more for the connector.

Circuit: MGT drawing 100889 rev. C, sheet 1 (Z7 pin 72 CPUCLK to Z6 pin 6, CON3 15C); the ASIC's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken

One core clock per edge at 6 MHz, straight from the ASIC? Yes: rail to rail, 4 to 10 ns rise; the low half is 79 to 82 ns of 167.

![the circuit simulated](sam_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, seven periods and a hold (weak ASIC) | 12 | 12 (clean), -0.03 .. 5.08 | 12 (clean), -0.03 .. 4.60 | 12 (clean), -0.02 .. 5.56 |
| core clock, seven periods and a hold (strong ASIC) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.62 | 12 (clean), -0.03 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak ASIC) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (weak ASIC) | 9.50 | 9.50 | 9.50 |
| core clock low / high, ns of 167 (weak ASIC) | 80 / 87 | 80 / 87 | 79 / 88 |
| CLK pin low / high, V (strong ASIC) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (strong ASIC) | 3.90 | 3.90 | 3.90 |
| core clock low / high, ns of 167 (strong ASIC) | 82 / 85 | 82 / 85 | 82 / 85 |

## sam_reset

**Sam Coupé: RESET on a bare 10 kohm and 47 uF.** R9 10 kohm to +5 V and C4 47 uF to ground are the reset circuit, with the reset button straight across the capacitor; the node goes to the CPU, the ASIC and the disk drives with no gate between. After power-on, or after the button is let go, the pin sees a ramp with a time constant of half a second while the clock runs. As on the Master System: the ramp, shortened to 20 us, with a 6 MHz sine of 0.3 V peak to peak between the board and the pad; the Schmitt pad's core side should rise once.

Circuit: MGT drawing 100889 rev. C (R9 10K, C4 47 uF, SW2); the noise is an assumption

RESET is a bare 10 kΩ and 47 µF, a ramp of half a second with the clock running: does the pad's core side rise once? Yes, once, when the pin passes 1.5 to 1.7 V. A plain input pad in its place would switch 13 to 17 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated.

![the circuit simulated](sam_reset.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RESET pad's core side while the reset capacitor charges | 1 | 1 (clean), -0.02 .. 5.01 | 1 (clean), -0.02 .. 4.50 | 1 (clean), -0.02 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RESET level where the core side rises, V | 1.59 | 1.51 | 1.65 |
| the core side switches, times | 1 | 1 | 1 |
| with a plain input pad (in_c) in its place, times | 15 | 17 | 13 |

## sam_sound_write

**Sam Coupé: sound chip and disk drives written by the CPU's own WR.** Only the ASIC stands between the CPU and everything else on this board, and M1, RFSH, HALT and BUSAK go nowhere but the expansion connector. Two things take the CPU's WR straight from its pin: the SAA1099 sound chip and the disk drive connectors, with their selects from the ASIC and their data from the CPU's side of the eight 470 ohm resistors. They take the data bus as WR rises. At 6 MHz, with the bus on its 8.2 kohm pull-ups: how long is the data still there, against 20 ns?

Circuit: MGT drawing 100889 rev. C (Z8 SAA1099 pin 1, CON12 and CON13 pin 1B, SIP3 8K2); 20 ns is taken as the most such a part asks; bus capacitances are assumptions

The sound chip takes the bus as the CPU's own WR rises, at 6 MHz: is the data still there for 20 ns? Yes: for 71 to 74 ns after WR has risen.

![the circuit simulated](sam_sound_write.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past WR's rising edge at the sound chip for the 20 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past WR's rising edge at the sound chip for the 20 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WR rises after the CLK pin's falling edge, ns (a 0 written) | 18.60 | 28.80 | 14.10 |
| data pin still at its level after WR's rising edge for, ns (a 0 written) | 73.00 | 70.90 | 73.50 |
| WR rises after the CLK pin's falling edge, ns (a 1 written) | 18.60 | 28.80 | 14.10 |
| data pin still at its level after WR's rising edge for, ns (a 1 written) | 73.00 | 71.00 | 73.50 |

## msx_inta_decode

**MSX (Philips VG8020): I/O decoder U22 at the end of an interrupt acknowledge.** U22 (74LS138) is enabled by IORQ straight from the CPU's pin (low) and by M1 after a 74LS367 section (high). In an interrupt acknowledge both are low; at its end both rise from one clock edge. If M1's copy is high while IORQ is still low the decoder is enabled, and its Y4 goes to the sound chip's BDIR and BC1 with no RD or WR between. M1's pad at its earliest with a light load, IORQ's at its latest with the heavier one, and the 74LS367 typical (10 ns) and fast (4 ns).

Circuit: Philips VG8020 service manual (U22 74LS138 pins 4 and 6, U40 74LS367)

IORQ and M1 rise on one clock edge and M1 passes a buffer: does the I/O decoder pulse? No: IORQ is high 1 to 9 ns before M1's copy, and no select moves.

![the circuit simulated](msx_inta_decode.circuit.svg)

![msx_inta_decode](msx_inta_decode.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| decoder output Y4 (74LS367 10 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| decoder output Y4 (74LS367 4 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| IORQ is high before M1's copy by, ns (74LS367 10 ns) | 8.80 | 7.20 | 9.40 |
| Y4, lowest, V (74LS367 10 ns) | 4.11 | 3.67 | 4.56 |
| IORQ is high before M1's copy by, ns (74LS367 4 ns) | 2.50 | 0.90 | 3.20 |
| Y4, lowest, V (74LS367 4 ns) | 4.11 | 3.67 | 4.56 |

## yis503_clock

**MSX (Yamaha YIS-503): clock from a 75451 with R31 82 ohm and R34 68 ohm into the CLK pad.** The 3.58 MHz from a crystal oscillator card is driven onto the board by half an SN75451, an open-collector driver made for relays and lamps: R31 82 ohm to +5 V makes the high level, and R34 68 ohm follows in series to a net shared by the CPU's pin, the YM5214, the sound chip and pin 42 of three cartridge slots. Yamaha's Technical Summary also draws a filter (a capacitor to ground between two chokes) before R34, which the circuit diagram does not show; the parts list has one, a DS310-55B-271M. Without it and with 270 pF there, into the chip's CLK pad with 15 pF and 40 pF more for the rest of the net.

Circuit: Yamaha CX5M / YIS-503F service manual, overall circuit diagram (9B SN75451 pin 3, R31 82R, R34 68R), and Technical Summary Fig. 2-2-1; the plain YIS-503's own manual was not found. The 75451's output is a model: 5 ohm to ground after 15 ns of turn-off delay

An open-collector relay driver with 82 Ω up and 68 Ω in series: one core clock per edge, with and without the filter capacitor? Yes. 0.3 V to the supply; 20 ns rise without the filter, 60 ns with its 270 pF, which takes 7 to 8 ns off the high half.

![the circuit simulated](yis503_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (no filter) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.55 |
| core clock over 3 periods (270 pF filter) | 6 | 6 (clean), -0.03 .. 5.07 | 6 (clean), -0.03 .. 4.60 | 6 (clean), -0.02 .. 5.55 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (no filter) | 0.29 / 5.00 | 0.26 / 4.50 | 0.32 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (no filter) | 19.60 | 19.60 | 19.50 |
| core clock low / high, ns of 279 (no filter) | 139 / 140 | 140 / 139 | 139 / 141 |
| CLK pin low / high, V (270 pF filter) | 0.29 / 4.96 | 0.26 / 4.46 | 0.32 / 5.45 |
| CLK rise, 10-90 % of its swing, ns (270 pF filter) | 60.00 | 59.90 | 59.90 |
| core clock low / high, ns of 279 (270 pF filter) | 147 / 133 | 148 / 131 | 145 / 134 |

## yis503_m1_wait

**MSX (Yamaha YIS-503): the wait state of every opcode fetch: WAIT on R71 680 ohm.** An MSX adds one wait state to every opcode fetch. On this board the YM5214 does it, and Yamaha draws what is inside: two flip-flops on the CPU's clock. The first takes "M1 low" on T2's rising edge and pulls WAIT low; the second follows a clock later and presets the first, so WAIT is let go after the wait state's rising edge onto R71 680 ohm, on a line it shares with three cartridge slots. M1 comes straight from the CPU's pin, and the CPU looks at WAIT on the falling edges between. With the slots empty (40 pF) and full (80 pF): WAIT must be low when T2's falling edge looks and high again when the next one does, and the pad's core side should fall once and rise once.

Circuit: Yamaha CX5M / YIS-503 Technical Summary Fig. 2-4-13 and 2-4-14 (the YM5214's wait generator as an LS74 pair) and the service manual's circuit diagram (MMC pin 15, R71 680R, slot pin 7). The flip-flops are taken as 74LS74s, the output as open-collector; the chip looks at WAIT where it looks at NMI

WAIT is let go onto 680 Ω after the wait state's rising edge: is it high again when the next falling edge looks? Yes: one wait state, with 96 to 105 ns to spare. The pin rises from 0.8 to 2.0 V in 9 to 23 ns.

![the circuit simulated](yis503_m1_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (slots empty, 40 pF) | 2 | 2 (clean), -0.02 .. 5.08 | 2 (clean), -0.03 .. 4.60 | 2 (clean), -0.02 .. 5.55 |
| one wait state and no more (slots empty, 40 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (slots full, 80 pF) | 2 | 2 (clean), -0.02 .. 5.08 | 2 (clean), -0.03 .. 4.59 | 2 (clean), -0.01 .. 5.54 |
| one wait state and no more (slots full, 80 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (slots empty, 40 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots empty, 40 pF) | 104.20 | 105.30 | 104.30 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots empty, 40 pF) | 10.60 | 12.30 | 9.30 |
| WAIT is low at the pad's core side when T2's falling edge looks (slots full, 80 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots full, 80 pF) | 95.90 | 96.30 | 96.80 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots full, 80 pF) | 19.70 | 23.00 | 17.30 |

## yis503_printer_latch

**MSX (Yamaha YIS-503): printer latch 7A clocked by the end of an I/O write.** 7A (74LS374) holds the printer's data. Its clock is WR after a 74LS367 section, then two 74LS32 gates (with the YM5214's printer select, and with A0), all at their slowest. The data comes straight from the CPU's pins. At 3.58 MHz: how long is the data still there when the latch's clock arrives?

Circuit: Yamaha CX5M / YIS-503F service manual, overall circuit diagram (1A 74LS367, 5A 74LS32, 7A 74LS374); 5 ns is taken as the latch's need, more than a 74LS374 asks; bus capacitances are assumptions

The printer latch is clocked through a buffer and two gates after WR rises: is the data still there? Yes: for 61 to 65 ns after the latch's clock; 5 ns is taken as its need.

![the circuit simulated](yis503_printer_latch.circuit.svg)

![yis503_printer_latch](yis503_printer_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 84.00 | 95.10 | 78.80 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 64.00 | 61.00 | 65.10 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 84.00 | 95.10 | 78.80 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 64.00 | 61.10 | 65.10 |

## mx10_clock

**MSX (Casio MX-10): clock straight from the video chip on 100 kohm into the CLK pad.** The TMS9118's CPU clock output goes to the CPU's pin by a wire across the board, with a 100 kohm resistor to +5 V that lifts nothing; the gate array and a 74LS08 input (which makes the slot's clock) are on the same net. The high level is what the NMOS output gives. At 3.58 MHz into the chip's CLK pad with 15 pF and 25 pF more.

Circuit: MX-10 schematic redrawn from a board by Daniel Padilla, 2020 (VDP pin 38, RCLK 100K, CPU pin 6, U1 pin 31, U4B pin 4); no Casio drawing was found. The video chip's output is a model

The video chip's NMOS output with nothing to lift it: is its high level enough for the pad? Yes: the pin swings from 0 V to 1.2 V under the supply (3.3 to 4.3 V) and the Schmitt pad gives one core clock per edge, its high half 126 to 135 ns of 279. The output's high level is the model's.

![the circuit simulated](mx10_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.00 / 3.78 | 0.00 / 3.28 | 0.00 / 4.28 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 60.00 | 60.10 | 59.90 |
| core clock low / high, ns of 279 (as drawn) | 149 / 131 | 154 / 126 | 144 / 135 |

## mx10_wait

**MSX (Casio MX-10): the wait state of every opcode fetch: WAIT on 2 kohm, through a 74LS08.** The gate array's WAIT pin and the slot's share a line on a 2 kohm pull-up; a 74LS08 section with both inputs on that line drives the CPU's pin, so the pad sees a gate's edge and not the pull-up's. With the YM5214's two flip-flops taken for the gate array. Slot empty (25 pF) and full (45 pF).

Circuit: MX-10 schematic redrawn from a board by Daniel Padilla, 2020 (U1 HG61H06 pin 7, R_LS8 2K, U4D 74LS08); the wait generator is the YM5214's from Yamaha's Technical Summary, an assumption for the gate array

WAIT reaches the CPU through a 74LS08 after the 2 kΩ line: one wait state? Yes: one wait state, with 75 to 88 ns to spare. The pad sees the gate's edge, not the pull-up's.

![the circuit simulated](mx10_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (slot empty, 25 pF) | 2 | 2 (clean), -0.03 .. 5.10 | 2 (clean), -0.03 .. 4.62 | 2 (clean), -0.02 .. 5.58 |
| one wait state and no more (slot empty, 25 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (slot full, 45 pF) | 2 | 2 (clean), -0.03 .. 5.10 | 2 (clean), -0.03 .. 4.61 | 2 (clean), -0.02 .. 5.58 |
| one wait state and no more (slot full, 45 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (slot empty, 25 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slot empty, 25 pF) | 86.40 | 86.10 | 87.60 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slot empty, 25 pF) | 19.90 | 23.20 | 17.40 |
| WAIT is low at the pad's core side when T2's falling edge looks (slot full, 45 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slot full, 45 pF) | 76.30 | 74.50 | 78.60 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slot full, 45 pF) | 32.10 | 37.50 | 28.10 |

## nms8245_clock

**MSX2 (Philips NMS 8245): clock from the S-3527 through R82 and R2 into the CLK pad.** The V9938's CPU clock (21.328 MHz by six) goes into the S-3527 MSX-Engine, whose clock buffer drives the CPU's pin through R82 and R2, 47 ohm each, with no pull-up and nothing else on the net; the cartridge slots get their own copy through two 74LS04s. At 3.55 MHz, with a hold, into the chip's CLK pad and 15 pF.

Circuit: Philips NMS 8245 service manual, sheets CS 11 836 to 838 (U11 S-3527 pin 29, R82 47R, R2 47R); the S-3527's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken

One core clock per edge from the S-3527 through 94 Ω, with no pull-up? Yes: rail to rail, 6 to 9 ns rise.

![the circuit simulated](nms8245_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, seven periods and a hold (weak S-3527) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.61 | 12 (clean), -0.02 .. 5.56 |
| core clock, seven periods and a hold (strong S-3527) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.61 | 12 (clean), -0.02 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak S-3527) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (weak S-3527) | 9.10 | 9.10 | 9.00 |
| core clock low / high, ns of 281 (weak S-3527) | 137 / 144 | 137 / 144 | 137 / 145 |
| CLK pin low / high, V (strong S-3527) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (strong S-3527) | 5.70 | 5.70 | 5.70 |
| core clock low / high, ns of 281 (strong S-3527) | 139 / 143 | 139 / 143 | 138 / 143 |

## nms8245_fdc_write

**MSX2 (Philips NMS 8245): floppy controller U8 written by the CPU's own WR.** No gate, decoder or latch outside the two custom chips sees a CPU strobe on this board. The parts that take data on the CPU's own WR are the WD2793 floppy controller and the RP5C01 clock chip: RD and WR go to them straight from the CPU's pins, with chip selects from the gate array. The 2793 takes the data bus on WR's rising edge and wants it held the longest. At 3.55 MHz, with the data bus on its eight 4.7 kohm pull-ups: how long is the data still there after WR has risen, against 70 ns?

Circuit: Philips NMS 8245 service manual, sheet CS 11 837 (U8 2793 pins 2 and 4, R85 to R92 4k7); 70 ns is the FD179X-02 datasheet's data hold after WE, taken for the 2793; bus capacitances are assumptions

The floppy controller takes the bus as the CPU's WR rises: is the data still there for the 70 ns it asks? Yes: for 128 to 131 ns after WR has risen.

![the circuit simulated](nms8245_fdc_write.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past WR's rising edge at the 2793 for the 70 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past WR's rising edge at the 2793 for the 70 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WR rises after the CLK pin's falling edge, ns (a 0 written) | 18.60 | 28.80 | 14.10 |
| data pin still at its level after WR's rising edge for, ns (a 0 written) | 130.30 | 128.20 | 130.80 |
| WR rises after the CLK pin's falling edge, ns (a 1 written) | 18.60 | 28.80 | 14.10 |
| data pin still at its level after WR's rising edge for, ns (a 1 written) | 130.40 | 128.30 | 130.80 |

## fsa1_clock

**MSX2 (Panasonic FS-A1): clock from a 74LS367 with R18 270 ohm and C61 100 pF into the CLK pad.** The V9938's CPU clock is buffered by two sections of IC9, a 74LS367: one drives the MSX-Engine, the slots and the video encoder, the other the CPU alone, with R18 270 ohm to +5 V and C61 100 pF to ground at the CPU's pin. At 3.58 MHz into the chip's CLK pad: the levels, the edges, and one core clock per edge?

Circuit: FS-A1 schematic redrawn from a board by BABAX, rev. 01a, 2015 (IC9 74LS367 pin 11, R18 270R, C61 100 pF); no Matsushita drawing was found. The LS output is a model

A 74LS367 with 270 Ω up and 100 pF down at the pin: one core clock per edge? Yes: 0.5 to 0.6 V low, within 0.1 V of the supply high. The resistor and the 100 pF make the rising edge, and the two halves stay within 7 ns of each other.

![the circuit simulated](fsa1_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.60 | 6 (clean), -0.02 .. 5.55 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.57 / 4.96 | 0.52 / 4.46 | 0.63 / 5.46 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 54.80 | 56.60 | 53.00 |
| core clock low / high, ns of 279 (as drawn) | 137 / 142 | 139 / 141 | 136 / 143 |

## fsa1_wait

**MSX2 (Panasonic FS-A1): the wait state of every opcode fetch: WAIT on R29 1.5 kohm.** The S1985 MSX-Engine pulls WAIT low for one clock in every opcode fetch and lets it go onto R29 1.5 kohm, on a line shared with two cartridge slots. What is inside the S1985 is not published: the two flip-flops Yamaha draws for its earlier YM5214 are taken, which let WAIT go after the wait state's rising edge. The chip then has half a clock, 140 ns, to see it high. Slots empty (30 pF) and full (60 pF).

Circuit: FS-A1 schematic redrawn from a board by BABAX, rev. 01a, 2015 (S1985 pin 38, R29 1.5k, slot pin 7); the wait generator is the YM5214's from Yamaha's Technical Summary, an assumption for the S1985

WAIT is let go onto 1.5 kΩ after the wait state's rising edge: is it high again when the next falling edge looks? Yes: one wait state, with 80 to 96 ns to spare. What the S1985 does inside is taken from Yamaha's earlier chip.

![the circuit simulated](fsa1_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (slots empty, 30 pF) | 2 | 2 (clean), -0.02 .. 5.09 | 2 (clean), -0.03 .. 4.61 | 2 (clean), -0.01 .. 5.56 |
| one wait state and no more (slots empty, 30 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (slots full, 60 pF) | 2 | 2 (clean), -0.02 .. 5.08 | 2 (clean), -0.03 .. 4.60 | 2 (clean), -0.01 .. 5.55 |
| one wait state and no more (slots full, 60 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (slots empty, 30 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots empty, 30 pF) | 95.50 | 96.00 | 96.30 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots empty, 30 pF) | 18.30 | 21.30 | 16.00 |
| WAIT is low at the pad's core side when T2's falling edge looks (slots full, 60 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots full, 60 pF) | 80.80 | 80.10 | 82.70 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots full, 60 pF) | 33.40 | 39.00 | 29.20 |

## hbf1xd_clock

**MSX2 (Sony HB-F1XD): clock straight from the V9938 on R59 680 ohm into the CLK pad.** Sony wires the V9938's CPU clock output to the CPU's pin with no buffer: R59 680 ohm to +5 V lifts its high level, and the same net feeds the S1985, the speed-control gate array, the video hybrid and a 74LS08 input with C36 56 pF (the slots' clock is made there). An NMOS output pulls down hard and up weakly: the rising edge ends on the resistor. Sony's sheet prints 4.1 V peak to peak at the test point. At 3.58 MHz into the chip's CLK pad with 15 pF and 80 pF more for the rest of the net.

Circuit: Sony HB-F1XD service manual, main schematic (IC22 V9938 pin 8, R59 680R, C36 56 pF, IC23 pin 6); the V9938's output is a model

The V9938's NMOS output with 680 Ω up and no buffer: one core clock per edge? Yes, lopsided: 0.4 to 0.5 V low, 0.4 V under the supply high (4.1 V peak to peak, as Sony's sheet prints), and a rising edge that is the resistor's. The core's low half is 104 to 122 ns of 279, its high half 158 to 176.

![the circuit simulated](hbf1xd_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.07 | 6 (clean), -0.03 .. 4.60 | 6 (clean), -0.02 .. 5.54 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.45 / 4.59 | 0.40 / 4.11 | 0.51 / 5.07 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 85.60 | 87.30 | 84.00 |
| core clock low / high, ns of 279 (as drawn) | 113 / 166 | 122 / 158 | 104 / 176 |

## hbf1xd_wait

**MSX2 (Sony HB-F1XD): the wait state of every opcode fetch: WAIT on 4.7 kohm.** As on the FS-A1, the S1985 pulls WAIT low for one clock in every opcode fetch, but here the line rests on one 4.7 kohm of the resistor network RB3 and is shared with two cartridge slots. With the YM5214's two flip-flops taken for the S1985, WAIT is let go after the wait state's rising edge and has half a clock, 140 ns, to rise through the pad's threshold on 4.7 kohm. Slots empty (30 pF) and full (60 pF).

Circuit: Sony HB-F1XD service manual, main schematic (IC28 S1985 pin 38, RB3 4.7k, slot pin 7); the wait generator is the YM5214's from Yamaha's Technical Summary, an assumption for the S1985

Here WAIT rises on 4.7 kΩ: is it through the pad's threshold in the half clock it has? Yes with the slots empty (30 pF): 49 to 59 ns to spare. With 60 pF on the line 1 to 14 ns are left as drawn; the chip's lead and the track cost 3 ns, and at the slow corner WAIT is then 2 ns late: a fetch takes one more clock, which is slower and not wrong. The race is the board's: an NMOS Z80 taken to switch at 1.4 V has 2 to 14 ns at 60 pF and is 12 ns late at the slow corner's 4.5 V, and the line is never at 2.0 V the 70 ns ahead of the edge that its datasheet asks for. The S1985's inside is taken from Yamaha's earlier chip, and the capacitances are guesses.

![the circuit simulated](hbf1xd_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (slots empty, 30 pF) | 2 | 2 (clean), -0.02 .. 5.09 | 2 (clean), -0.02 .. 4.60 | 2 (clean), -0.01 .. 5.57 |
| one wait state and no more (slots empty, 30 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (slots full, 60 pF) | 2 | 2 (clean), -0.01 .. 5.08 | 2 (clean), -0.02 .. 4.60 | 2 (clean), -0.01 .. 5.55 |
| one wait state and no more (slots full, 60 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (slots empty, 30 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots empty, 30 pF) | 54.80 | 52.30 | 58.50 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots empty, 30 pF) | 57.20 | 66.90 | 50.00 |
| WAIT pin is over 2.0 V before the next falling clock edge by, ns; an NMOS Z80A's datasheet asks for 70 (slots empty, 30 pF, NMOS Z80) | 14.00 | -0.10 | 24.80 |
| WAIT pin is over 1.4 V, where an NMOS input switches, before that edge by, ns (slots empty, 30 pF, NMOS Z80) | 47.50 | 39.40 | 53.80 |
| WAIT is low at the pad's core side when T2's falling edge looks (slots full, 60 pF) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (slots full, 60 pF) | 7.20 | 1.50 | 14.00 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (slots full, 60 pF) | 104.70 | 122.20 | 91.60 |
| WAIT pin is over 2.0 V before the next falling clock edge by, ns; an NMOS Z80A's datasheet asks for 70 (slots full, 60 pF, NMOS Z80) | -56.80 | -81.80 | -37.70 |
| WAIT pin is over 1.4 V, where an NMOS input switches, before that edge by, ns (slots full, 60 pF, NMOS Z80) | 2.30 | -12.00 | 13.60 |

With both slots full the line is through the pad's threshold 1.5 ns (slow corner) to 14 ns (fast) before the next falling clock edge looks. The 2 pF of the chip's lead on a 4.7 kohm pull-up, and its inductance, cost 3 ns of that: with parasitics 4 ns are left at the typical corner, and at the slow corner WAIT is 1.9 ns late, which is a second wait state in every opcode fetch. A program then runs slower, not wrongly; this close to the edge a board would take one wait state in some fetches and two in others. With the slots empty 49 to 59 ns are left either way. The 60 pF are a guess. The race is the board's, and an NMOS Z80 runs it no better. Its datasheet asks for WAIT at 2.0 V 70 ns before the falling edge, and this line is there 25 ns before it at best (30 pF, fast corner) and 38 to 82 ns after it at 60 pF: no board of this kind gives an NMOS part a promised single wait state. Taken as a typical part, an input that switches at 1.4 V and is read at the edge, it has 39 to 54 ns at 30 pF; at 60 pF 2 ns (typical) and 14 ns (fast), and at the slow corner's 4.5 V it is 12 ns late: a second wait state there as well. Its M1 falls 50 ns after the clock edge, half of what the datasheet allows; both are assumptions.

## sv328_clock

**Spectravideo SV-328: clock from a 7406 with R1 220 ohm into the CLK pad.** The video chip's 3.58 MHz passes a 74LS04 and then a 7406, an open-collector inverter, to the CPU's pin; R1 220 ohm to +5 V is the only thing that lifts it, and nothing else is on the net. The board's own flip-flops are clocked from the 74LS04 side, a 7406 ahead of the CPU. Into the chip's CLK pad with 15 pF and 5 pF more.

Circuit: Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, March 1984, sheet 1 (IC23 74LS04 pins 3-4, IC29 7406 pins 3-4, R1 220R). The 7406's output is a model: 12 ohm to ground after 15 ns

An open-collector 7406 and 220 Ω make the clock: one core clock per edge? Yes: 0.2 to 0.3 V to the supply, 13 ns rise; the high half is 135 to 136 ns of 279.

![the circuit simulated](sv328_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.62 | 6 (clean), -0.02 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.26 / 5.00 | 0.23 / 4.50 | 0.28 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 13.30 | 13.30 | 13.20 |
| core clock low / high, ns of 279 (as drawn) | 143 / 136 | 144 / 135 | 143 / 136 |

## sv328_m1_wait

**Spectravideo SV-328: the wait state of every opcode fetch: IC19 straight onto WAIT.** Spectravideo builds in a 74LS74 what Yamaha later put inside the MSX's chips: the first flip-flop takes M1, straight from the CPU's pin, on a rising clock edge and its output is the CPU's WAIT pin, with no pull-up; the second follows a clock later and presets the first. Both are clocked by the 74LS04's output, which is ahead of the CPU's own clock by the 7406 and the rise on R1: the flip-flop looks at M1 before the CPU's edge that changes it. With that lead at 15 ns and at 35 ns: WAIT must be low when T2's falling edge looks and high again when the next one does.

Circuit: Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, sheet 1 (IC19 74LS74, IC23 pin 6, CPU pins 24 and 27; the external WAIT line with R4 3.3k is taken as idle); the chip looks at WAIT where it looks at NMI

The wait flip-flops are clocked ahead of the CPU and look at M1 straight from its pin: one wait state in every opcode fetch? Yes: one wait state, with 127 to 150 ns to spare, whether the flip-flops' clock leads the CPU's by 15 or by 35 ns. WAIT comes from a totem-pole output: the pin rises from 0.8 to 2.0 V in 2 ns.

![the circuit simulated](sv328_m1_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (clock 15 ns ahead) | 2 | 2 (clean), -0.03 .. 5.10 | 2 (clean), -0.03 .. 4.61 | 2 (clean), -0.02 .. 5.58 |
| one wait state and no more (clock 15 ns ahead) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (clock 35 ns ahead) | 2 | 2 (clean), -0.03 .. 5.09 | 2 (clean), -0.03 .. 4.61 | 2 (clean), -0.02 .. 5.57 |
| one wait state and no more (clock 35 ns ahead) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (clock 15 ns ahead) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (clock 15 ns ahead) | 127.80 | 129.70 | 127.10 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (clock 15 ns ahead) | 1.90 | 2.30 | 1.60 |
| WAIT is low at the pad's core side when T2's falling edge looks (clock 35 ns ahead) | yes | yes | yes |
| WAIT is high at the core side before the next falling edge looks, by ns (clock 35 ns ahead) | 147.80 | 149.70 | 147.10 |
| WAIT pin rises from 0.8 to 2.0 V in, ns (clock 35 ns ahead) | 1.90 | 2.30 | 1.60 |

## sv328_vdp_write

**Spectravideo SV-328: the video chip's write strobe: made from IORQ alone, four gates late.** The I/O decoder IC21 (74LS138) is enabled by IORQ (inverted, then gated with M1) and the address; neither RD nor WR goes into it. The video chip's CSW is its output through one more gate, so a write ends when IORQ has passed a 74LS04, a 74LS00, the 74LS138 and a 74LS08, all at their slowest (15, 15, 26 and 15 ns), and the TMS9918A takes the bus on that edge. The sound chip's BDIR and the 8255's WR are made the same way. At 3.58 MHz: how long is the data still there after CSW has risen, against 30 ns?

Circuit: Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, sheet 2 (IC23, IC24, IC21 74LS138, IC30 74LS08, VDP pin 14); on the drawing the gate of M1 and IORQ is lettered twice and one input is unclear. 30 ns is taken as the video chip's data hold; bus capacitances are assumptions

The video chip's write strobe is IORQ through four gates, with no WR in it: is the data still on the bus when CSW rises? Yes: for 52 to 56 ns after CSW with every gate at its slowest, against the 30 ns taken as the video chip's need.

![the circuit simulated](sv328_vdp_write.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past CSW for the 30 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past CSW for the 30 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CSW rises after the CLK pin's falling edge, ns (a 0 written) | 93.30 | 104.20 | 88.20 |
| data pin still at its level after CSW for, ns (a 0 written) | 54.70 | 51.90 | 55.70 |
| CSW rises after the CLK pin's falling edge, ns (a 1 written) | 93.30 | 104.20 | 88.20 |
| data pin still at its level after CSW for, ns (a 1 written) | 54.80 | 52.00 | 55.70 |

## cpc464_expansion_line

**Amstrad CPC464: IORQ down the unbuffered expansion connector.** The CPC464 takes the CPU's pins to the expansion connector with no buffer, so a peripheral's cable hangs on the pad itself. IORQ with the board's own loads (gate array, two LS inputs), then 0.5 m and 1 m of ribbon (100 ohm, 3 and 6 ns) open at the far end but for two LS inputs and 15 pF. An edge faster than the cable's round trip comes back as a step that can cross a threshold twice.

Circuit: Amstrad CPC464 service manual (expansion connector wired to the Z80 pins); cable and loads are assumptions

IORQ runs unbuffered down a ribbon cable: do reflections cross the threshold twice? No: it over- and undershoots to -0.5 and 6.1 V and switches once per edge.

![the circuit simulated](cpc464_expansion_line.circuit.svg)

![cpc464_expansion_line](cpc464_expansion_line.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| far end of 3 ns of cable | 2 | 2 (clean), -0.17 .. 5.10 | 2 (clean), 0.06 .. 4.52 | 2 (clean), -0.49 .. 5.80 |
| the pin, 3 ns of cable | 2 | 2 (clean), -0.06 .. 5.05 | 2 (clean), 0.06 .. 4.51 | 2 (clean), -0.07 .. 5.65 |
| far end of 6 ns of cable | 2 | 2 (clean), -0.24 .. 5.27 | 2 (clean), 0.03 .. 4.50 | 2 (clean), -0.54 .. 6.06 |
| the pin, 6 ns of cable | 2 | 2 (clean), -0.05 .. 5.14 | 2 (clean), 0.06 .. 4.51 | 2 (clean), -0.09 .. 5.78 |

| Figure | tt | ss | ff |
|---|---|---|---|
| far end, lowest / highest, V (3 ns of cable) | -0.17 / 5.10 | 0.06 / 4.52 | -0.49 / 5.80 |
| far end, lowest / highest, V (6 ns of cable) | -0.24 / 5.27 | 0.03 / 4.50 | -0.54 / 6.06 |

## cpc464_printer_latch

**Amstrad CPC464: printer latch IC106 clocked by the end of an I/O write.** IC106 (74LS273) takes the data bus on the rising edge of IC112 pin 11 = (WR OR IORQ) OR A12: two 74LS32 gates after the strobes, at their slowest (22 ns each). It relies on the CPU holding its data after WR and IORQ rise. At 4 MHz: the strobes rise after a falling clock edge, the data pad lets go after the next rising one. How long is the data still there when the latch's clock arrives, against the 5 ns the 74LS273 needs?

Circuit: Amstrad CPC464 service manual (IC112 74LS32 pins 1-3 and 11-13, IC106 74LS273); gate delays are the datasheet's maxima; bus capacitances are assumptions

The latch is clocked two gates after the write ends: is the data still there? Yes: for 66 to 69 ns after the latch's clock. The latch needs 5.

![the circuit simulated](cpc464_printer_latch.circuit.svg)

![cpc464_printer_latch](cpc464_printer_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 64.90 | 75.70 | 59.90 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 68.30 | 65.70 | 69.30 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 64.90 | 75.70 | 59.90 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 68.40 | 65.90 | 69.30 |

## trs80_halt_nmi

**TRS-80 Model I: HALT back into the chip's own NMI.** HALT goes to Z53 (74LS132) with the reset switch's node, then through Z37 (74LS02, inputs tied) to the CPU's own NMI pin: a HALT instruction interrupts itself. The same term makes SYSRES on the expansion connector. HALT falls and rises once; NMI must do the same. The 74LS132 is taken without its hysteresis.

Circuit: TRS-80 Model I technical manual, sheet 1 (Z53 pins 1-3, Z37 pins 11-13, Z40 pin 17)

HALT drives the CPU's own NMI through two gates: any extra edge? No: NMI follows HALT by about 27 ns, once each way.

![the circuit simulated](trs80_halt_nmi.circuit.svg)

![trs80_halt_nmi](trs80_halt_nmi.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMI pin | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.42 | 2 (clean), 0.00 .. 4.56 |
| NMI pad's core side | 2 | 2 (clean), -0.03 .. 5.11 | 2 (clean), -0.03 .. 4.62 | 2 (clean), -0.02 .. 5.58 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI falls after HALT, ns | 26.80 | 26.90 | 26.70 |

## trs80_port_ff_latch

**TRS-80 Model I: port FF latch Z59 clocked by the end of an I/O write.** Z59 (74LS175: cassette output, motor relay, 32 / 64 columns) takes D0-D3 on the rising edge of OUTSIG* = (IORQ OR WR) OR the port FF decode, with the CPU's strobes buffered first: a 74LS367 and two 74LS32 gates at their slowest (16, 22 and 22 ns). At 1.774 MHz. How long is the data still there when the latch's clock arrives, against the 5 ns the 74LS175 needs?

Circuit: TRS-80 Technical Reference Handbook, sheet 2 (Z25 and Z36 74LS32, Z59 74LS175; the strobes through the 74LS367 buffers of sheet 1); gate delays are the datasheet's maxima; bus capacitances are assumptions

The latch is clocked three gates after the write ends: is the data still there? Yes: for 205 to 209 ns after the latch's clock. The latch needs 5.

![the circuit simulated](trs80_port_ff_latch.circuit.svg)

![trs80_port_ff_latch](trs80_port_ff_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 82.00 | 93.10 | 76.80 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 208.00 | 205.10 | 209.20 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 82.00 | 93.10 | 76.80 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 208.10 | 205.20 | 209.20 |

## h89_clock

**Heathkit H89: clock from a 7492 with R503 330 ohm into the CLK pad.** 12.288 MHz is divided by six in U502, a 7492, whose last output is the CPU's clock with R503 330 ohm to +5 V and nothing in series. The same net goes back into the counter's other input, clocks four flip-flops on the board and leaves it on pin 13 of the three I/O card connectors. At 2.048 MHz into the chip's CLK pad with 15 pF and 30 pF more.

Circuit: Zenith Data Systems Z-89/90 schematic, part 3 of 3 (595-2600-03), 1981: CPU logic board (U502 443-34 pin 8, R503 330). A standard TTL output is a model: 20 ohm low, 120 ohm from a diode drop under the supply high

A 7492 with 330 Ω to +5 V drives the CPU, four flip-flops and three card connectors: one core clock per edge? Yes: 0.3 V to the supply, 34 to 36 ns rise with 45 pF on the net, the halves within 5 ns of each other.

![the circuit simulated](h89_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.31 / 5.00 | 0.28 / 4.50 | 0.34 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 35.00 | 36.30 | 33.70 |
| core clock low / high, ns of 488 (as drawn) | 246 / 242 | 247 / 242 | 245 / 243 |

## h89_nmi_decoder

**Heathkit H89: NMI from the I/O decoder PROM as an interrupt acknowledge ends.** The H89 traps the ports of the older H8 by pulling NMI: an output of the I/O decoder PROM U550, on a 1 kohm pull-up, goes straight to the CPU's NMI pin. The PROM is enabled by IORQ low and M1 high, with no RD or WR and no flip-flop. In an interrupt acknowledge IORQ is low with M1 low, and both rise from one clock edge. If M1 were seen high while IORQ is still seen low the PROM would answer for a moment, with the address latches still holding the program counter, and NMI takes an edge. The board has M1 pass one gate more than IORQ on the way (U562D, a 74LS132). M1's pad at its earliest, IORQ's at its latest; with typical parts (the buffer 12 ns, the 74LS132 15 ns, the PROM 20 ns) and with a fast 74LS132 and PROM (8 and 10 ns).

Circuit: Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 443-824 74LS241, U562D, U550 444-61 pins 15, 16 and 7, RP513 1k, CPU pin 17). The PROM's contents are not on the drawing: it is taken to answer; its type and the gates without a part number are read from their symbols

The PROM that pulls NMI is enabled by IORQ low and M1 high, and both rise together as an interrupt acknowledge ends: does NMI see an edge? No. M1 passes one gate more on the way: IORQ has left the PROM 13 to 15 ns before M1 arrives with typical parts, 6 to 8 ns before with a fast 74LS132. The NMI pin stays on its pull-up.

![the circuit simulated](h89_nmi_decoder.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMI pad's core side (typical parts) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |
| NMI pad's core side (fast 74LS132 and PROM) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| IORQ has left the PROM before M1 arrives there, by ns (typical parts) | 14.00 | 13.00 | 14.50 |
| NMI pin, lowest, V (typical parts) | 5.00 | 4.49 | 5.50 |
| IORQ has left the PROM before M1 arrives there, by ns (fast 74LS132 and PROM) | 7.20 | 6.30 | 7.60 |
| NMI pin, lowest, V (fast 74LS132 and PROM) | 5.00 | 4.49 | 5.50 |

## h89_write_enable

**Heathkit H89: the RAM's write enable from a PROM that sees RD but not WR.** The memory decoder PROM U517 makes the RAM's RAS and its write enable, and WR is not among its inputs: it sees RD and RFSH, and is enabled by MREQ. Whenever it is enabled and RD is not low it calls the cycle a write. So RD must be at the PROM before MREQ enables it and must still be there when MREQ shuts it. For the first the board delays MREQ's falling edge with R513 150 ohm and C554 270 pF between two 74LS132 gates. For the second nothing is added: RD's rising edge reaches the PROM through one buffer (12 ns) while MREQ's passes the two gates (30 ns), and the board leans on the PROM answering an address more slowly than it lets go (45 against 20 ns, taken from a 74S471's typical figures). As a read begins, with RD's pad at its latest and MREQ's at its earliest; as it ends, the other way round. The write enable, on 1 kohm and the 24 RAM chips, should not move.

Circuit: Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 74LS241, U562A and B, R513 150, C554 270 pF, U517 444-66 pins 5, 15 and 14, RP507 1k). The PROM's contents are not on the drawing: that it answers "write" for RD high follows from WR not being wired; its type and delays are assumptions; the Schmitt gates have one threshold here

The RAM's write enable comes from a PROM that takes any cycle without RD for a write: does it move as a read begins or ends? No. As a read begins RD is at the PROM 44 to 56 ns before the delayed MREQ. As it ends RD's edge is there 19 ns before MREQ's, inside the 25 ns the PROM is taken to forgive, and the write enable dips 0.1 V. That margin is the board's own and rests on an assumed PROM; the chip's pins take 1 to 2 ns of it, RD rising that much before MREQ at worst.

![the circuit simulated](h89_write_enable.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| the RAM's write enable (a read begins) | 0 | 0 (clean), 5.00 .. 5.00 | 0 (clean), 4.50 .. 4.50 | 0 (clean), 5.50 .. 5.50 |
| the RAM's write enable (a read ends) | 0 | 0 (clean), 4.91 .. 5.00 | 0 (clean), 4.41 .. 4.50 | 0 (clean), 5.40 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RD at the pin after MREQ, ns; negative: before (a read begins) | 0.10 | 0.20 | 0.00 |
| RD's edge is at the PROM before MREQ's, by ns (a read begins) | 49.10 | 55.90 | 44.30 |
| write enable, lowest, V (a read begins) | 5.00 | 4.50 | 5.50 |
| RD at the pin after MREQ, ns; negative: before (a read ends) | -1.00 | -1.80 | -0.70 |
| RD's edge is at the PROM before MREQ's, by ns (a read ends) | 19.20 | 19.50 | 19.20 |
| write enable, lowest, V (a read ends) | 4.91 | 4.41 | 5.40 |

## h89_gp_latch

**Heathkit H89: the general purpose port's latch clocked by the end of an OUT.** U552 (74LS273) at port F2h holds the ROM disable, the single step enable and the 2 ms interrupt enable. Its clock is WR, through the control buffer and a 74LS32 with the PROM's select, and it takes the data bus, straight from the CPU's pins, on the rising edge: both gates at their slowest (18 and 22 ns). At 2.048 MHz: how long is the data still there?

Circuit: Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 74LS241, U553B, U552 443-805 74LS273 pin 11); 5 ns is taken as the latch's need; bus capacitances are assumptions

The port latch is clocked by WR through a buffer and a 74LS32 as an OUT ends: is the data still there? Yes: for 189 to 192 ns after the latch's clock; 5 ns is taken as its need.

![the circuit simulated](h89_gp_latch.circuit.svg)

![h89_gp_latch](h89_gp_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 61.00 | 71.80 | 56.10 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 191.40 | 188.70 | 192.30 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 61.00 | 71.80 | 56.10 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 191.50 | 188.80 | 192.30 |

## abc80_clock

**Luxor ABC 80: clock from a 7474 with R8 330 ohm into the CLK pad.** The CPU's clock is the inverted output of F6, half a 7474 that takes the video chain's 3 MHz phase on the 6 MHz clock, with R8 330 ohm to +5 V to lift its high level; the same net clocks the Z80A PIO. The flip-flop's other output clocks the RAM's control flip-flops and, through a 7406, the bus connector. At 2.9952 MHz into the chip's CLK pad with 15 pF, and 20 pF more for the PIO's pin and the track: the levels the pin reaches, its edges, and whether the core's clock switches once per edge.

Circuit: Luxor ABC 80 service manual, circuit diagram "Computer" (F6 7474, R8 330R); a standard TTL output is a model: 20 ohm low, 120 ohm from a diode drop under the supply high

Does the 7474 with its 330 Ω pull-up give the core one clock per edge? Yes: 0.3 V to the supply, 22 to 24 ns rise.

![the circuit simulated](abc80_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over three periods | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V | 0.29 / 5.00 | 0.26 / 4.50 | 0.31 / 5.50 |
| CLK rise 10-90 %, ns | 23.30 | 24.30 | 22.40 |
| core clock's shorter / longer half, ns of 334 | 165 / 169 | 165 / 169 | 166 / 168 |

## abc80_ram_strobes

**Luxor ABC 80: RAS, address select and CAS of the 16K RAM through an opcode fetch.** RAS of the eight 4116s is a 74LS10: MREQ inverted, and F7 (74LS132), which is high in a refresh or when the address decoder says RAM. Half a 74LS107, held clear until MREQ falls, is set by the next rising edge of the CPU's clock and turns the address multiplexers to the columns; a spare section of one multiplexer passes that on (and nothing in a refresh), R62 220 ohm and C79 330 pF delay it, and the second 74LS10 makes CAS of it. When the opcode read ends MREQ rises and RFSH falls on one clock edge, and both reach the first 74LS10: an opcode from the ROM must not leave a RAS pulse there. One fetch with its refresh and the start of the next, for an opcode from RAM and one from ROM, with the gates at their typical delays and with the 74LS04 slow and the 74LS132 fast, the pairing that brings the two closest. RAS should switch with MREQ's edges and no more, CAS once down and once up.

Circuit: Luxor ABC 80 service manual, circuit diagram "Computer" (E6 74LS04, F7 74LS132, E5 74LS10, B5 74LS107, B3 and B4 74LS257A, R62 220R, C79 330 pF, E3 74LS08; 8 x TMS 4116-25). The decoder PROM E7's "not RAM" is taken as settled before MREQ. The 74LS107's clock is the 7474's other output, taken as falling when the CLK pin rises. Gate delays are datasheet typicals; the slow / fast pair is 15 and 10 ns. The write strobe (B5's other half) is not simulated

MREQ rises and RFSH falls on one clock edge, and both reach the gate that makes RAS: a RAS pulse after an opcode from ROM? No. With typical gates refresh reaches that gate 7 to 9 ns after MREQ has left it. With a slow 74LS04 and a fast 74LS132 the two overlap by 1 to 3 ns, which is too short for the gate to pass. RAS and CAS switch as often as they should.

![the circuit simulated](abc80_ram_strobes.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS (RAM) | 5 | 5 (clean), 0.00 .. 4.11 | 5 (clean), 0.00 .. 3.67 | 5 (clean), 0.00 .. 4.56 |
| CAS (RAM) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| RAS (ROM) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| CAS (ROM) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| RAS (RAM, slow / fast gates) | 5 | 5 (clean), 0.00 .. 4.11 | 5 (clean), 0.00 .. 3.67 | 5 (clean), 0.00 .. 4.56 |
| CAS (RAM, slow / fast gates) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| RAS (ROM, slow / fast gates) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| CAS (ROM, slow / fast gates) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RAS falls after the CLK pin's falling edge, ns (RAM) | 45.70 | 56.90 | 40.70 |
| row address held after RAS for, ns (RAM) | 144.30 | 133.00 | 149.40 |
| CAS falls after the address select, ns (RAM) | 87.00 | 97.50 | 79.80 |
| CAS low before the opcode is taken (T3's rising edge), ns (RAM) | 223.80 | 213.50 | 230.90 |
| refresh reaches the RAS gate after MREQ has left it by, ns; negative: both are there (ROM) | 7.70 | 9.20 | 6.80 |
| RAS as the opcode read ends, lowest, V (ROM) | 4.11 | 3.67 | 4.56 |
| RAS falls after the CLK pin's falling edge, ns (RAM, slow / fast gates) | 50.80 | 62.10 | 45.80 |
| row address held after RAS for, ns (RAM, slow / fast gates) | 139.20 | 127.80 | 144.30 |
| CAS falls after the address select, ns (RAM, slow / fast gates) | 87.00 | 97.50 | 79.80 |
| CAS low before the opcode is taken (T3's rising edge), ns (RAM, slow / fast gates) | 223.80 | 213.50 | 230.90 |
| refresh reaches the RAS gate after MREQ has left it by, ns; negative: both are there (ROM, slow / fast gates) | -2.40 | -0.90 | -3.20 |
| RAS as the opcode read ends, lowest, V (ROM, slow / fast gates) | 4.11 | 3.67 | 4.56 |

The chip's MREQ and RFSH leave one clock edge within a few nanoseconds of each other, MREQ's rise first, where an NMOS Z80A's datasheet gives each a maximum only (85 and 130 ns) and no order. What keeps RAS high after an opcode from ROM is then the board's two gates: the 74LS132 that lets refresh in is typically 5 ns slower than the 74LS04 that takes MREQ away. With the pair the other way round, 15 and 10 ns, both are at the gate for 1 to 3 ns. The model's 74LS10 passes nothing shorter than its own 10 ns, and a real one would not pass 3 ns either; a board whose two gates were further apart than that would make a RAS pulse too short for a 4116. Everything else has room: the row address is held 128 to 149 ns after RAS (a 4116-25 asks for 35), and CAS is low 214 to 231 ns before the opcode is taken (165).

## abc80_nmi

**Luxor ABC 80: NMI from the vertical sync through R14, C44 and a 74LS132.** The ABC 80 takes its 50 Hz clock tick on NMI. The video chain's vertical sync goes through R14 220 ohm with C44 10 nF to ground (2.2 us) into a section of F7, a 74LS132 Schmitt NAND with its other input high, and that gate's output is the CPU's NMI pin, with no pull-up and nothing else on it. One sync pulse, shortened to 20 us: the NMI pad's core side should fall once and rise once.

Circuit: Luxor ABC 80 service manual, circuit diagram "Computer" (K2's V-sync, R14 220R, C44 10 nF, F7 74LS132); the gate's thresholds are the datasheet's typical 1.6 and 0.8 V; the sync output is an LS-TTL model

The 50 Hz tick reaches NMI through 2.2 µs of RC and a Schmitt gate: one NMI per field? Yes: the gate takes the pin from rail to rail in about 1 ns, 1.6 to 2.4 µs after the sync's edge. No pull-up lifts this line, so a neighbouring track has nothing slow to pull back.

![the circuit simulated](abc80_nmi.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMI pad's core side over one sync pulse | 2 | 2 (clean), -0.02 .. 5.00 | 2 (clean), -0.03 .. 4.59 | 2 (clean), -0.01 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI falls after the sync's edge, us | 1.91 | 2.36 | 1.60 |
| NMI pin's fall from 2.0 to 0.8 V, ns | 1.10 | 1.30 | 1.10 |
| NMI pin low / high, V | -0.00 / 4.11 | 0.00 / 3.42 | -0.00 / 4.56 |

## abc80_sound_latch

**Luxor ABC 80: sound latch G7 clocked by the end of an I/O write.** G7 (74LS273) holds the SN76477 sound generator's controls: OUT 6. Its clock is output 6 of E9, an 8205 one-of-eight decoder that the CPU's IORQ and WR enable, unbuffered, and it rises when the first of the two does: one decoder at its slowest, 18 ns. The bus cards' strobes (OUT, C1 to C4) leave the same decoder. At 2.9952 MHz. How long is the data still there when the latch's clock arrives, against the 5 ns the 74LS273 needs?

Circuit: Luxor ABC 80 service manual, circuit diagram "Computer" (E9 8205, G7 74LS273, E6 74LS04). Which of the decoder's three enables each strobe reaches was not followed pin by pin: IORQ and WR are both taken straight to it; the decoder's delay is Intel's maximum; bus capacitances are assumptions

The sound latch is clocked by a decode of IORQ and WR as the write ends: is the data still there? Yes: for 135 to 138 ns after the latch's clock, which needs 5.

![the circuit simulated](abc80_sound_latch.circuit.svg)

![abc80_sound_latch](abc80_sound_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 37.70 | 48.10 | 33.00 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 137.50 | 135.20 | 138.20 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 37.70 | 48.10 | 33.00 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 137.60 | 135.30 | 138.20 |

## mz80k_clock

**Sharp MZ-80K: clock from a 74LS244 with R43 330 ohm into the CLK pad.** The 8 MHz crystal is divided by four in a 74LS93 and buffered by a section of IC35, the 74LS244 that also buffers every control output of the CPU; R43 330 ohm to +5 V lifts the high level, and the same net clocks the RAM's multiplexer flip-flop. At 2 MHz into the chip's CLK pad with 15 pF and 10 pF more.

Circuit: Sharp MZ-80K service manual, circuit diagrams (1) and (5) of the CPU board (IC35 74LS244 pin 9, R43 330R, IC55 pin 11); the LS output is a model

A 74LS244 with a 330 Ω pull-up at 2 MHz: one core clock per edge? Yes: 0.4 to 0.5 V to the supply, equal halves.

![the circuit simulated](mz80k_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.48 / 5.00 | 0.43 / 4.50 | 0.53 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 18.20 | 18.80 | 17.50 |
| core clock low / high, ns of 500 (as drawn) | 250 / 250 | 250 / 250 | 250 / 250 |

## mz80k_ram_strobes

**Sharp MZ-80K: RAS of three RAM banks, the multiplexer flip-flop and CAS through an opcode fetch.** Every control output of the CPU passes IC35 (74LS244) first. RAS of each bank of eight 4116s is a 74LS02: low when its bank is addressed (MREQ enables a 74154, a 74LS20 gathers the bank's blocks) or when IC52 says refresh, which is another 74LS02 of RFSH and MREQ. The address multiplexers' select and, through them and two inverters, the one CAS of all 24 chips come from IC55 (74LS74): it takes MREQ on the CPU clock's rising edge and is cleared by RFSH. When an opcode read ends MREQ rises and RFSH falls on one clock edge, both through IC35: if RFSH got to IC52 first, all three banks would see a RAS pulse. One fetch from the first bank at 2 MHz, with IC35's sections alike (12 ns) and with MREQ's slow and RFSH's fast (18 and 8 ns). RAS of the addressed bank should switch with MREQ's edges, RAS of another bank once down and up for the refresh, CAS once down and up.

Circuit: Sharp MZ-80K service manual, circuit diagrams (1) to (4) of the CPU board (IC35 74LS244, IC47 74154, 74LS20s, IC52 74LS02, IC54 74LS04, IC55 74LS74, IC53 and IC56 74S157; 4116 x 24). Gate delays are datasheet typicals; the address decode is taken as settled before MREQ

MREQ rises and RFSH falls on one clock edge, both through one buffer chip: a RAS pulse on all three RAM banks after an opcode read? No. With the buffer's sections alike RFSH reaches the refresh gate 1 to 2 ns after MREQ has left it; with MREQ's section slow and RFSH's fast the two overlap by 8 to 9 ns, less than the gate's own delay, and nothing comes out. RAS, the select and CAS switch as often as they should; the row address is held 180 to 198 ns.

![the circuit simulated](mz80k_ram_strobes.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS of the addressed bank (IC35's sections alike) | 5 | 5 (clean), 0.00 .. 4.11 | 5 (clean), 0.00 .. 3.67 | 5 (clean), 0.00 .. 4.56 |
| RAS of another bank (IC35's sections alike) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| CAS (IC35's sections alike) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| RAS of the addressed bank (MREQ's section slow, RFSH's fast) | 5 | 5 (clean), 0.00 .. 4.11 | 5 (clean), 0.00 .. 3.67 | 5 (clean), 0.00 .. 4.56 |
| RAS of another bank (MREQ's section slow, RFSH's fast) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |
| CAS (MREQ's section slow, RFSH's fast) | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RFSH reaches the refresh gate after MREQ has left it by, ns; negative: both are there (IC35's sections alike) | 1.00 | 1.80 | 0.80 |
| RAS of another bank as the opcode read ends, lowest, V (IC35's sections alike) | 4.11 | 3.67 | 4.56 |
| row address held after RAS for, ns (IC35's sections alike) | 194.60 | 185.40 | 198.40 |
| CAS falls after the address select, ns (IC35's sections alike) | 35.30 | 34.30 | 36.20 |
| RFSH reaches the refresh gate after MREQ has left it by, ns; negative: both are there (MREQ's section slow, RFSH's fast) | -9.00 | -8.40 | -9.30 |
| RAS of another bank as the opcode read ends, lowest, V (MREQ's section slow, RFSH's fast) | 4.11 | 3.67 | 4.56 |
| row address held after RAS for, ns (MREQ's section slow, RFSH's fast) | 188.70 | 179.60 | 192.50 |
| CAS falls after the address select, ns (MREQ's section slow, RFSH's fast) | 35.30 | 34.30 | 36.20 |

## mz80k_vram_write

**Sharp MZ-80K: the end of a write to the video RAM: write enable against the address switch.** The video RAM (two 2114s) is always selected. Its address comes through three 74LS157s whose select is the D000 block's chip select itself, from the 74154 that MREQ enables: while the CPU addresses the block they pass its address, otherwise the display counters. The write enable is that select or WR, a 74LS02 and a 74LS04. When a write ends WR and MREQ rise on one clock edge, both through IC35: the write enable must be gone before the multiplexers turn the address back to the display, or the byte also lands where the beam is. With the pins as timed, and with MREQ at its earliest and WR at its latest: the 2114 wants its address held until the write enable is high.

Circuit: Sharp MZ-80K service manual, circuit diagrams (4) and (6) of the CPU board (IC47 74154 output 13, IC23 74LS02, IC21 74LS04, IC38 to IC40 74LS157, IC41 and IC42 2114). Gate delays are datasheet typicals

WR and MREQ rise on one clock edge; one ends the write, the other turns the video RAM's address back to the display: which wins? The write enable, by 3 to 8 ns: it is high 54 to 71 ns after the clock edge and the address moves after that. The margin is the board's own, two gates against three; the chip's worst pin order takes 1 ns of it.

![the circuit simulated](mz80k_vram_write.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| write enable (pins as timed) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.13 | 1 (clean), 0.00 .. 4.13 |
| address held until the write enable is high (pins as timed) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| write enable (MREQ earliest, WR latest) | 1 | 1 (clean), 0.00 .. 3.63 | 1 (clean), 0.00 .. 3.13 | 1 (clean), 0.00 .. 4.13 |
| address held until the write enable is high (MREQ earliest, WR latest) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| write enable high after the CLK pin's falling edge, ns (pins as timed) | 59.50 | 70.20 | 54.20 |
| address still the CPU's after the write enable is high for, ns (pins as timed) | 6.40 | 4.50 | 7.70 |
| write enable high after the CLK pin's falling edge, ns (MREQ earliest, WR latest) | 59.80 | 70.80 | 54.50 |
| address still the CPU's after the write enable is high for, ns (MREQ earliest, WR latest) | 5.80 | 3.40 | 7.30 |

Sharp left this to the gates: two after WR against the 74154 and a multiplexer after MREQ. With typical parts the write enable, which carries the board's heaviest load, is high 3 to 8 ns before the address moves; a slow 74LS02 and a fast 74154 would use that up, whatever the CPU. An NMOS Z80A promises WR high within 80 ns of the clock edge and MREQ within 85 ns, with no order between them. The chip's two pins leave within a nanosecond of each other, and its worst order takes 1 ns of the margin away.

## sms_clock

**Sega Master System: clock straight from the video chip into the CLK pad.** The 315-5124 video chip's clock output is wired to the CPU's pin with nothing between: no resistor, no pull-up, no buffer. The same net runs on to pin 47 of the cartridge and the expansion connector. At 3.55 MHz, with a hold, into the chip's CLK pad with 15 pF and 20 pF more for the two connectors.

Circuit: Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 (IC5 315-5124 pin 34 to IC1 pin 6, CN3 and CN4 pin 47); the video chip's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken; the manual's test page shows a 5 V square wave there

One core clock per edge from the video chip, wired straight to the pin? Yes: rail to rail, 4 to 11 ns rise, whether the video chip's output is taken weak or strong.

![the circuit simulated](sms_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock, seven periods and a hold (weak video chip) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.61 | 12 (clean), -0.02 .. 5.55 |
| core clock, seven periods and a hold (strong video chip) | 12 | 12 (clean), -0.03 .. 5.09 | 12 (clean), -0.03 .. 4.62 | 12 (clean), -0.03 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (weak video chip) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (weak video chip) | 10.50 | 10.60 | 10.50 |
| core clock low / high, ns of 282 (weak video chip) | 137 / 145 | 137 / 145 | 136 / 146 |
| CLK pin low / high, V (strong video chip) | 0.00 / 5.00 | 0.00 / 4.50 | 0.00 / 5.50 |
| CLK rise 10-90 %, ns (strong video chip) | 4.10 | 4.10 | 4.10 |
| core clock low / high, ns of 282 (strong video chip) | 140 / 142 | 140 / 142 | 139 / 143 |

## sms_reset

**Sega Master System: RESET on a bare 100 kohm and 10 uF.** The Master System has no reset gate: R130 100 kohm to +5 V with a diode across it and C131 10 uF to ground are the whole circuit, and the node goes to the CPU, the video chip, the I/O chip and both connectors. The CPU's pin sees a ramp with a time constant of a second, about 2.5 V a second where it crosses the threshold, while the clock is already running. The chip's RESET pad is a Schmitt trigger (in_s). A ramp from 0.2 V to 0.2 V under the supply, in 20 us so that it can be simulated, with a 3.55 MHz sine of 0.3 V peak to peak between the board and the pad the whole time: the pad's core side should rise once. An input that switches back takes hysteresis smaller than the noise, however slow the ramp, so the short ramp asks the same question as the long one.

Circuit: Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 and its parts list (R130 100k, C131 10 uF, D100 1SS133); the noise is an assumption

RESET is a bare 100 kΩ and 10 µF, a ramp of a second with the clock running: does the pad's core side rise once? Yes, once, when the pin passes 1.5 to 1.7 V. A plain input pad in its place would switch 9 times on the same ramp: this board needs the Schmitt pad the chip has. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated.

![the circuit simulated](sms_reset.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RESET pad's core side while the reset capacitor charges | 1 | 1 (clean), -0.02 .. 5.01 | 1 (clean), -0.03 .. 4.50 | 1 (clean), -0.01 .. 5.51 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RESET level where the core side rises, V | 1.59 | 1.55 | 1.66 |
| the core side switches, times | 1 | 1 | 1 |
| with a plain input pad (in_c) in its place, times | 9 | 9 | 9 |

## sms_ram_refresh

**Sega Master System: RFSH straight to the work RAM's refresh pin, against MREQ.** The work RAM IC3 is a uPD4168, a dynamic RAM that looks static: it refreshes itself when its RFSH pin is pulsed while it is not selected. That pin is the CPU's RFSH pin, direct (the parts list has C125 180 pF on it, a note on the drawing says it is not fitted). The RAM's chip enable is MREQ decoded through two custom chips in a row, the video chip and the I/O chip. When an opcode read from RAM ends, MREQ rises and RFSH falls on one clock edge: the enable must be gone before the refresh pulse starts. One fetch at 3.55 MHz, with and without C125: RFSH at the RAM should switch once per edge, and the figure is how long after MREQ's rise at the CPU's pin the RAM sees RFSH low.

Circuit: Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 (IC3 uPD4168 pin 1 RFSH, pin 20 CE from IC4 315-5216 pin 2, CSRAM from IC5 315-5124 pin 15; C125). The two custom chips' delays are not published

The work RAM refreshes itself on the CPU's RFSH, and must not be selected then: how soon after MREQ does RFSH come? Sooner than from an NMOS Z80: RFSH is low at the RAM 2 ns after MREQ is high at the pin, and 25 to 57 ns after it with C125 (180 pF) fitted. Each edge is clean. Whether the RAM's enable is gone by then is up to two custom chips whose delays are not published: the first thing to check on a board.

![the circuit simulated](sms_ram_refresh.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RFSH at the RAM (C125 not fitted) | 2 | 2 (clean), -0.01 .. 5.01 | 2 (clean), -0.01 .. 4.51 | 2 (clean), -0.01 .. 5.51 |
| RFSH at the RAM (C125 180 pF fitted) | 2 | 2 (clean), -0.00 .. 5.00 | 2 (clean), -0.00 .. 4.50 | 2 (clean), -0.00 .. 5.50 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RFSH is low at the RAM after MREQ is high at the CPU's pin by, ns (C125 not fitted) | 1.70 | 2.10 | 1.50 |
| RFSH's fall from 2.0 to 0.8 V, ns (C125 not fitted) | 2.10 | 3.90 | 1.40 |
| RFSH is low at the RAM after MREQ is high at the CPU's pin by, ns (C125 180 pF fitted) | 35.30 | 57.10 | 24.80 |
| RFSH's fall from 2.0 to 0.8 V, ns (C125 180 pF fitted) | 13.80 | 24.70 | 8.80 |

The margin here is not the chip's to give. An NMOS Z80A promises MREQ high within 85 ns of the clock edge and RFSH low within 130 ns, with no minimum and no order; in practice its RFSH is the later of the two by some tens of nanoseconds, and that is the time the two custom chips have to take the RAM's enable away. This chip's RFSH is low at the RAM 2 ns after MREQ is high at its pin. If the enable takes longer than that through the video chip and the I/O chip, which is likely, RFSH falls while the RAM is still selected. Whether a uPD4168 then skips that refresh, or disturbs the read that is ending (the opcode is taken on that same clock edge, so the read is over), is for its datasheet and a board to say: it is the first thing to check on a Master System. C125 looks like Sega's own answer to the same question: with its 180 pF on the pin, this chip's RFSH is low at the RAM 25 to 57 ns after MREQ is high, and falls in 9 to 25 ns. A board without C125 can be given one.

## coleco_clock

**ColecoVision: clock from a 74LS74 with a PNP pull-up and R60 47 ohm into the CLK pad.** 7.16 MHz is halved in U8, a 74LS74. Its Q output alone would stop near 3.5 V, so Coleco adds Q2, a PNP transistor from +5 V to the same node, switched on by the flip-flop's other output through R13 1.1 kohm and C4 68 pF with R11 180 ohm from base to emitter: the capacitor kicks the transistor on at each rising edge. R60 47 ohm follows to the CPU's pin. The node also feeds the video chip's clock tripler (R62 270 ohm, C90 120 pF) and the sound chip's clock (1 kohm and 1 kohm to ground). At 3.58 MHz into the chip's CLK pad and 15 pF: the levels, and one core clock per edge?

Circuit: ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021), values checked against Coleco's Technical Manual parts list; Coleco's own schematic sheet is missing from every scan found. Q2 is taken as a 2N3906; the 74LS74's outputs are models

A 74LS74 output helped up by a PNP transistor, then 47 Ω: one core clock per edge? Yes: 0 V to the supply, 13 ns rise; the core's low half is 129 to 132 ns of 279. At 5 V and above the transistor model saturates, and as it is switched off its stored charge lifts the pin to 0.8 V over the supply for a few ns before the falling edge; at 4.5 V it does not. Q2's type is a guess and the kick is the model's: one to look at with a scope.

![the circuit simulated](coleco_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.02 .. 5.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin, highest, V (as drawn) | 5.77 | 4.53 | 6.29 |
| CLK pin low / high, V (as drawn) | 0.00 / 4.97 | 0.00 / 4.47 | 0.00 / 5.47 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 12.90 | 13.00 | 12.80 |
| core clock low / high, ns of 279 (as drawn) | 130 / 150 | 132 / 148 | 129 / 151 |

## coleco_wait

**ColecoVision: the wait state of every opcode fetch: a flip-flop that toggles on the edge the CPU looks on.** The other half of U8 makes the wait state. While M1 is low it toggles on every falling edge of the CPU's clock (it is clocked by the divider's other output, ahead of the CPU's pin), and when its Q is high a 74LS05 pulls WAIT low on R15 2.7 kohm. So WAIT goes low in T1, is let go on T2's falling edge, which is the edge the CPU looks on and must still see it low, and is pulled low again on the wait state's falling edge, where the CPU must still see it high: the board counts on the CPU having looked before the flip-flop and the 74LS05 have answered. The CPU's pin is taken 12 ns behind the flip-flop's clock (the divider's two outputs). With typical parts (13 and 15 ns), and with a fast 74LS05 (8 ns): the chip looks at WAIT 8 to 12 ns after the clock pin's falling edge.

Circuit: ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021) and Coleco's Technical Manual (U8 74LS74 pins 1-6, U22 74LS04, U7 74LS05 pins 3-4, R15 2.7k; its scope pictures of U1 pin 24). Delays are the datasheets' typicals; the chip looks at WAIT where it looks at NMI

The wait flip-flop toggles on the very clock edge on which the CPU looks at WAIT: has the chip looked before WAIT changes? Yes, by 9 to 13 ns with typical parts and by 2.5 to 6 ns if the 74LS05 is a fast one (8 ns): WAIT changes at the pad's core side 14 to 22 ns after the edge, and the chip looks 8 to 12 ns after it. An NMOS Z80 asks for no hold time here. It is the thinnest margin on this board and the first thing to check on a real one.

![the circuit simulated](coleco_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (typical parts) | 4 | 4 (clean), -0.02 .. 5.09 | 4 (clean), -0.03 .. 4.61 | 4 (clean), -0.01 .. 5.57 |
| one wait state and no more (typical parts) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (fast 74LS05) | 4 | 4 (clean), -0.02 .. 5.09 | 4 (clean), -0.03 .. 4.61 | 4 (clean), -0.01 .. 5.57 |
| one wait state and no more (fast 74LS05) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side when T2's falling edge looks (typical parts) | yes | yes | yes |
| WAIT falls at the pad's core side after the wait state's falling edge, ns (typical parts) | 21.30 | 21.80 | 21.10 |
| the chip has looked before that by, ns (typical parts) | 12.00 | 9.40 | 13.10 |
| WAIT is low at the pad's core side when T2's falling edge looks (fast 74LS05) | yes | yes | yes |
| WAIT falls at the pad's core side after the wait state's falling edge, ns (fast 74LS05) | 14.30 | 14.80 | 14.10 |
| the chip has looked before that by, ns (fast 74LS05) | 5.00 | 2.50 | 6.10 |
| the chip looks at WAIT after the clock pin's falling edge, ns | 9.30 | 12.40 | 8.00 |

## coleco_io_decoder

**ColecoVision: the I/O decoder with WR on a select input: a read strobe inside every write.** U6 (74LS138) decodes the ports: IORQ enables it, A7 to A5 pick the group, and WR is its lowest select input, so each group has a write output and a read output and nothing else tells them apart (RD is not connected, nor is M1). IORQ and WR fall on one clock edge and rise on another. Whenever IORQ is low and WR high, even for a moment, the read output of the group is selected: during a write to the video chip that is its CSR, which a real read uses to step the chip's address or clear its interrupt flag. As a write begins, with IORQ's pad at its earliest and WR's at its latest; as it ends, with WR's at its earliest and IORQ's at its latest; the 74LS138 typical (20 ns) and fast (12 ns). CSR should not move.

Circuit: ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021) (U6 74LS138: pin 1 WR, pin 4 IORQ, pin 12 to U9 pin 15, pin 13 to U9 pin 14)

WR is a select input of the I/O decoder: is the video chip's read strobe pulsed as a write to it begins or ends? No. IORQ is low with WR high for 0.2 to 2.2 ns at either end, which a 74LS138 does not answer, typical or fast: CSR does not move.

![the circuit simulated](coleco_io_decoder.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| the video chip's CSR (a write begins, 74LS138 20 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| the video chip's CSR (a write begins, 74LS138 12 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| the video chip's CSR (a write ends, 74LS138 20 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| the video chip's CSR (a write ends, 74LS138 12 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| IORQ low and WR high for, ns (a write begins, 74LS138 20 ns) | 1.30 | 2.20 | 0.90 |
| CSR, lowest, V (a write begins, 74LS138 20 ns) | 4.11 | 3.67 | 4.56 |
| IORQ low and WR high for, ns (a write begins, 74LS138 12 ns) | 1.30 | 2.20 | 0.90 |
| CSR, lowest, V (a write begins, 74LS138 12 ns) | 4.11 | 3.67 | 4.56 |
| IORQ low and WR high for, ns (a write ends, 74LS138 20 ns) | 0.30 | 0.50 | 0.20 |
| CSR, lowest, V (a write ends, 74LS138 20 ns) | 4.11 | 3.67 | 4.56 |
| IORQ low and WR high for, ns (a write ends, 74LS138 12 ns) | 0.30 | 0.50 | 0.20 |
| CSR, lowest, V (a write ends, 74LS138 12 ns) | 4.11 | 3.67 | 4.56 |

## pc8801_dma_handover

**NEC PC-8801: MREQ handed to the 8257 and back.** The 8257 DMA controller sits on the CPU's own strobe and address pins; the strobes have 5.1 kohm pull-ups and an LS244 behind them. This is the C64's AEC case: a pin let go by one driver and taken by another. The chip lets MREQ go high and unchanged (census.py), the pull-up holds it, the 8257 makes one memory read on it and lets go, the chip takes it up high. The LS244's output must show the 8257's one pulse and nothing at either hand-over.

Circuit: PC-8801 schematic as traced by Shuwa (8257 on the Z80's pins, 5.1 kohm pull-ups, LS244); the 8257's output is a model

MREQ is let go to the DMA controller and taken back: does it dip while nobody drives it? No: it stays at the supply, and the buffer behind it shows only the 8257's own pulse.

![the circuit simulated](pc8801_dma_handover.circuit.svg)

![pc8801_dma_handover](pc8801_dma_handover.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| MREQ line | 2 | 2 (clean), 0.07 .. 5.01 | 2 (clean), 0.07 .. 4.51 | 2 (clean), 0.08 .. 5.51 |
| LS244 output | 2 | 2 (clean), 0.00 .. 4.11 | 2 (clean), 0.00 .. 3.67 | 2 (clean), 0.00 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| MREQ let go, lowest before the 8257 drives, V | 5.00 | 4.49 | 5.50 |
| MREQ after the 8257 lets go, lowest, V | 3.67 | 3.23 | 4.12 |

## x1_dram_strobes

**Sharp X1: RAS and the CAS flip-flops' preset through an opcode fetch.** RAS of all eight DRAMs is a 74F32 copy of MREQ from the CPU's pin. The presets of the two 74S74 that make CAS and the multiplexer select come from IC47 (74LS27): MREQ from the pin, RFSH through an LS540, and the ROM select. When MREQ rises and RFSH falls on the edge that ends an opcode read, both of the NOR's inputs rise, RFSH's a buffer later. One opcode fetch with its refresh and the start of the next (the clock shortened to 120 ns; the edges are the chip's): RAS switches with MREQ's five edges and no more, the preset three times, and stays put through the refresh.

Circuit: Sharp X1 (CZ-800C) schematic, sheet 1 (IC73 74F32, IC47 74LS27, IC69 74LS540, IC89 74S74)

MREQ rises as RFSH falls on one clock edge: a sliver on RAS or on the CAS flip-flops' preset? No: both switch as often as the fetch asks, and the preset stays at 0 V through the refresh.

![the circuit simulated](x1_dram_strobes.circuit.svg)

![x1_dram_strobes](x1_dram_strobes.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| RAS (74F32) | 5 | 5 (clean), 0.00 .. 4.11 | 5 (clean), 0.00 .. 3.67 | 5 (clean), 0.00 .. 4.56 |
| preset of the CAS flip-flops (74LS27) | 3 | 3 (clean), 0.00 .. 3.72 | 3 (clean), 0.00 .. 3.22 | 3 (clean), 0.00 .. 4.22 |

| Figure | tt | ss | ff |
|---|---|---|---|
| preset during the refresh, highest, V | 0.00 | 0.00 | 0.00 |

## c128_bus_handover

**Commodore 128: address bus between the Z80 and the 8502, and WR while the Z80 is off.** The Z80 and the 8502 drive the same sixteen address wires. The 8502's AEC is the Z80's BUSAK through U37 (7406, 1 kohm pull-up) and U61 (74LS08): the 8502 comes on and goes off two gates and its own delay (40 ns taken) after BUSAK, while the Z80's pads follow the clock edge at once. Given back the bus, the chip drives its address against the 8502's for that long. One address line each way: the level in the fight, the current, and whether the line switches more than once per hand-over. WR (3.3 kohm pull-up) goes only to U31's latch, where any low pulse becomes a bus write: the latch through the grant and back.

Circuit: C128 schematic 310378 rev 7A (U37, U61, U31, RP2 1k, RP7 3k3); the 8502's outputs and its AEC delay are models

The Z80 and the 8502 share the address bus through BUSAK and AEC: a line switching twice, or a false write? No: each line changes once. Taking the bus back, the chip drives against the 8502 for about 70 ns (11 to 20 mA); WR and the write latch do not move.

![the circuit simulated](c128_bus_handover.circuit.svg)

![c128_bus_handover](c128_bus_handover.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| address line, Z80 1 and 8502 0 | 2 | 2 (clean), 0.03 .. 5.01 | 2 (clean), 0.03 .. 4.50 | 2 (clean), 0.03 .. 5.51 |
| address line, Z80 0 and 8502 1 | 2 | 2 (clean), 0.02 .. 2.85 | 2 (clean), 0.04 .. 2.40 | 2 (clean), 0.01 .. 3.30 |
| U31's write latch | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| Z80 drives 1 against the 8502's 0: line, V (chip) | 1.98 | 0.77 | 4.13 |
| Z80 drives 0 against the 8502's 1: line, V (chip) | 0.20 | 0.32 | 0.17 |
| current in that fight, mA (driving 1 / driving 0) | 19 / 4 | 11 / 3 | 20 / 5 |
| the 8502 is told to let go after the clock edge, ns (and takes 40 more) | 31.60 | 40.30 | 27.40 |
| WR let go, lowest, V | 4.99 | 4.47 | 5.49 |
| Z80 drives 1 against the 8502's 0: line, V (NMOS reference) | 0.23 | 0.18 | 0.28 |
| Z80 drives 0 against the 8502's 1: line, V (NMOS reference) | 0.42 | 0.32 | 0.54 |

The fight is the board's own, with any Z80: what changes is its outcome. The reference driver loses to the 8502 until that lets go. The chip's pad holds a low outright; a high it pulls to the level given, which at the typical corner is in the middle of TTL's band for the 70 ns or so of the fight, with the current given through both drivers. Either way the line changes once, and no strobe is active then. WR is let go high and taken up high and the latch does not move.

## softcard_bus_enable

**Z-80 SoftCard (Apple II): the card's bus enable from RFSH and BUSAK.** Every buffer of the card onto the Apple's bus, and its DMA request, hang on U1 (74LS00) of RFSH and BUSAK from the CPU's pins: the card has the bus only while both are high. In a bus grant that follows an opcode fetch RFSH rises and BUSAK falls on one clock edge (census.py): the NAND's output should stay high, and for as long as both pins are high it is told to go low, which would enable the buffers and pull DMA. RFSH's pad at its earliest, BUSAK's at its latest. Before that, RFSH falling alone, which releases the bus once. BUSAK is used on the card only with switch S1-2 closed, for a DMA card in a lower slot.

Circuit: Microsoft SoftCard rev E schematic (U1 74LS00, U3 74LS32, U2 74LS05, U13 74LS367); the Apple's DMA pull-up (1 kohm) and capacitance (60 pF) are assumptions

RFSH rises as BUSAK falls on one clock edge: does the NAND of the two turn the card's buffers on? No: both are high for 1.7 to 3.7 ns, and the NAND does not answer.

![the circuit simulated](softcard_bus_enable.circuit.svg)

![softcard_bus_enable](softcard_bus_enable.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| U1 pin 8, NAND of RFSH and BUSAK | 1 | 1 (clean), 0.01 .. 4.61 | 1 (clean), 0.01 .. 4.09 | 1 (clean), 0.01 .. 5.11 |
| buffer enable | 1 | 1 (clean), 0.00 .. 3.74 | 1 (clean), 0.00 .. 3.24 | 1 (clean), 0.00 .. 4.24 |
| Apple's DMA line | 1 | 1 (clean), 0.13 .. 4.82 | 1 (clean), 0.12 .. 4.31 | 1 (clean), 0.14 .. 5.32 |

| Figure | tt | ss | ff |
|---|---|---|---|
| RFSH and BUSAK both high for, ns | 2.30 | 3.70 | 1.70 |
| U1's output during that, lowest, V | 4.28 | 3.74 | 4.80 |
| buffer enable (high: off) during that, lowest, V | 3.69 | 3.19 | 4.19 |
| DMA line during that, lowest, V | 3.69 | 3.12 | 4.17 |

A rising pad passes the TTL threshold before a falling one (chip_same_edge_order), so the two pins are both high for the time given. Whether the NAND answers that is the verdict.

## bbcz80_clock

**BBC Micro (Acorn Z80 Second Processor): 6 MHz from a 74S04 with a PNP pull-up straight into the CLK pad.** 12 MHz is halved in a 74S74 and inverted by a 74S04 onto the CPU's pin, with nothing in series. A 2N3906 from +5 V (through R8 22 ohm) to the pin lifts the high level: its base is driven from the flip-flop's output through R5 1.2 kohm and C7 33 pF, with R6 220 ohm from base to emitter. Six TTL clock inputs share the net. At 6 MHz into the chip's CLK pad and 15 pF.

Circuit: Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC17 74S74, IC24 74S04 pins 3-4, Q1 2N3906, R5, R6, R8, C7). The 74S outputs are models

6 MHz from a 74S04 with a 2N3906 pulling the high level up and nothing in series: one core clock per edge? Yes: 0 V to within 0.1 V of the supply, 6 ns rise, halves of 81 and 85 ns. As on the ColecoVision the transistor model, saturated at 5 V and above, kicks the pin to 0.8 V over the supply for a few ns before each falling edge; the core's clock does not notice.

![the circuit simulated](bbcz80_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.08 | 6 (clean), -0.03 .. 4.62 | 6 (clean), -0.03 .. 5.57 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin, highest, V (as drawn) | 5.83 | 4.54 | 6.36 |
| CLK pin low / high, V (as drawn) | -0.03 / 4.92 | -0.03 / 4.43 | -0.02 / 5.41 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 6.10 | 6.00 | 6.20 |
| core clock low / high, ns of 167 (as drawn) | 81 / 85 | 81 / 85 | 81 / 85 |

## bbcz80_rom_wait

**BBC Micro (Acorn Z80 Second Processor): the wait state of every read from the boot ROM: four parts in half a clock.** The boot ROM, which also runs every data transfer over the Tube, is too slow for 6 MHz, so each read from it gets one wait state. A 74LS74 takes the ROM's output enable (MREQ and RD through two 74LS32) on T2's rising edge, and its answer passes a 74LS00 and two 74LS132 gates to the CPU's WAIT pin, which the CPU looks at on T2's falling edge: 83 ns later. A second flip-flop ends the wait a clock on, by the same path. With typical parts the path takes 53 ns to pull WAIT low and 65 ns to let it go, and with slow 74LS132 gates (22 ns each for 15) 67 and 79 ns. With every part at its datasheet's slowest it would take 84 ns, more than the half clock there is: that is the board's own limit with any Z80, and is not counted here. WAIT must be low when T2's falling edge looks; if it is not high again when the next one looks, the read takes two wait states.

Circuit: Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC22 74LS32, IC16 74LS74, IC21 74LS00, IC19 74LS132, CPU pin 24); the chip looks at WAIT where it looks at NMI

The boot ROM's wait state reaches the WAIT pin through a flip-flop and four gates in half a 6 MHz clock: in time for the chip? Yes: WAIT is low at the pad's core side 22 to 26 ns before the chip looks with typical parts, 8 to 12 ns before with slow 74LS132 gates, and each read gets one wait state. The chip looks 8 to 12 ns after the clock edge, later than an NMOS Z80B's datasheet asks for WAIT, so it is the easier customer here; with every part at its slowest the path is longer than the half clock for any Z80.

![the circuit simulated](bbcz80_rom_wait.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| WAIT pad's core side through one opcode fetch (typical parts) | 2 | 2 (clean), -0.03 .. 5.09 | 2 (clean), -0.03 .. 4.61 | 2 (clean), -0.02 .. 5.58 |
| WAIT is low when T2's falling edge looks (typical parts) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| WAIT pad's core side through one opcode fetch (slow 74LS132) | 2 | 2 (clean), -0.03 .. 5.10 | 2 (clean), -0.03 .. 4.60 | 2 (clean), -0.02 .. 5.58 |
| WAIT is low when T2's falling edge looks (slow 74LS132) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WAIT is low at the pad's core side before T2's falling edge looks, by ns (typical parts) | 22.90 | 25.50 | 21.80 |
| WAIT is high again before the next falling edge looks, by ns; negative: a second wait state (typical parts) | 21.60 | 23.60 | 20.90 |
| wait states in the read (typical parts) | 1 | 1 | 1 |
| WAIT is low at the pad's core side before T2's falling edge looks, by ns (slow 74LS132) | 9.00 | 11.60 | 7.90 |
| WAIT is high again before the next falling edge looks, by ns; negative: a second wait state (slow 74LS132) | 7.50 | 9.50 | 6.90 |
| wait states in the read (slow 74LS132) | 1 | 1 | 1 |
| the chip looks at WAIT after the clock pin's falling edge, ns | 9.30 | 12.40 | 8.00 |

## bbcz80_rom_latch

**BBC Micro (Acorn Z80 Second Processor): the boot ROM's paging latch: cleared by M1, MREQ and A15 as a fetch ends.** The latch that keeps the boot ROM in the memory map (IC15, a 74S74) is cleared, with no clock, whenever M1, MREQ and A15 are all active: the first opcode fetched from 8000h or above pages the ROM out. The three meet in a 74LS11: M1 through a 74S04, MREQ through a 74LS04, A15 direct, and a 74S04 after it drives the clear. When an opcode fetch from the ROM ends, M1 and MREQ rise and the address becomes the refresh address, all from one clock edge. If the I register holds 80h or more, A15 rises just as the other two leave: an overlap is a pulse on the latch's clear, and the ROM is gone in the middle of its own code. With the pins as timed, and with A15 at its earliest, the others at their latest and a fast 74LS11 (6 ns for 9).

Circuit: Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC24 74S04, IC25 74LS04, IC20 74LS11 pins 3-6, IC15 74S74 pin 1). That the boot ROM runs with A15 set in the I register is not checked

The latch that pages the boot ROM out is cleared by M1, MREQ and A15 together; as a fetch ends the refresh address may raise A15 while the others leave. A pulse? No. A15 is high within 2 ns of M1, about when M1's inverter lets go: whatever overlap there is is far shorter than the 74LS11 needs, and the latch's clear does not move.

![the circuit simulated](bbcz80_rom_latch.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| the latch's clear (pins as timed) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| the latch's clear (A15 earliest, M1 and MREQ latest, fast 74LS11) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| A15 is high after M1 is, by ns; negative: before (pins as timed) | 1.00 | 1.90 | 0.60 |
| the latch's clear, lowest, V (pins as timed) | 4.11 | 3.67 | 4.56 |
| A15 is high after M1 is, by ns; negative: before (A15 earliest, M1 and MREQ latest, fast 74LS11) | 0.50 | 1.00 | 0.30 |
| the latch's clear, lowest, V (A15 earliest, M1 and MREQ latest, fast 74LS11) | 4.11 | 3.67 | 4.56 |

## arcade_clock

**Pac-Man (arcade), Galaxian (arcade): clock from a 3-state buffer with a 220 ohm pull-up into the CLK pad.** Both Midway boards divide 18.432 MHz by three and by two and drive the CPU's pin from one section of a 3-state buffer that is always enabled, with 220 ohm to +5 V at the pin and nothing in series: a 74LS368 on Pac-Man (R20), a 74367 on Galaxian (R55). The flip-flop that makes the clock also clocks the video counters, so the CPU's clock is one buffer behind the board's own. At 3.072 MHz into the chip's CLK pad with 15 pF and 10 pF more.

Circuit: Midway Pac-Man manual, Dec. 1980, logic board sheet (8B 74LS368 pin 5, R20 220R); Midway Galaxian manual, Feb. 1980, logic board sheet (8D pin 13, R55 220R). The buffer's output is a model

A 3-state buffer with only 220 Ω to +5 V drives the pin on both Midway boards: one core clock per edge? Yes: 0.6 to 0.8 V to the supply, 13 to 14 ns rise, equal halves.

![the circuit simulated](arcade_clock.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| core clock over 3 periods (as drawn) | 6 | 6 (clean), -0.03 .. 5.09 | 6 (clean), -0.03 .. 4.61 | 6 (clean), -0.03 .. 5.55 |

| Figure | tt | ss | ff |
|---|---|---|---|
| CLK pin low / high, V (as drawn) | 0.69 / 5.00 | 0.62 / 4.50 | 0.76 / 5.50 |
| CLK rise, 10-90 % of its swing, ns (as drawn) | 13.30 | 13.70 | 13.00 |
| core clock low / high, ns of 326 (as drawn) | 162 / 163 | 162 / 163 | 162 / 164 |

## pacman_int_ack

**Pac-Man (arcade): the vector latch's clock at the end of an interrupt acknowledge.** Pac-Man keeps its interrupt vector in a latch that the program loads with an OUT. In the custom bus controller 6D, as Midway's own TTL substitute for it shows, half a '139 decodes IORQ and M1: both low puts the latch on the bus (the acknowledge), IORQ low with M1 high clocks it (any I/O cycle, with no RD, WR or address). When an acknowledge ends both rise from one clock edge. If M1 is high while IORQ is still low the decoder says "I/O cycle" for a moment and its return clocks the latch, with the bus just let go. M1's pad at its earliest with a light load, IORQ's at its latest with a heavier one; the '139 typical (20 ns) and fast (8 ns).

Circuit: Midway Pac-Man manual, Dec. 1980: "Z80 sync bus controller (285)" board M051-00932-B030 (U0 '139 pins 1-3 and 6, U7 '374 pin 11). The custom chip is taken to do what its substitute does; the '139 as a 74LS139

IORQ and M1 rise together as an interrupt acknowledge ends, and the decoder takes IORQ low with M1 high for an I/O cycle that clocks the vector latch: does it? No. M1 is high 1.5 to 4 ns before IORQ, far less than the '139 needs to answer, even a fast one: the latch's clock does not move.

![the circuit simulated](pacman_int_ack.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| vector latch's clock ('139 20 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| vector latch's clock ('139 8 ns) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| M1 is high before IORQ by, ns ('139 20 ns) | 2.20 | 4.00 | 1.50 |
| the latch's clock, lowest, V ('139 20 ns) | 4.11 | 3.67 | 4.56 |
| M1 is high before IORQ by, ns ('139 8 ns) | 2.20 | 4.00 | 1.50 |
| the latch's clock, lowest, V ('139 8 ns) | 4.11 | 3.67 | 4.56 |

## pacman_vector_latch

**Pac-Man (arcade): the interrupt vector latch clocked by the end of an OUT.** The same latch from the other side: an OUT loads it on the rising edge of the decoder's output, one '139 (24 ns at its slowest) after IORQ rises, with the data straight from the CPU's pins. At 3.072 MHz: how long is the data still there when the latch's clock arrives?

Circuit: Midway Pac-Man manual, Dec. 1980: board M051-00932-B030 (U0 '139, U7 '374); 5 ns is taken as the latch's need; bus capacitances are assumptions

The vector latch is clocked when IORQ rises, one '139 later: is the data still there? Yes: for 125 to 128 ns after the latch's clock; 5 ns is taken as its need.

![the circuit simulated](pacman_vector_latch.circuit.svg)

![pacman_vector_latch](pacman_vector_latch.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 44.00 | 54.50 | 39.20 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 127.10 | 124.70 | 127.80 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 44.00 | 54.50 | 39.20 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 127.20 | 124.80 | 127.90 |

## galaxian_write_enable

**Galaxian (arcade): a video RAM write that must wait: the write enable against WR.** Galaxian's CPU may write its video RAM only in the blanking. A flip-flop on the board's clock pulls WAIT low on T2's rising edge when the RAM is addressed during the picture; a second one, half a clock later, takes that to WEN, which shuts the write decoder 8M until the wait is over. That half clock later is T2's falling edge: the same edge on which the CPU drops WR. WEN goes low one 7474 after the board's clock; WR reaches the decoder one buffer after the CPU's pin, and the CPU's own clock is that same buffer behind the board's. If WR gets there first the decoder opens until WEN arrives, and the byte is written while the picture is using the RAM. WR's pad at its earliest; with typical parts (7474 20 ns, 74367 10 ns, 74138 20 ns) and with the 7474 at its slowest and the others fast (40, 6 and 12 ns): the write strobe should not move.

Circuit: Midway Galaxian manual, Feb. 1980, logic board sheet M051-00866-A015 (6C and 6S 7474, 8D 74367, 8M 74138 pins 4-6 and 13). Delays are the datasheets' typical and extreme figures

A write to the video RAM during the picture must wait: WEN shuts the write decoder on the clock edge on which the CPU drops WR. Which is there first? WEN, by 12 to 26 ns with typical parts. With the slowest 7474 its datasheet allows (40 ns) and a fast buffer and decoder, WR is first by 1 to 15 ns, and at the fast corner a full write pulse gets out while the picture is using the RAM. This chip drops WR 14 to 28 ns after the clock edge. An NMOS Z80A taken to drop it after 40 ns, half of what its datasheet allows, leaves WEN 18 ns ahead even with those parts: the board counts on a CPU that slow.

![the circuit simulated](galaxian_write_enable.circuit.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| video RAM write strobe (typical parts) | 0 | 0 (clean), 4.11 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 0 (clean), 4.56 .. 4.56 |
| video RAM write strobe (slowest 7474, fast buffer and decoder) | 0 | 0 (clean), 3.49 .. 4.11 | 0 (clean), 3.67 .. 3.67 | 2 (double), 0.02 .. 4.56 |

| Figure | tt | ss | ff |
|---|---|---|---|
| WR falls at the pin after the CLK pin's falling edge, ns (typical parts) | 18.20 | 27.50 | 14.00 |
| WEN is low at the decoder before WR is, by ns; negative: WR is first (typical parts) | 16.40 | 25.80 | 12.20 |
| the write strobe, lowest, V (typical parts) | 4.11 | 3.67 | 4.56 |
| WR falls at the pin after the CLK pin's falling edge, ns (typical parts, NMOS Z80) | 47.30 | 46.50 | 48.10 |
| WEN is low at the decoder before WR is, by ns; negative: WR is first (typical parts, NMOS Z80) | 45.50 | 44.80 | 46.30 |
| the write strobe, lowest, V (typical parts, NMOS Z80) | 4.11 | 3.67 | 4.56 |
| WR falls at the pin after the CLK pin's falling edge, ns (slowest 7474, fast buffer and decoder) | 18.20 | 27.50 | 14.00 |
| WEN is low at the decoder before WR is, by ns; negative: WR is first (slowest 7474, fast buffer and decoder) | -11.00 | -1.30 | -15.40 |
| the write strobe, lowest, V (slowest 7474, fast buffer and decoder) | 3.49 | 3.67 | 0.02 |
| WR falls at the pin after the CLK pin's falling edge, ns (slowest 7474, fast buffer and decoder, NMOS Z80) | 47.30 | 46.50 | 48.10 |
| WEN is low at the decoder before WR is, by ns; negative: WR is first (slowest 7474, fast buffer and decoder, NMOS Z80) | 18.20 | 17.70 | 18.70 |
| the write strobe, lowest, V (slowest 7474, fast buffer and decoder, NMOS Z80) | 4.11 | 3.67 | 4.56 |

With typical parts WEN is at the decoder 12 to 26 ns before WR and the strobe does not move. With a 7474 as slow as its datasheet allows (40 ns) and the buffer and decoder fast, WR is first by 1 to 15 ns and at the fast corner the decoder lets a full pulse through. An NMOS Z80A drops WR later after the clock edge than this chip does (14 to 28 ns here; the datasheet gives the NMOS part up to 80 ns and no minimum), so the original has more room, though no more of a guarantee. The NMOS Z80 case takes half of that, 40 ns, as an assumption: WR is then at the pin 47 ns after the clock edge, and WEN is ahead by 45 ns with typical parts and by 18 ns with the slowest 7474.

## galaxian_latch_write

**Galaxian (arcade): control latch 9N closed by the end of a write.** 9N (74259) holds the interrupt enable, the star field and the flip bits. It is open while a decode of MREQ, the address and WR is low, and keeps what is on its data input when that rises: WR through the 74367 buffer and the 74138 at their slowest (16 and 27 ns), with the data through the bus transceiver. At 3.072 MHz: how long is the data still there when the latch closes?

Circuit: Midway Galaxian manual, Feb. 1980, logic board sheet (8D 74367, 8M 74138 pin 9, 9N 74259 pins 13 and 14, 9B 74LS245); 5 ns is taken as the latch's need; bus capacitances are assumptions

Control latch 9N closes when WR, through a buffer and a decoder, rises: is the data still there? Yes: for 104 to 108 ns after the latch closes; 5 ns is taken as its need.

![the circuit simulated](galaxian_latch_write.circuit.svg)

![galaxian_latch_write](galaxian_latch_write.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| a 0 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| a 1 written: data held past the latch's clock for the 5 ns it needs | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| latch clock rises after the CLK pin's falling edge, ns (a 0 written) | 64.00 | 74.80 | 59.00 |
| data pin still at its level after the latch's clock for, ns (a 0 written) | 107.10 | 104.40 | 108.00 |
| latch clock rises after the CLK pin's falling edge, ns (a 1 written) | 64.00 | 74.80 | 59.00 |
| data pin still at its level after the latch's clock for, ns (a 1 written) | 107.10 | 104.50 | 108.00 |
