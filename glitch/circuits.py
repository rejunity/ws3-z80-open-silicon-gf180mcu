#!/usr/bin/env python3
"""circuits.py - the part of each machine that scenarios.py simulates, drawn.

One small schematic a scenario (draw.py), with a probe wherever the
scenario's plots show a signal: SIGNALS[name] is the order of those signals,
which is the order of their colours in the plots and here. Only the parts
that make the case are drawn: stray capacitances and loads that the decks
carry are in scenarios.py.

usage: circuits.py OUT    one <scenario>.circuit.svg each into OUT (run.py does this)
"""
import os, sys

import draw

C = {}


def circuit(name, signals, w=470, h=200):
    def reg(fn):
        C[name] = (signals, w, h, fn)
        return fn
    return reg


def signals(name):
    return C[name][0]


def svg(name, title=""):
    sig, w, h, fn = C[name]
    s = draw.Sheet(w, h, sig, title)
    fn(s)
    return s.svg()


def fixes(s, y, pins, nmi=(), schmitt="NMI"):
    """The fixes a scenario tries (scenarios.FIXES), in a strip from y down, 66 high: the parts that go
    between the output pins `pins` and the board, and those for the NMI input in `nmi`."""
    s._(f'<rect class="fx" x="8" y="{y}" width="{s.w - 16}" height="66" rx="5"/>')
    s.text(16, y + 13, "Fixes to try", cls="b")
    cells = ["series", "diode"] + list(nmi)
    step = (s.w - 16) / len(cells)
    for i, kind in enumerate(cells):
        cx = 8 + step * (i + 0.5)
        if kind == "series":
            with s.fix("150 Ω in series"):
                s.res(cx, y + 36, "150 Ω")
                s.text(cx - 23, y + 39.5, "pin", "end", "m")
                s.text(cx + 23, y + 39.5, "board", "start", "m")
                s.text(cx, y + 60, f"in {pins}", "middle", "m")
        elif kind == "diode":
            with s.fix("diode and 1 kΩ"):
                s.res(cx, y + 26, "1 kΩ")
                s.diode(cx, y + 44, flip=True)
                s.wire((cx - 16, y + 44), (cx - 20, y + 44), (cx - 20, y + 26))
                s.wire((cx + 16, y + 44), (cx + 20, y + 44), (cx + 20, y + 26))
                s.wire((cx - 26, y + 35), (cx - 20, y + 35))
                s.wire((cx + 20, y + 35), (cx + 26, y + 35))
                s.text(cx - 29, y + 38.5, "pin", "end", "m")
                s.text(cx + 29, y + 38.5, "board", "start", "m")
                s.text(cx, y + 60, f"in {pins}: a weak high", "middle", "m")
        elif kind == "schmitt":
            with s.fix("Schmitt pad"):
                g = s.gate("buf", cx + 11, y + 32, schmitt=True, flip=True)
                s.wire((cx + 22, y + 32), g["i"][0])
                s.wire(g["o"], (cx - 22, y + 32))
                s.text(cx, y + 60, f"Schmitt pad on {schmitt}", "middle", "m")
        else:
            with s.fix("2.2 kΩ pull-up"):
                s.res(cx, y + 36, "2.2 kΩ")
                s.text(cx - 23, y + 39.5, "+5 V", "end", "m")
                s.text(cx + 23, y + 39.5, "NMI", "start", "m")
                s.text(cx, y + 60, "in R28's place", "middle", "m")


# ------------------------------------------------------------ the chip alone
def one_pad(s, pin, data, enable, pins, en_sig, load, pull=None):
    """a bus pad from the core's side: its data and its enable, the pin, a load"""
    s.box(8, 28, 196, 116, "RZ80", chip=True)
    g = s.gate("tri", 118, 100)
    s.wire((26, 100), g["i"][0])
    s.text(26, 94, data, cls="m")
    s.wire((26, 62), (129, 62), g["en"])
    s.text(26, 56, enable, cls="m")
    s.probe((100, 62), en_sig, "")
    s.wire(g["o"], (340, 100))
    s.text(209, 94, pin)
    s.probe((270, 100), pins, "")
    if pull:
        s.pull((296, 100), pull[0], rail=pull[1])
    s.load((340 if pull else 310, 100), load)


@circuit("chip_data_release", ["pin, was low", "pin, was high", "enable, core side"], h=160)
def _(s):
    one_pad(s, "D0-D7", "data: changes", "enable: falls 1-4 ns later", ["pin, was low", "pin, was high"],
            "enable, core side", "10 / 30 / 100 pF")


@circuit("chip_address_takeup", ["pin, rests low", "pin, rests high", "enable, core side"], h=160)
def _(s):
    one_pad(s, "A0-A15", "address: changes", "enable: rises 0.1-4 ns later", ["pin, rests low", "pin, rests high"],
            "enable, core side", "10 / 50 pF", pull=("10 kΩ", "new level"))


