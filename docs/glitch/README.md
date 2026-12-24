# Can a pad switch twice?

What `glitch/` found, as `glitch/run.py` wrote it (do not edit: `make glitch-results`). What the scenarios are,
how the boards were read from their schematics and what the models leave out: [`glitch/README.md`](../../glitch/README.md).

ngspice 45, PDK `354ca965b3ea`; corners tt 25 °C 5 V, ss 125 °C 4.5 V, ff -40 °C 5.5 V.

| Machine | Scenario | tt | ss | ff | Expected |
|---|---|---|---|---|---|
| chip | [data pad let go while its image changes](#chip_data_release) | clean | clean | clean | clean |
| chip | [address pad taken up with a new address](#chip_address_takeup) | clean | clean | clean | clean |
| chip | [MREQ IORQ RD WR let go and taken up in a bus grant](#chip_strobe_grant) | clean | clean | clean | clean |
| chip | [BUSAK falling against the bus pads letting go](#chip_busak_release) | clean | clean | clean | clean |
| chip | [CLK pad on slow and noisy edges](#chip_clock_slow_edge) | clean | clean | clean | clean |
| chip | [two pins changing on one clock edge: which reaches a TTL input first](#chip_same_edge_order) | clean | clean | clean | clean |
| ZX81 | [clock stage TR2 into the CLK pad](#zx81_clock) | clean | clean | clean | clean |
| ZX81 | [HALT through TR1 onto the NMI and WAIT pins](#zx81_halt_nmi_wait) | double | double | double | double |
| ZX Spectrum Issue 2 | [clock stage TR3 into the CLK pad, with the clock held](#spectrum_clock) | clean | clean | clean | clean |
| ZX Spectrum Issue 2 | [clock stage TR3 as issue 2 was built: a diode across R24](#spectrum2_clock) | clean | clean | clean | clean |
| ZX Spectrum Issue 2 | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean |
| ZX Spectrum Issue 2 | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean |
| ZX Spectrum Issue 2 | [upper RAM's RAS, address select and CAS through an opcode fetch](#spectrum_upper_ram) | clean | clean | clean | clean |
| ZX Spectrum Issue 2 | [RFSH tied to the lower RAM's RAS through R57](#spectrum2_rfsh_ras) | runt | clean | runt | runt |
| ZX Spectrum Issue 2 | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double |
| ZX Spectrum Issue 3 | [clock stage TR3 into the CLK pad, with the clock held](#spectrum_clock) | clean | clean | clean | clean |
| ZX Spectrum Issue 3 | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean |
| ZX Spectrum Issue 3 | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean |
| ZX Spectrum Issue 3 | [upper RAM's RAS, address select and CAS through an opcode fetch](#spectrum_upper_ram) | clean | clean | clean | clean |
| ZX Spectrum Issue 3 | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double |
| ZX Spectrum 128K | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean |
| ZX Spectrum 128K | [IORQ to the ULA behind R27, with TR6 from A0](#spectrum_iorq_gate) | clean | clean | clean | clean |
| ZX Spectrum 128K | [upper RAM's RAS and CAS from the ZX8401 through an opcode fetch](#spectrum128_upper_ram) | clean | clean | clean | clean |
| ZX Spectrum 128K | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double |
| ZX Spectrum 128K | [sound chip's BDIR behind R124 and D27 at the end of a register read](#spectrum128_ay) | double | double | double | double |
| ZX Spectrum +2A | [clock from the gate array through R45 into the CLK pad](#plus2a_clock) | clean | clean | clean | clean |
| ZX Spectrum +2A | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double |
| ZX Spectrum +2A | [INT and WAIT pulled low by the gate array through diodes](#plus2a_int_wait) | clean | clean | clean | clean |
| ZX Spectrum +2A | [printer latch IC14 clocked by the gate array at the end of an I/O write](#plus2a_printer_latch) | clean | clean | clean | clean |
| MSX (Philips VG8020) | [I/O decoder U22 at the end of an interrupt acknowledge](#msx_inta_decode) | clean | clean | clean | clean |
| Amstrad CPC464 | [IORQ down the unbuffered expansion connector](#cpc464_expansion_line) | clean | clean | clean | clean |
| Amstrad CPC464 | [printer latch IC106 clocked by the end of an I/O write](#cpc464_printer_latch) | clean | clean | clean | clean |
| TRS-80 Model I | [HALT back into the chip's own NMI](#trs80_halt_nmi) | clean | clean | clean | clean |
| TRS-80 Model I | [port FF latch Z59 clocked by the end of an I/O write](#trs80_port_ff_latch) | clean | clean | clean | clean |
| Luxor ABC 80 | [clock from a 7474 with R8 330 ohm into the CLK pad](#abc80_clock) | clean | clean | clean | clean |
| Luxor ABC 80 | [RAS, address select and CAS of the 16K RAM through an opcode fetch](#abc80_ram_strobes) | clean | clean | clean | clean |
| Luxor ABC 80 | [NMI from the vertical sync through R14, C44 and a 74LS132](#abc80_nmi) | clean | clean | clean | clean |
| Luxor ABC 80 | [sound latch G7 clocked by the end of an I/O write](#abc80_sound_latch) | clean | clean | clean | clean |
| NEC PC-8801 | [MREQ handed to the 8257 and back](#pc8801_dma_handover) | clean | clean | clean | clean |
| Sharp X1 | [RAS and the CAS flip-flops' preset through an opcode fetch](#x1_dram_strobes) | clean | clean | clean | clean |
| Commodore 128 | [address bus between the Z80 and the 8502, and WR while the Z80 is off](#c128_bus_handover) | clean | clean | clean | clean |
| Z-80 SoftCard (Apple II) | [the card's bus enable from RFSH and BUSAK](#softcard_bus_enable) | clean | clean | clean | clean |

Schematics the boards were read from:

- ZX81: [Sinclair circuit diagram](https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX81/Service%20and%20Assembly%20Manual/ZX81%20Circuit%20Diagram.gif), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZX81_ServiceManualAndAssemblyInstructions.pdf)
- ZX Spectrum Issue 2: [circuit diagram, issue 2](https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf). As built, and with Sinclair's "mandatory modification", which makes its clock stage issue 3's. Boards with the 5C102 ULA and its added 74LS00 are not simulated.
- ZX Spectrum Issue 3: [circuit diagrams, issues 3 and 3B](https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf). Issue 3B is the same on every net here; issues 4A and 4B differ by C64 (180 pF). Issue 6A with a Ferranti ULA is this board with the 128K's upper RAM circuit.
- ZX Spectrum 128K: [circuit diagrams (I. Worsley's redraw)](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/Circuit%20Diagrams/), [the ZX8401 reconstructed (J. L. Novellon), not Mullard's](https://trastero.speccy.org/cosas/JL/pcf1306p/PCF1306P.html), [service manual](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/). Its clock stage has 100 pF more on TR3's base (C129) and is not simulated. What is inside the ZX8401 is a third party's reconstruction. The grey +2 (Z70500) is this board with a 74HCU04 and 47 ohm in the clock, which the chip's pad takes cleanly.
- ZX Spectrum +2A: [circuit diagram, +2A / +3](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Circuit%20Diagrams/XL/), [Amstrad service manuals, +2A / +3 and the +2B / +3B amendment](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Service%20Manuals/). Board Z70830, the +3's without the disk parts; the +2B (Z70833) is the same on these nets. The data bus split, the paging latches, the RAM's strobes and the sound chip's control are inside the gate array: what the CPU's pins meet there is not published.
- MSX (Philips VG8020): [Philips VG 8020/00 service manual](https://archive.org/details/philipsvg8020sm)
- Amstrad CPC464: [Amstrad service manual, 1985](https://archive.org/details/Amstrad_CPC464_Service_Manual_1985_Amstrad_Consumer_Electronics)
- TRS-80 Model I: [Technical Reference Handbook, 2nd edition](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_2nd_1982_Radio_Shack), [1st edition (sheet 1)](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_1st_1978_Radio_Shack)
- Luxor ABC 80: [Luxor service manual, circuit diagram on p. 51](https://www.abc80.net/archive/luxor/ABC80/ABC80-servicemanual.pdf). The RAM's write strobe, the video RAM's switch between the CPU and the picture, the keyboard PIO's interrupt and the bus connector's drivers are not simulated.
- NEC PC-8801: [the trace in "PC-8801 N88-BASIC" (Shuwa), not NEC's drawing](https://archive.org/details/PC-8801N88-BASIC)
- Sharp X1: [CZ-800C schematic](https://eaw.app/sharpx1-manuals)
- Commodore 128: [schematic 310378 rev 7A](http://www.zimmers.net/anonftp/pub/cbm/schematics/computers/c128/), [Programmer's Reference Guide, ch. 16](https://www.pagetable.com/docs/Commodore%20128%20Programmer's%20Reference%20Guide.pdf)
- Z-80 SoftCard (Apple II): [rev E schematic](https://mirrors.apple2.org.za/Apple%20II%20Documentation%20Project/Interface%20Cards/Z80%20Cards/Microsoft%20SoftCard/)

## chip_data_release

**chip: data pad let go while its image changes.** Every write ends with the data pads' enable falling on the same rising clock edge on which the core's data image changes (census.py). The image is at the pad before the enable (arrivals.py), so for that long the pad pushes the pin toward the new image, then lets go. Simulated with this corner's longest such time over all eight pads and min / nominal / max wiring, into 10, 30 and 100 pF, in both directions. The verdict is read at 30 pF: a Z80's data bus carries a ROM, a RAM and its wiring at the least.

Circuit: the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board

Does a data pad drive the next value before it lets go? Yes, for 1.4 to 3.8 ns: the pin moves 0.5 to 0.6 V at 30 pF and floats there, half a clock after WR has risen. No logic level is reached.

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

The pin is pushed for 1.4 to 3.8 ns and moves 0.5 to 0.6 V at 30 pF, under 0.2 V at 100 pF, and then floats there: it does not come back by itself and does not reach a logic level. It happens half a clock after WR has risen, when nothing reads the data bus. On a bare pin (10 pF) the push reaches the 0.8 - 2.0 V band.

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
