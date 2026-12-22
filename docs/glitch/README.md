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
| ZX Spectrum 48K | [clock stage TR3 into the CLK pad, with the clock held](#spectrum_clock) | clean | clean | clean | clean |
| ZX Spectrum 48K | [data bus behind R1-R8: the end of a write, and a write against the video RAM](#spectrum_data_bus) | clean | clean | clean | clean |
| ZX Spectrum 48K | [upper RAM's RAS, address select and CAS through an opcode fetch](#spectrum_upper_ram) | clean | clean | clean | clean |
| ZX Spectrum 48K | [NMI let go on its 10k pull-up while MREQ falls beside it](#spectrum_nmi_release) | double | double | double | double |
| ZX Spectrum 48K | [the same with a stronger pull-up on NMI](#spectrum_nmi_release_pullup) | clean | clean | clean | clean |
| ZX Spectrum 48K | [the same with a Schmitt-trigger pad on NMI, which this chip does not have](#chip_nmi_schmitt) | double | double | double | double |
| ZX Spectrum 128K | [sound chip's BDIR behind R124 and D27 at the end of a register read](#spectrum128_ay) | double | double | double | double |
| MSX (Philips VG8020) | [I/O decoder U22 at the end of an interrupt acknowledge](#msx_inta_decode) | clean | clean | clean | clean |
| Amstrad CPC464 | [IORQ down the unbuffered expansion connector](#cpc464_expansion_line) | clean | clean | clean | clean |
| Amstrad CPC464 | [printer latch IC106 clocked by the end of an I/O write](#cpc464_printer_latch) | clean | clean | clean | clean |
| TRS-80 Model I | [HALT back into the chip's own NMI](#trs80_halt_nmi) | clean | clean | clean | clean |
| TRS-80 Model I | [port FF latch Z59 clocked by the end of an I/O write](#trs80_port_ff_latch) | clean | clean | clean | clean |
| NEC PC-8801 | [MREQ handed to the 8257 and back](#pc8801_dma_handover) | clean | clean | clean | clean |
| Sharp X1 | [RAS and the CAS flip-flops' preset through an opcode fetch](#x1_dram_strobes) | clean | clean | clean | clean |
| Commodore 128 | [address bus between the Z80 and the 8502, and WR while the Z80 is off](#c128_bus_handover) | clean | clean | clean | clean |
| Z-80 SoftCard (Apple II) | [the card's bus enable from RFSH and BUSAK](#softcard_bus_enable) | clean | clean | clean | clean |

Schematics the boards were read from:

- ZX81: [Sinclair circuit diagram](https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX81/Service%20and%20Assembly%20Manual/ZX81%20Circuit%20Diagram.gif), [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZX81_ServiceManualAndAssemblyInstructions.pdf)
- ZX Spectrum 48K: [service manual](https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf), [circuit diagrams, issues 2, 3, 3B](https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/)
- ZX Spectrum 128K: [circuit diagrams (I. Worsley's redraw)](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/Circuit%20Diagrams/), [service manual](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/)
- MSX (Philips VG8020): [Philips VG 8020/00 service manual](https://archive.org/details/philipsvg8020sm)
- Amstrad CPC464: [Amstrad service manual, 1985](https://archive.org/details/Amstrad_CPC464_Service_Manual_1985_Amstrad_Consumer_Electronics)
- TRS-80 Model I: [Technical Reference Handbook, 2nd edition](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_2nd_1982_Radio_Shack), [1st edition (sheet 1)](https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_1st_1978_Radio_Shack)
- NEC PC-8801: [the trace in "PC-8801 N88-BASIC" (Shuwa), not NEC's drawing](https://archive.org/details/PC-8801N88-BASIC)
- Sharp X1: [CZ-800C schematic](https://eaw.app/sharpx1-manuals)
- Commodore 128: [schematic 310378 rev 7A](http://www.zimmers.net/anonftp/pub/cbm/schematics/computers/c128/), [Programmer's Reference Guide, ch. 16](https://www.pagetable.com/docs/Commodore%20128%20Programmer's%20Reference%20Guide.pdf)
- Z-80 SoftCard (Apple II): [rev E schematic](https://mirrors.apple2.org.za/Apple%20II%20Documentation%20Project/Interface%20Cards/Z80%20Cards/Microsoft%20SoftCard/)

## chip_data_release

**chip: data pad let go while its image changes.** Every write ends with the data pads' enable falling on the same rising clock edge on which the core's data image changes (census.py). The image is at the pad before the enable (arrivals.py), so for that long the pad pushes the pin toward the new image, then lets go. Simulated with this corner's longest such time over all eight pads and min / nominal / max wiring, into 10, 30 and 100 pF, in both directions. The verdict is read at 30 pF: a Z80's data bus carries a ROM, a RAM and its wiring at the least.

Circuit: the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board

What could happen: The data pads' enable falls on the same clock edge on which the data behind them changes: the pad could drive the new value before it lets go.

Found: It does, for 1.4 to 3.8 ns: the pin moves 0.5 to 0.6 V at 30 pF, under 0.2 V at 100 pF, half a clock after WR has risen.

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

What could happen: The address pads are turned on as a new address arrives: the old address could be driven first.

Found: The address is at the pad 0.1 to 4.2 ns before its enable; the pin moves under 0.1 V.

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

What could happen: A strobe let go for a bus grant, or taken up after it, could dip: the 6510's R/W on a C64.

Found: MREQ, IORQ, RD and WR are let go high and taken up high; the pin stays at the supply.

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

What could happen: BUSAK falls on the clock edge on which the chip lets its bus go: it could tell another bus master to drive while a pad is still driving.

Found: With BUSAK at its earliest on 15 pF and the last pad at its latest, BUSAK passes 1.3 V 0.8 to 2.4 ns after that pad has let go.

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

What could happen: A slow or noisy CLK edge could clock the core twice.

Found: One core clock per edge with edges of 30 ns to 2 us and 0.3 V of noise; the pad's hysteresis is 0.30 to 0.35 V.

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

What could happen: Two pins that change on one clock edge in opposite directions (MREQ rising as RFSH falls): a gate on both could see a sliver.

Found: A rising pin passes 1.3 V 4 to 8 ns before a falling one at equal loads: both are high that long, and never both low unless the rising pin carries several times the load.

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

What could happen: The transistor clock stage's edges at the CLK pad: a second core clock.

Found: Full swing, 14 ns rise; one core clock per edge.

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

What could happen: HALT's edge goes through C1 and TR1 into the NMI line while the ULA holds it low: a second falling edge on NMI.

Found: The line is lifted to 1.7 to 2.8 V for 19 to 36 ns (weak ULA model) and the pad's core side follows. The chip takes no second NMI: no clock edge sees so short a high, and its NMI latch is held clear during the response (nmi_window.py).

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

The chip's HALT edge puts its charge through C1 and TR1's base into the NMI line within a few nanoseconds, where the reference driver takes tens: the line is lifted to the figure given while the ULA holds it low, and with the weak ULA model (and with the strong one at the fast corner) the NMI pad's core side goes high and low again: a second falling edge on NMI. The weak model is the floor: the board itself asks the ULA to sink 5.4 mA here through R17 and R1. The second edge does nothing in this chip, for two reasons that nmi_window.py checks on the RTL: the lift is over within tens of nanoseconds of the clock edge that raised HALT, so neither of the core's samplers sees NMI high, and a fall with no high seen before it is no new edge; and for the first ten T-states after HALT rises (the NMI response) the core holds its NMI latch clear, as the NMOS Z80 does. A resistor of a few hundred ohms in series with HALT on an adapter removes the lift.

## spectrum_clock

**ZX Spectrum 48K: clock stage TR3 into the CLK pad, with the clock held.** Issue 3B: the ULA's phi-CPU-bar (R73 1k to +5 V) drives TR3 (ZTX313) through R24 1k with C67 100 pF across it; the collector, R25 180 ohm to +5 V, is the CPU's clock at 3.5 MHz. Two periods, then the ULA holds the clock high for a contended access (three periods), then two more. Into the chip's CLK pad and 15 pF: levels, edges, and one switch of the core's clock per edge.

Circuit: Sinclair service manual drawing, issue 3B (TR3, R24, R25, R73, C67); the ULA's output is a model

What could happen: The transistor clock stage's edges at the CLK pad, and the ULA holding the clock: a second core clock.

Found: Full swing, 8 ns rise; one core clock per edge, through the hold too.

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

**ZX Spectrum 48K: data bus behind R1-R8: the end of a write, and a write against the video RAM.** The CPU's side of a data line carries the ROM, eight upper RAMs, the edge connector (60 pF taken) and an 8k2 pull-up; R1-R8, 470 ohm, lead to the ULA and the lower RAM (40 pF). First the end of a write: the pad lets go as its image changes (chip_data_release) on this bus, low and high. Then the CPU writes a 1 while a 4116 on the far side drives a 0 for the ULA: the level the ULA reads, the chip against the NMOS reference.

Circuit: Sinclair service manual drawing, issue 3B (R1-R8 470R, R9-R16 8k2); capacitances estimated; the 4116's output from its datasheet's 4.2 mA at 0.4 V

What could happen: The data pads behind R1-R8: the push at the end of a write, and the CPU writing a 1 while the video RAM drives a 0 for the ULA on the other side.

Found: No extra switching. The ULA reads the RAM's 0 at 0.6 to 0.9 V against the chip (0.2 V against the NMOS reference), with 6 to 9 mA through the resistor.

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

## spectrum_upper_ram

**ZX Spectrum 48K: upper RAM's RAS, address select and CAS through an opcode fetch.** The upper 32K gets all its strobes from the CPU's pins: RAS is MREQ through IC23 (74LS32); the address multiplexers' select is IC23's OR of MREQ delayed by R71 / C63 (220 ohm, 47 pF) and IC24's NAND of A15 with the NAND of WR and RD; CAS is IC23's OR of RAS and the select delayed by R70 / C64 (220 ohm, 100 pF). An opcode fetch from the upper RAM at 3.5 MHz and its refresh with A15 low: A15 rises, MREQ and RD fall on one clock edge, MREQ and RD rise as A15 falls on another, then MREQ's refresh pulse. RAS must fall and rise twice, the select and CAS once; and the select must leave the row address on the RAMs long enough after RAS.

Circuit: Sinclair service manual drawing, issue 3B, and its Fig. 1.2 (IC23 74LS32, IC24 74LS00, R70, R71, C63, C64; IC15-IC22 4532 / 3732); gate delays 10 ns; capacitances of the RAS and CAS lines are assumptions

What could happen: RAS, the address multiplexers' select and CAS of the upper 32K are gates and two RC delays on MREQ, RD, WR and A15: pins that change on one clock edge with a different skew could make a sliver of CAS or cut the row address short.

Found: RAS falls and rises twice, the select and CAS once. The select follows RAS by 26 to 29 ns and CAS the select by 44 to 50 ns; nothing but RAS moves in the refresh.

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

**ZX Spectrum 48K: NMI let go on its 10k pull-up while MREQ falls beside it.** NMI on a Spectrum is R28, 10k to +5 V, the CPU pin and the edge connector: whatever pulls it low (a snapshot button, an interface's open collector) lets it rise on that resistor, about 20 mV a nanosecond through the pad's threshold. If the chip's MREQ pin falls just then, capacitance between the two tracks takes the line back down. Sixteen copies of the line (15 pF), let go 4 ns apart around that MREQ edge, with 1, 2 and 4 pF to MREQ: does the NMI pad's core side fall a second time, and has the chip's falling-edge sampler seen it high first (OpenSTA: when that sampler takes the pad)? That is a second NMI from one press.

Circuit: Sinclair service manual drawing, issue 3B (R28 10k; NMI at the CPU and edge connector only); the coupling capacitance is not on any drawing: 1 to 4 pF is a guess at two tracks that run from the CPU to the edge connector (pins 17 and 19, HALT between them)

What could happen: NMI rises slowly on R28 when it is let go; MREQ falling beside it can take it back under the pad's threshold: a second NMI from one press.

Found: With 1 pF between the tracks, never. With 2 pF, for 8 to 12 ns of release timing at the typical and fast corners, one or two releases in a hundred; with 4 pF for 24 ns or more at every corner. The coupling is a guess, and what an NMOS Z80 does with so short a dip is not known.

![spectrum_nmi_release](spectrum_nmi_release.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMIs from one release, 2 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |
| NMIs from one release, 4 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI line taken down by, V (1 pF) | 0.11 | 0.04 | 0.17 |
| release timings that give the pad's core side a second falling edge, ns wide (1 pF) | 0.00 | 0.00 | 8.00 |
| of those seen high first, a second NMI, ns wide (1 pF) | 0.00 | 0.00 | 0.00 |
| core side low for, ns (1 pF) | - | - | 4.6 to 11.6 |
| NMI line taken down by, V (2 pF) | 0.33 | 0.22 | 0.42 |
| release timings that give the pad's core side a second falling edge, ns wide (2 pF) | 16.00 | 8.00 | 16.00 |
| of those seen high first, a second NMI, ns wide (2 pF) | 8.00 | 0.00 | 12.00 |
| core side low for, ns (2 pF) | 5.9 to 22.6 | 8.1 to 18.0 | 7.5 to 20.8 |
| NMI line taken down by, V (4 pF) | 0.73 | 0.57 | 0.87 |
| release timings that give the pad's core side a second falling edge, ns wide (4 pF) | 36.00 | 36.00 | 28.00 |
| of those seen high first, a second NMI, ns wide (4 pF) | 28.00 | 24.00 | 24.00 |
| core side low for, ns (4 pF) | 18.7 to 48.4 | 8.8 to 47.1 | 24.8 to 45.8 |

Found by a ChatGPT review of this chip and reproduced here. The chip takes NMI as the NMOS Z80 does, in a flip-flop clocked by the pin, so a dip of a few nanoseconds counts once a sampler has seen the pin high (nmi_window.py); and its input pad has no hysteresis. The line rises 20 mV a nanosecond and MREQ's edge takes it down by 0.04 to 0.17 V with 1 pF between them, 0.2 to 0.4 V with 2 pF and 0.6 to 0.9 V with 4 pF. With 1 pF no release timing gives a second NMI. With 2 pF a window of 8 to 12 ns of release timing does at the typical and fast corners, none at the slow one; with 4 pF one of 24 ns or more at every corner. MREQ falls every 600 ns or so while a program runs, so that is one or two releases in a hundred at 2 pF, if nothing else falls beside NMI. The coupling is a guess: the tracks have not been measured. Whether an NMOS Z80's input answers a dip this short is not known. Only a board that lets NMI rise on the pull-up is exposed (a button, an open collector); a totem-pole output is not. A stronger pull-up removes it (spectrum_nmi_release_pullup); a Schmitt pad moves it to more coupling (chip_nmi_schmitt).

## spectrum_nmi_release_pullup

**ZX Spectrum 48K: the same with a stronger pull-up on NMI.** spectrum_nmi_release with 2.2k to +5 V in place of 10k (2.7k beside the board's R28 on an adapter; a ChatGPT review found the same value on the Amstrad CPC464): the line rises through the threshold five times faster. 2 and 4 pF to MREQ.

Circuit: as spectrum_nmi_release; the pull-up is the remedy tried

What could happen: The same, with the pull-up an adapter could add.

Found: On 2.2k no release timing gives a second NMI, with 2 pF or with 4 pF.

![spectrum_nmi_release_pullup](spectrum_nmi_release_pullup.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMIs from one release (2.2k, 2 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| NMIs from one release (2.2k, 4 pF) | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI line taken down by, V (2.2k, 2 pF) | 0.13 | 0.05 | 0.23 |
| release timings that give the pad's core side a second falling edge, ns wide (2.2k, 2 pF) | 0.00 | 0.00 | 0.00 |
| of those seen high first, a second NMI, ns wide (2.2k, 2 pF) | 0.00 | 0.00 | 0.00 |
| core side low for, ns (2.2k, 2 pF) | - | - | - |
| NMI line taken down by, V (2.2k, 4 pF) | 0.46 | 0.28 | 0.62 |
| release timings that give the pad's core side a second falling edge, ns wide (2.2k, 4 pF) | 0.00 | 0.00 | 4.00 |
| of those seen high first, a second NMI, ns wide (2.2k, 4 pF) | 0.00 | 0.00 | 0.00 |
| core side low for, ns (2.2k, 4 pF) | - | - | 5.0 to 5.0 |

On 2.2k the line is well past the threshold by the time MREQ moves it: no release timing gives a second NMI, with 2 pF or with 4 pF (at the fast corner 4 pF still gives the pad's core side a second edge, which no sampler has seen high before). Whatever drives NMI must then sink 2.3 mA.

## chip_nmi_schmitt

**ZX Spectrum 48K: the same with a Schmitt-trigger pad on NMI, which this chip does not have.** spectrum_nmi_release with the Schmitt pad (in_s, as CLK and RESET have) in place of NMI's in_c: not this chip, but the change a later one could make. 10k, with 2, 4 and 8 pF to MREQ.

Circuit: as spectrum_nmi_release; the pad is the PDK's gf180mcu_fd_io__in_s

What could happen: The same, with the Schmitt pad a later chip could give NMI in place of this one's plain input.

Found: None with 2 pF at any corner; with 4 pF at the typical and fast corners, with 8 pF at all three: the Schmitt pad doubles the coupling it takes.

![chip_nmi_schmitt](chip_nmi_schmitt.svg)

| Watched node | should switch | tt: switched, range V | ss: switched, range V | ff: switched, range V |
|---|---|---|---|---|
| NMIs from one release, 2 pF to MREQ | 0 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 |
| NMIs from one release, 4 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 0 (clean), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |
| NMIs from one release, 8 pF to MREQ | 0 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 | 3 (double), 0.00 .. 0.00 |

| Figure | tt | ss | ff |
|---|---|---|---|
| NMI line taken down by, V (2 pF) | 0.35 | 0.24 | 0.43 |
| release timings that give the pad's core side a second falling edge, ns wide (2 pF) | 0.00 | 0.00 | 0.00 |
| of those seen high first, a second NMI, ns wide (2 pF) | 0.00 | 0.00 | 0.00 |
| core side low for, ns (2 pF) | - | - | - |
| NMI line taken down by, V (4 pF) | 0.75 | 0.59 | 0.88 |
| release timings that give the pad's core side a second falling edge, ns wide (4 pF) | 12.00 | 0.00 | 20.00 |
| of those seen high first, a second NMI, ns wide (4 pF) | 4.00 | 0.00 | 16.00 |
| core side low for, ns (4 pF) | 33.0 to 45.5 | - | 32.4 to 47.9 |
| NMI line taken down by, V (8 pF) | 1.37 | 1.13 | 1.57 |
| release timings that give the pad's core side a second falling edge, ns wide (8 pF) | 40.00 | 44.00 | 32.00 |
| of those seen high first, a second NMI, ns wide (8 pF) | 32.00 | 36.00 | 28.00 |
| core side low for, ns (8 pF) | 72.6 to 98.6 | 59.0 to 91.8 | 74.9 to 94.8 |

With 2 pF, where the chip's pad gives a second NMI, the Schmitt pad gives none at any corner. With 4 pF it does at the typical and fast corners (4 and 16 ns of release timing), with 8 pF at all three. Its hysteresis on an edge this slow is about 0.5 V: it doubles the coupling it takes, and does not remove the second NMI.

## spectrum128_ay

**ZX Spectrum 128K: sound chip's BDIR behind R124 and D27 at the end of a register read.** The AY-3-8912's BDIR is RD through R124 470 ohm, held down by D27 (1N4148) into the PAL's PSG output: a diode-resistor AND (BC1 is the same from A14 with R125 and D26). While a register is read RD is low and PSG high. At the end RD and IORQ rise from one clock edge, and PSG falls one PAL delay (25 ns taken) after IORQ: until then BDIR follows RD up. On the AY that is BDIR = BC1 = 1, 'latch address', with the register's own value on the bus. The chip's RD pad against the NMOS reference: how high BDIR gets and for how long, and where BDIR rests afterwards (RD high, PSG low, the current through R124 and D27).

Circuit: Spectrum 128 schematic (R124, R125 470R; D26, D27 1N4148; PAL PSG); the PAL's delay and output, the AY's 10 pF and RD's other loads (40 pF) are estimates

What could happen: RD reaches the sound chip's BDIR through R124 and D27, and the PAL pulls it down one delay late: a BDIR pulse at the end of every register read.

Found: BDIR goes to 3.4 to 5.0 V and stays over 2.0 V for 15 to 20 ns with the chip; the NMOS reference stays under 1.7 V, but is too weak a reference here. BDIR rests at 0.8 V. What the AY does with it is not known.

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

The board makes this pulse with any Z80: the question is its height. The chip's pad takes BDIR to the rail for the PAL's delay. The reference driver gets it to the figure given, but it is too weak a reference here: it cannot hold RD itself at a TTL high against R124 and D27 (RD at rest), which every NMOS Z80 in a working Spectrum 128 does, so a real NMOS part makes a higher pulse than the reference's and the difference to the chip is smaller than these figures. The AY's datasheet asks for strobes hundreds of nanoseconds long; a pulse of one PAL delay is far outside what it promises to act on or to ignore. At rest the chip holds RD at the supply and R124 passes the current given into the PAL, with BDIR at about 0.8 V, the limit of a TTL low. BC1 does the same from A14. A resistor of about 1 kohm in series with RD and A14 on an adapter brings the pulse and the resting level down.

## msx_inta_decode

**MSX (Philips VG8020): I/O decoder U22 at the end of an interrupt acknowledge.** U22 (74LS138) is enabled by IORQ straight from the CPU's pin (low) and by M1 after a 74LS367 section (high). In an interrupt acknowledge both are low; at its end both rise from one clock edge. If M1's copy is high while IORQ is still low the decoder is enabled, and its Y4 goes to the sound chip's BDIR and BC1 with no RD or WR between. M1's pad at its earliest with a light load, IORQ's at its latest with the heavier one, and the 74LS367 typical (10 ns) and fast (4 ns).

Circuit: Philips VG8020 service manual (U22 74LS138 pins 4 and 6, U40 74LS367)

What could happen: At the end of an interrupt acknowledge IORQ and M1 rise on one clock edge, and M1 reaches the decoder through a buffer: were IORQ the later, an I/O select would pulse.

Found: IORQ is high 7 to 9 ns before M1's copy (1 to 3 ns with a 4 ns buffer); no select moves.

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

What could happen: IORQ runs unbuffered down the expansion cable: reflections of the pad's edge could cross the threshold twice at the far end.

Found: It over- and undershoots, to -0.5 and 6.1 V at the fast corner, and switches once per edge.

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

What could happen: The printer latch is clocked by the end of the write, two gates after WR and IORQ rise: it holds the right byte only if the CPU keeps its data that long.

Found: With both gates at their slowest the data pin is still at its level 66 to 69 ns after the latch's clock; the latch needs 5.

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

What could happen: HALT drives the CPU's own NMI through two gates: any glitch on HALT is an NMI.

Found: NMI follows HALT by about 27 ns, once each way.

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

What could happen: The cassette and video-mode latch is clocked by the end of the write, three gates after WR and IORQ rise: it holds the right bits only if the CPU keeps its data that long.

Found: With the gates at their slowest the data pin is still at its level 205 to 209 ns after the latch's clock; the latch needs 5.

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

## pc8801_dma_handover

**NEC PC-8801: MREQ handed to the 8257 and back.** The 8257 DMA controller sits on the CPU's own strobe and address pins; the strobes have 5.1 kohm pull-ups and an LS244 behind them. This is the C64's AEC case: a pin let go by one driver and taken by another. The chip lets MREQ go high and unchanged (census.py), the pull-up holds it, the 8257 makes one memory read on it and lets go, the chip takes it up high. The LS244's output must show the 8257's one pulse and nothing at either hand-over.

Circuit: PC-8801 schematic as traced by Shuwa (8257 on the Z80's pins, 5.1 kohm pull-ups, LS244); the 8257's output is a model

What could happen: MREQ is let go to the 8257 DMA controller and taken back: a dip while neither drives it would be a memory cycle.

Found: MREQ stays at the supply while it floats; the buffer behind it shows only the 8257's own pulse.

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

What could happen: RAS comes from MREQ, the CAS flip-flops' preset from MREQ and RFSH, which change on one clock edge: a sliver would be an extra RAM cycle.

Found: RAS and the preset switch as often as the fetch asks; the preset stays at 0 V through the refresh.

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

What could happen: BUSAK turns the 8502's address drivers off and on through a 7406 and a 74LS08, the closest relative of the C64's AEC race: both CPUs can drive the address bus, and a dip on WR sets a write latch.

Found: Taking the bus back, the chip drives against the 8502 for about 70 ns: a high sits at 0.8 to 4.1 V with 11 to 20 mA. Each line changes once; WR and the write latch do not move.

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

What could happen: The card's bus enable is a NAND of RFSH and BUSAK, which change on one clock edge at a bus grant.

Found: Both are high for 1.7 to 3.7 ns; the NAND's output does not answer.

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