@circuit("chip_strobe_grant", ["strobe pin", "enable, core side"], h=160)
def _(s):
    one_pad(s, "MREQ IORQ RD WR", "data: stays high", "enable: off, then on", ["strobe pin"], "enable, core side", "30 pF")


@circuit("chip_busak_release", ["BUSAK", "bus line", "bus pad's enable, core side"], h=200)
def _(s):
    s.box(8, 20, 196, 170, "RZ80", chip=True)
    g = s.gate("buf", 118, 62)
    s.wire((26, 62), g["i"][0])
    s.text(26, 56, "BUSAK: falls", cls="m")
    s.wire(g["o"], (300, 62))
    s.text(209, 56, "BUSAK")
    s.probe((258, 62), "BUSAK", "")
    s.load((300, 62), "15 pF")
    t = s.gate("tri", 118, 150)
    s.wire((26, 150), t["i"][0])
    s.text(26, 144, "data: low", cls="m")
    s.wire((26, 114), (129, 114), t["en"])
    s.text(26, 108, "enable: falls", cls="m")
    s.probe((100, 114), "bus pad's enable, core side", "")
    s.wire(t["o"], (380, 150))
    s.text(209, 144, "a bus pin")
    s.probe((290, 150), "bus line", "")
    s.pull((380, 150), "1 kΩ")


@circuit("chip_clock_slow_edge", ["CLK pin", "core clock"], h=150)
def _(s):
    s._('<circle class="w f" cx="62" cy="80" r="15"/><path class="w" d="M52,86 h4 l10,-12 h6"/>')
    s.text(62, 112, "30 ns - 2 µs edges", "middle", "m")
    s.text(62, 123, "+ 0.3 V of noise", "middle", "m")
    p = s.chip(182, 34, 200, 92, left=[("CLK", 46)], above=True)
    s.wire((77, 80), p["CLK"])
    s.probe((128, 80), "CLK pin")
    g = s.gate("buf", 262, 80, "Schmitt-trigger pad", schmitt=True, below=True)
    s.wire((182, 80), g["i"][0])
    s.wire(g["o"], (366, 80))
    s.probe((330, 80), "core clock")


@circuit("chip_same_edge_order", ["rising pin", "falling pin"], h=170)
def _(s):
    p = s.chip(8, 30, 62, 110, right=[("MREQ", 30), ("RFSH", 90)])
    g = s.gate("nand", 330, 90, "a gate on both", dash=True)
    s.wire(p["MREQ"], (300, 60), (300, 83), g["i"][0])
    s.wire(p["RFSH"], (300, 120), (300, 97), g["i"][1])
    s.probe((125, 60), "rising pin")
    s.probe((125, 120), "falling pin")
    s.load((210, 60), "15 / 50 / 100 pF")
    s.load((210, 120), "the same")


# ------------------------------------------------------------- clock stages
def cpu_clock(s, y, x0):
    """this chip's CLK pin with its 15 pF and the pad behind it; the line comes in at (x0, y)"""
    p = s.chip(322, y - 40, 140, 80, left=[("CLK", 40)], above=True)
    s.wire((x0, y), p["CLK"])
    s.load((270, y), "15 pF")
    s.probe((298, y), "CLK pin")
    g = s.gate("buf", 384, y, schmitt=True)
    s.wire((322, y), g["i"][0])
    s.wire(g["o"], (452, y))
    s.probe((432, y), "core clock", "core clock", dy=18)


def clock_stage(s, rb, cb, rc, tr, pull=None, diode=False):
    u = s.box(8, 92, 56, 40, "ULA", right=[("φ", 13)])
    s.wire(u["φ"], (118, 105))
    if pull:
        s.pull((98, 105), pull, side=-1)
    s.probe((86, 105), "ULA output", "ULA output", dy=17)
    s.res(150, 105, rb, side=-1)
    if diode:
        s.diode(150, 76, cb)
        s.wire((130, 76), (134, 76))
        s.wire((166, 76), (170, 76))
    else:
        s.cap(150, 76, cb)
    s.wire((130, 105), (118, 105), (118, 76), (130, 76))
    s.wire((170, 76), (182, 76), (182, 105), (170, 105))
    s.dot((118, 105))
    s.dot((182, 105))
    t = s.npn(212, 105, tr)
    s.wire((182, 105), t["b"])
    s.gnd(t["e"])
    s.wire(t["c"], (220, 70))
    s.dot((220, 70))
    s.pull((220, 70), rc, side=-1)
    cpu_clock(s, 70, 220)


@circuit("zx81_clock", ["ULA output", "CLK pin", "core clock"], h=165)
def _(s):
    clock_stage(s, "R6 2.2 kΩ", "C7 47 pF", "R5 330 Ω", "TR2\nZTX313")


@circuit("spectrum_clock", ["ULA output", "CLK pin", "core clock"], h=165)
def _(s):
    clock_stage(s, "R24 1 kΩ", "C67 100 pF", "R25 180 Ω", "TR3\nZTX313", pull="R73 1 kΩ")


@circuit("spectrum2_clock", ["ULA output", "CLK pin", "core clock"], h=165)
def _(s):
    clock_stage(s, "R24 3.3 kΩ", "D14", "R25 180 Ω", "TR3\nZTX313", diode=True)


@circuit("plus2a_clock", ["gate array output", "CLK pin", "core clock"], h=150)
def _(s):
    u = s.box(8, 65, 86, 40, "gate array", right=[("", 20)])
    s.wire(u[""], (200, 85))
    s.probe((140, 85), "gate array output", "gate array output", dy=17)
    s.res(220, 85, "R45 47 Ω")
    cpu_clock(s, 85, 240)


# --------------------------------------------------------------------- ZX81
@circuit("zx81_halt_nmi_wait", ["HALT", "NMI", "WAIT", "NMI pad, core side"], h=312)
def _(s):
    p = s.chip(8, 60, 70, 165, right=[("WAIT", 20), ("HALT", 70), ("NMI", 135)])
    s.wire(p["HALT"], (120, 130))
    s.probe((104, 130), "HALT")
    s.res(152, 130, "R1 10 kΩ", side=-1)
    s.cap(152, 102, "C1 47 pF")
    s.wire((132, 130), (120, 130), (120, 102), (132, 102))
    s.wire((172, 102), (184, 102), (184, 130), (172, 130))
    s.dot((120, 130))
    s.dot((184, 130))
    t = s.npn(214, 130, "TR1")
    s.wire((184, 130), t["b"])
    s.wire(t["c"], (222, 80))
    s.dot((222, 80))
    s.wire(p["WAIT"], (290, 80))
    s.pull((290, 80), "R17 1 kΩ")
    s.probe((256, 80), "WAIT")
    u = s.box(350, 170, 70, 50, "ULA", left=[("NMI", 25)])
    s.wire(t["e"], (222, 195))
    s.dot((222, 195))
    s.wire(p["NMI"], u["NMI"])
    s.probe((285, 195), "NMI")
    s.probe((22, 195), "NMI pad, core side", "core side", dx=-8, dy=18, a="start")
    fixes(s, 240, "HALT", ["schmitt"], "NMI and WAIT")


# ------------------------------------------------------- ZX Spectrum's boards
@circuit("spectrum_data_bus", ["CPU side", "ULA side"], h=200)
def _(s):
    p = s.chip(8, 60, 62, 70, right=[("D0-D7", 35)])
    s.wire(p["D0-D7"], (212, 95))
    s.probe((106, 95), "CPU side")
    s.pull((142, 95), "R9-R16\n8.2 kΩ")
    s.load((188, 95), "60 pF")
    s.text(100, 150, "ROM, upper RAM,", cls="m")
    s.text(100, 161, "edge connector", cls="m")
    s.res(232, 95, "R1-R8 470 Ω")
    s.wire((252, 95), (332, 95))
    s.probe((300, 95), "ULA side")
    s.load((275, 95), "40 pF")
    r = s.box(344, 44, 112, 34, "4116: drives a 0", left=[("", 17)])
    u = s.box(344, 124, 112, 34, "ULA: reads", left=[(" ", 17)])
    s.wire(r[""], (332, 61), (332, 141), u[" "])
    s.dot((332, 95))


@circuit("spectrum_upper_ram", ["MREQ", "RD", "A15", "RAS", "select", "CAS"], w=545, h=245)
def _(s):
    p = s.chip(8, 30, 62, 195, right=[("MREQ", 30), ("RD", 113), ("A15", 170)])
    a = s.gate("or", 130, 60, "IC23")
    s.wire(p["MREQ"], (112, 60), (112, 53), a["i"][0])
    s.wire((112, 60), (112, 67), a["i"][1])
    s.dot((112, 60))
    s.probe((97, 60), "MREQ")
    s.wire(a["o"], (452, 60), (452, 93))
    s.probe((300, 60), "RAS")
    s.dot((180, 60))
    s.wire((180, 60), (180, 100), (192, 100))
    s.res(212, 100, "R71 220 Ω")
    s.load((244, 100), "C63 47 pF", side=-1)
    b = s.gate("nand", 130, 150, "IC24", below=True)
    s.wire(p["RD"], b["i"][0])
    s.probe((100, 143), "RD")
    s.wire((114, 157), b["i"][1])
    s.text(111, 168, "WR", "end", "m")
    c = s.gate("nand", 200, 193, "IC24", below=True)
    s.wire(b["o"], (182, 150), (182, 186), c["i"][0])
    s.wire(p["A15"], c["i"][1])
    s.probe((120, 200), "A15")
    d = s.gate("or", 300, 107, "IC23")
    s.wire((232, 100), d["i"][0])
    s.wire(c["o"], (272, 193), (272, 114), d["i"][1])
    s.wire(d["o"], (348, 107), (348, 150), (358, 150))
    s.probe((348, 129), "select", dx=9, dy=4, a="start")
    s.res(378, 150, "R70 220 Ω", side=-1)
    s.load((410, 150), "C64 100 pF")
    g = s.gate("or", 470, 100, "IC23")
    s.wire((398, 150), (440, 150), (440, 107), g["i"][1])
    s.wire((452, 93), g["i"][0])
    s.wire(g["o"], (535, 100))
    s.probe((517, 100), "CAS")


@circuit("spectrum128_upper_ram", ["MREQ", "RD", "A15", "RAS", "MREQ delayed", "CAS"], w=560, h=262)
def _(s):
    p = s.chip(8, 30, 62, 222, right=[("MREQ", 30), ("RD", 160), ("A15", 180)])
    a = s.gate("inv", 142, 60)
    b = s.gate("inv", 192, 60, "IC28 74LS04")
    s.wire(p["MREQ"], a["i"][0])
    s.wire(a["o"], b["i"][0])
    s.probe((92, 60), "MREQ")
    s.wire(b["o"], (550, 60))
    s.probe((330, 60), "RAS")
    s.text(550, 52, "RAS of the RAMs", "end", "m")
    u = s.box(384, 100, 100, 150, "ZX8401", "IC27", left=[("MREQDL", 25), ("MREQ", 70), ("RD", 90), ("A15", 110)],
              right=[("CAS", 25)])
    s.dot((110, 60))
    s.wire((110, 60), (110, 170), u["MREQ"])
    s.dot((236, 60))
    s.wire((236, 60), (236, 125), (242, 125))
    s.res(262, 125, "R88 1 kΩ", side=-1)
    s.wire((282, 125), u["MREQDL"])
    s.pull((300, 125), "R89\n8.2 kΩ")
    s.load((340, 125), "C103\n25 pF", side=-1)
    s.probe((358, 125), "MREQ delayed", "")
    s.wire(p["RD"], u["RD"])
    s.probe((150, 190), "RD")
    q = s.box(250, 197, 56, 26, "PAL", left=[(" ", 13)], right=[("", 13)])
    s.wire(p["A15"], q[" "])
    s.wire(q[""], u["A15"])
    s.probe((170, 210), "A15", dy=17)
    s.wire(u["CAS"], (550, 125))
    s.load((506, 125), "C105\n180 pF")
    s.probe((534, 125), "CAS")


@circuit("spectrum2_rfsh_ras", ["RFSH", "RAS"], h=250)
def _(s):
    p = s.chip(8, 60, 62, 70, right=[("RFSH", 35)])
    s.wire(p["RFSH"], (172, 95))
    s.probe((104, 95), "RFSH")
    s.load((140, 95), "C54 470 pF")
    s.res(192, 95, "R57 330 Ω")
    s.wire((212, 95), (322, 95))
    s.probe((262, 95), "RAS")
    u = s.box(344, 30, 112, 40, "ULA", "RAS output", left=[("", 20)])
    r = s.box(344, 120, 112, 40, "8 × 4116", "lower RAM: RAS", left=[(" ", 20)])
    s.wire(u[""], (322, 50), (322, 140), r[" "])
    s.dot((322, 95))
    fixes(s, 178, "RFSH")


@circuit("spectrum_iorq_gate", ["IORQ", "A0", "IORQ at the ULA"], h=200)
def _(s):
    p = s.chip(8, 40, 62, 140, right=[("A0", 30), ("IORQ", 110)])
    t = s.npn(236, 70, "TR6\nZTX313")
    s.wire(p["A0"], t["b"])
    s.probe((112, 70), "A0")
    s.wire(t["c"], (t["c"][0], 36))
    s.vcc((t["c"][0], 36))
    s.wire(p["IORQ"], (150, 150))
    s.probe((112, 150), "IORQ")
    s.res(170, 150, "R27 470 Ω")
    u = s.box(350, 125, 100, 50, "ULA", left=[("IORQ", 25)])
    s.wire((190, 150), u["IORQ"])
    s.wire(t["e"], (t["e"][0], 150))
    s.dot((t["e"][0], 150))
    s.probe((300, 150), "IORQ at the ULA", "IORQ at the ULA")
    s.text(130, 190, "some issue 2 boards: a diode from A0, and 4.7 kΩ from +12 V on A0", cls="m")


@circuit("plus2a_int_wait", ["gate array output", "INT pin", "WAIT pin", "INT pad, core side", "WAIT pad, core side"], h=190)
def _(s):
    p = s.chip(8, 60, 140, 90, right=[("INT, WAIT", 45)], above=True)
    g = s.gate("buf", 62, 105, flip=True)
    s.wire((148, 105), g["i"][0])
    s.wire(g["o"], (20, 105))
    s.probe((32, 105), ["INT pad, core side", "WAIT pad, core side"], "core side", dx=-10, dy=18, a="start")
    s.wire(p["INT, WAIT"], (314, 105))
    s.probe((180, 105), ["INT pin", "WAIT pin"], "the pin", dy=17)
    s.pull((224, 105), "R5 10 kΩ (INT)\nR6 1 kΩ (WAIT)")
    s.load((270, 105), "25 pF")
    s.diode(330, 105, "D3, D4")
    u = s.box(394, 85, 68, 40, "gate array", left=[("", 20)])
    s.wire((346, 105), u[""])
    s.probe((366, 105), "gate array output", "", dy=17)


@circuit("plus2a_printer_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 60), ("D0-D7", 140)])
    g = s.box(170, 40, 96, 96, "gate array", "30 ns taken", left=[("WR", 20), ("IORQ", 50)], right=[("PRNT", 42)])
    s.wire(p["WR"], g["WR"])
    s.wire(p["IORQ"], g["IORQ"])
    s.probe((112, 60), "WR")
    s.probe((112, 90), "IORQ", dy=17)
    u = s.box(360, 50, 100, 150, "IC14", "74HCT273\nprinter port", left=[("CLK", 32), ("D", 120)])
    s.wire(g["PRNT"], u["CLK"])
    s.probe((316, 82), "latch clock", dy=18)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


def nmi_line(s, rup, cc, schmitt, nmos=False):
    p = s.chip(8, 40, 100, 150, right=[("MREQ", 30), ("NMI", 110)], above=True)
    g = s.gate("buf", 80, 150, schmitt=schmitt, flip=True)
    s.wire((108, 150), g["i"][0])
    s.wire(g["o"], (24, 150))
    s.probe((36, 150), "NMI pad, core side", "core side", dx=-10, dy=18, a="start")
    s.text(58, 181, "Schmitt-trigger pad" if schmitt else "plain input pad", "middle", "m")
    s.wire(p["MREQ"], (440, 70))
    s.probe((160, 70), "MREQ")
    s.load((410, 70), "30 pF")
    s.wire(p["NMI"], (392, 150))
    s.probe((215, 150), "NMI line")
    s.cap(262, 104, f"{cc} pF\nbetween the tracks", v=True, dash=True, lead=34, side=-1)
    s.wire((262, 138), (262, 150), dash=True)
    s.dot((262, 70))
    s.dot((262, 150))
    s.pull((330, 150), rup)
    s.load((160, 150), "15 pF")
    s.switch((392, 150), "a button or an\nopen collector\nlets go")
    if nmos:                                                 # the NMOS Z80 that the main scenario puts in the chip's place
        z = s.box(8, 206, 150, 46, "NMOS Z80", "in the chip's place", dash=True, right=[("", 14), (" ", 32)])
        s.probe(z[""], "NMOS Z80: NMI inside", "NMI past its input stages", dx=10, dy=4, a="start")
        s.probe(z[" "], "NMOS Z80: NMI taken", "NMI taken (its latch)", dx=10, dy=4, a="start")


@circuit("spectrum_nmi_release", ["MREQ", "NMI line", "NMI pad, core side", "NMOS Z80: NMI inside", "NMOS Z80: NMI taken"], h=336)
def _(s):
    nmi_line(s, "R28 10 kΩ", "1 / 2 / 4 / 8", False, nmos=True)
    fixes(s, 264, "MREQ", ["schmitt", "pullup"])


# --------------------------------------------------------- ZX Spectrum 128K
@circuit("spectrum128_ay", ["RD", "BDIR", "PSG"], h=270)
def _(s):
    p = s.chip(8, 30, 62, 160, right=[("RD", 30), ("IORQ", 120)])
    s.wire(p["RD"], (142, 60))
    s.probe((112, 60), "RD")
    s.res(162, 60, "R124 470 Ω")
    a = s.box(330, 35, 120, 50, "AY-3-8912", left=[("BDIR", 25)])
    s.wire((182, 60), a["BDIR"])
    s.probe((282, 60), "BDIR")
    s.dot((232, 60))
    s.wire((232, 60), (232, 86))
    s.diode(232, 102, "D27", v=True)
    q = s.box(130, 125, 72, 50, "PAL", "25 ns", left=[(" ", 25)], right=[("", 25)])
    s.wire(p["IORQ"], q[" "])
    s.wire((214, 150), (232, 150), (232, 118))
    s.probe((250, 150), "PSG", dy=4, dx=10, a="start")
    s.wire((232, 150), (250, 150))
    fixes(s, 198, "RD and IORQ")


# ---------------------------------------------------------------------- MSX
@circuit("msx_inta_decode", ["IORQ", "M1", "M1 buffered", "Y4"], h=195)
def _(s):
    p = s.chip(8, 30, 62, 130, right=[("IORQ", 30), ("M1", 100)])
    u = s.box(270, 35, 84, 142, "U22", "74LS138", left=[("enable, low", 25), ("enable, high", 95)], right=[("Y4", 60)])
    s.wire(p["IORQ"], u["enable, low"])
    s.probe((120, 60), "IORQ")
    g = s.gate("buf", 150, 130, "U40 74LS367", below=True)
    s.wire(p["M1"], g["i"][0])
    s.probe((112, 130), "M1")
    s.wire(g["o"], u["enable, high"])
    s.probe((218, 130), "M1 buffered")
    a = s.box(396, 70, 66, 50, "PSG", left=[("BDIR", 25)])
    s.wire(u["Y4"], a["BDIR"])
    s.probe((375, 95), "Y4")


# ----------------------------------------------------------- Amstrad CPC464
@circuit("cpc464_expansion_line", ["pin", "far end"], h=150)
def _(s):
    p = s.chip(8, 40, 62, 70, right=[("IORQ", 35)])
    s.wire(p["IORQ"], (170, 75))
    s.probe((106, 75), "pin")
    s.load((142, 75), "20 pF,\n2 LS inputs", side=-1)
    s.tline(170, 75, 330, "ribbon cable, 100 Ω, 0.5 / 1 m")
    g = s.gate("buf", 410, 75, "2 LS inputs", dash=True)
    s.wire((330, 75), g["i"][0])
    s.probe((350, 75), "far end")
    s.load((385, 75), "15 pF")


def write_latch(s, bufs, g1, g2, other, ic, part):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 60), ("D0-D7", 140)])
    x = 82
    if bufs:
        a, b = s.gate("buf", 122, 60), s.gate("buf", 122, 90, bufs, below=True)
        s.wire(p["WR"], a["i"][0])
        s.wire(p["IORQ"], b["i"][0])
        x = 144
    o1 = s.gate("or", x + 68, 75, g1)
    s.wire((x, 60), (x + 46, 60), (x + 46, 68), o1["i"][0])
    s.wire((x, 90), (x + 46, 90), (x + 46, 82), o1["i"][1])
    s.probe((102, 60), "WR")
    s.probe((102, 90), "IORQ", dy=17)
    o2 = s.gate("or", x + 148, 82, g2)
    s.wire(o1["o"], o2["i"][0])
    s.wire((x + 136, 89), o2["i"][1])
    s.text(x + 133, 100, other, "end", "m")
    u = s.box(360, 50, 100, 150, ic, part, left=[("CLK", 32), ("D", 120)])
    s.wire(o2["o"], u["CLK"])
    s.probe((332, 82), "latch clock", dy=18, a="end", dx=8)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


@circuit("cpc464_printer_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    write_latch(s, None, "IC112 74LS32", "IC112", "A12", "IC106", "74LS273\nprinter port")


# ----------------------------------------------------------- TRS-80 Model I
@circuit("trs80_port_ff_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    write_latch(s, "74LS367", "Z25 74LS32", "Z36", "port FF", "Z59", "74LS175\ncassette")


@circuit("trs80_halt_nmi", ["HALT", "NMI", "NMI pad, core side"], h=195)
def _(s):
    p = s.chip(8, 30, 84, 150, right=[("HALT", 35), ("NMI", 120)])
    a = s.gate("nand", 180, 72, "Z53 74LS132")
    s.wire(p["HALT"], a["i"][0])
    s.probe((128, 65), "HALT")
    s.wire((160, 79), a["i"][1])
    s.text(157, 92, "reset switch", "end", "m")
    b = s.gate("nor", 270, 72, "Z37 74LS02")
    s.wire(a["o"], (250, 72), (250, 65), b["i"][0])
    s.wire((250, 72), (250, 79), b["i"][1])
    s.dot((250, 72))
    s.wire(b["o"], (340, 72), (340, 150), p["NMI"])
    s.probe((225, 150), "NMI")
    s.probe((24, 150), "NMI pad, core side", "core side", dx=-10, dy=18, a="start")


# ------------------------------------------------------------- Luxor ABC 80
@circuit("abc80_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    u = s.box(8, 80, 88, 40, "F6 7474", "3 MHz", right=[("/Q", 20)])
    s.wire(u["/Q"], (240, 100))
    s.pull((150, 100), "R8 330 Ω")
    s.dot((150, 100))
    s.load((205, 100), "PIO 20 pF", side=-1)
    s.dot((205, 100))
    cpu_clock(s, 100, 240)


@circuit("abc80_ram_strobes", ["MREQ", "RFSH", "RAS", "select", "CAS"], w=560, h=262)
def _(s):
    p = s.chip(8, 30, 62, 215, right=[("MREQ", 30), ("RFSH", 185)])
    a = s.gate("inv", 124, 60, "E6 74LS04")
    s.wire(p["MREQ"], a["i"][0])
    s.probe((100, 60), "MREQ", dy=17)
    r = s.gate("nand", 304, 60, "E5 74LS10")
    s.wire(a["o"], (286, 60), (286, 53), r["i"][0])
    s.wire((292, 67), r["i"][1])
    s.text(289, 77, "S", "end", "m")
    m = s.box(430, 36, 122, 62, "8 × 4116", left=[("RAS", 24)], bottom=[("CAS", 110)])
    s.wire(r["o"], m["RAS"])
    s.probe((384, 60), "RAS")
    f = s.box(186, 100, 80, 62, "B5 74LS107", left=[("J, R", 15), ("CK", 37)], right=[("/Q", 25)])
    s.dot((166, 60))
    s.wire((166, 60), (166, 115), f["J, R"])
    s.wire((158, 137), f["CK"])
    s.text(155, 140.5, "CPU clock", "end", "m")
    x = s.box(298, 103, 84, 44, "B3, B4", "74LS257A", left=[("S", 22)], right=[("Y", 22)])
    s.wire(f["/Q"], x["S"])
    s.wire(x["Y"], (400, 125))
    s.probe((282, 125), "select")
    s.text(340, 174, "a spare section: RFSH when on columns", "middle", "m")
    s.res(420, 125, "R62 220 Ω")
    s.load((448, 125), "C79 330 pF", side=-1, drop=16)
    s.dot((448, 125))
    b = s.gate("buf", 470, 125, "E3 74LS08")
    s.wire((440, 125), b["i"][0])
    c = s.gate("nand", 508, 199, "E5 74LS10", ins=3, below=True)
    s.wire(b["o"], (498, 125), (498, 190), c["i"][0])
    s.wire((490, 199), c["i"][1])
    s.wire((490, 208), c["i"][2])
    s.text(487, 202.5, "S", "end", "m")
    s.text(487, 215, "MREQ inverted", "end", "m")
    s.wire(c["o"], m["CAS"])
    s.probe((540, 160), "CAS", dx=-9, dy=4, a="end")
    g = s.gate("nand", 150, 215, "F7 74LS132")
    s.wire(p["RFSH"], (128, 215), (128, 208), g["i"][0])
    s.probe((100, 215), "RFSH")
    s.wire((136, 222), g["i"][1])
    s.text(133, 240, "not RAM", "end", "m")
    s.wire(g["o"], (215, 215))
    s.text(220, 218.5, "S: a refresh, or RAM addressed", "start", "m")


@circuit("abc80_nmi", ["V-sync", "74LS132 input", "NMI", "NMI pad, core side"], h=165)
def _(s):
    u = s.box(8, 62, 84, 46, "K2 PROM", "video timing", right=[("", 23)])
    s.wire(u[""], (128, 85))
    s.probe((112, 85), "V-sync", dy=17)
    s.res(148, 85, "R14 220 Ω")
    s.load((180, 85), "C44 10 nF")
    s.dot((180, 85))
    g = s.gate("inv", 230, 85, "F7 74LS132", schmitt=True)
    s.wire((168, 85), g["i"][0])
    s.probe((206, 85), "74LS132 input", "", dy=17)
    p = s.chip(370, 40, 92, 90, left=[("NMI", 45)])
    s.wire(g["o"], p["NMI"])
    s.probe((310, 85), "NMI")
    s.probe((446, 85), "NMI pad, core side", "core side", dx=6, dy=18, a="end")


@circuit("abc80_sound_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 60), ("D0-D7", 140)])
    e = s.box(170, 40, 92, 70, "E9 8205", "1 of 8", left=[("E", 20), ("E ", 50)], right=[("O6", 35)])
    s.wire(p["WR"], e["E"])
    s.wire(p["IORQ"], e["E "])
    s.probe((120, 60), "WR")
    s.probe((120, 90), "IORQ", dy=17)
    s.wire((216, 110), (216, 122))
    s.text(216, 133, "A0-A2", "middle", "m")
    u = s.box(360, 50, 100, 150, "G7", "74LS273\nsound", left=[("CLK", 32), ("D", 120)])
    s.wire(e["O6"], (300, 75), (300, 82), u["CLK"])
    s.probe((325, 82), "latch clock", dy=18, a="end", dx=8)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


# -------------------------------------------------------------- NEC PC-8801
@circuit("pc8801_dma_handover", ["MREQ", "LS244 output", "chip's enable, core side"], h=195)
def _(s):
    p = s.chip(8, 44, 84, 76, right=[("MREQ", 36)])
    s.probe((24, 80), "chip's enable, core side", "enable", dx=-10, dy=18, a="start")
    g = s.gate("buf", 320, 80, "LS244", below=True)
    s.wire(p["MREQ"], g["i"][0])
    s.probe((128, 80), "MREQ")
    s.pull((170, 80), "5.1 kΩ")
    u = s.box(196, 128, 88, 46, "8257", "DMA controller", top=[("MEMR", 44)])
    s.wire(u["MEMR"], (240, 80))
    s.dot((240, 80))
    s.wire(g["o"], (430, 80))
    s.probe((385, 80), "LS244 output")
    s.text(430, 96, "to the board", "end", "m")


# ----------------------------------------------------------------- Sharp X1
@circuit("x1_dram_strobes", ["MREQ", "RFSH", "RAS", "RFSH inverted", "preset"], h=200)
def _(s):
    p = s.chip(8, 30, 62, 150, right=[("MREQ", 30), ("RFSH", 120)])
    a = s.gate("or", 200, 53, "IC73 74F32")
    s.wire(p["MREQ"], a["i"][1])
    s.wire((180, 60), (180, 46), a["i"][0])
    s.dot((180, 60))
    s.probe((112, 60), "MREQ")
    r = s.box(344, 35, 116, 36, "8 x DRAM", left=[("RAS", 18)])
    s.wire(a["o"], r["RAS"])
    s.probe((290, 53), "RAS")
    b = s.gate("inv", 132, 150, "IC69 74LS540", below=True)
    s.wire(p["RFSH"], b["i"][0])
    s.probe((106, 150), "RFSH")
    c = s.gate("nor", 262, 125, "IC47 74LS27", ins=3)
    s.wire((150, 60), (150, 116), c["i"][0])
    s.dot((150, 60))
    s.wire(b["o"], (232, 150), (232, 125), c["i"][1])
    s.probe((196, 150), "RFSH inverted")
    s.wire((246, 134), c["i"][2])
    s.wire((246, 134), (246, 168))
    s.text(246, 180, "ROM select", "middle", "m")
    f = s.box(344, 105, 116, 40, "IC89 74S74", "CAS flip-flops", left=[("PRE", 20)])
    s.wire(c["o"], f["PRE"])
    s.probe((316, 125), "preset")


# ------------------------------------------------------------ Commodore 128
@circuit("c128_bus_handover", ["BUSAK", "AEC", "line, Z80 drives 0", "line, Z80 drives 1"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("BUSAK", 30), ("A0-A15", 140)])
    a = s.gate("inv", 122, 60, "U37 7406", below=True)
    s.wire(p["BUSAK"], a["i"][0])
    s.probe((102, 60), "BUSAK")
    s.pull((190, 60), "RP2 1 kΩ")
    b = s.gate("and", 240, 67, "U61 74LS08", below=True)
    s.wire(a["o"], b["i"][0])
    s.wire((224, 74), b["i"][1])
    u = s.box(352, 40, 108, 160, "8502", "lets go 40 ns\nafter AEC", left=[("AEC", 27), ("A0-A15", 130)])
    s.wire(b["o"], u["AEC"])
    s.probe((305, 67), "AEC")
    s.wire(p["A0-A15"], u["A0-A15"])
    s.probe((150, 170), ["line, Z80 drives 0", "line, Z80 drives 1"], "address line")
    s.load((240, 170), "60 pF")


# ---------------------------------------------------------- Z-80 SoftCard
@circuit("softcard_bus_enable", ["RFSH", "BUSAK", "U1 output", "buffer enable"], h=205)
def _(s):
    p = s.chip(8, 30, 62, 80, right=[("RFSH", 25), ("BUSAK", 55)])
    a = s.gate("nand", 150, 70, "U1 74LS00")
    s.wire(p["RFSH"], (126, 55), (126, 63), a["i"][0])
    s.wire(p["BUSAK"], (126, 85), (126, 77), a["i"][1])
    s.probe((104, 55), "RFSH")
    s.probe((104, 85), "BUSAK", dy=17)
    o = s.gate("or", 310, 77, "U3 74LS32")
    s.wire(a["o"], o["i"][0])
    s.probe((205, 70), "U1 output", dy=18)
    s.dot((232, 70))
    u = s.box(248, 140, 84, 40, "U1, U2", "DMA request", left=[(" ", 20)], right=[("", 20)])
    s.wire((232, 70), (232, 160), u[" "])
    s.wire((344, 160), (452, 160))
    s.text(452, 176, "Apple's DMA line", "end", "m")
    s.pull((410, 160), "1 kΩ")
    s.dot((366, 160))
    s.wire((366, 160), (366, 118), (288, 118), (288, 84), o["i"][1])
    s.wire(o["o"], (452, 77))
    s.probe((400, 77), "buffer enable")
    s.text(452, 93, "U13's enable", "end", "m")


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in C:
        open(os.path.join(out, name + ".circuit.svg"), "w").write(svg(name, name))
