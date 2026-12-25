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


def coil(s, x, y, label="", n=3):
    """an inductance from (x, y) down, and where it ends"""
    s.path(f"M{x},{y} " + "a4,5 0 0 1 0,10 " * n)
    if label:
        s.text(x + 10, y + 5 * n + 4, label, "start", "m")
    return (x, y + 10 * n)


@circuit("chip_ground_bounce", ["a switching pin", "die ground", "pad holding low", "pad holding high", "core clock, pin low",
                                "plain input, pin at 2.4 V"], w=500, h=230)
def _(s):
    p = s.box(150, 20, 150, 130, "RZ80", "", left=[("CLK", 34), ("in", 92)], right=[("A", 30), ("low", 72), ("high", 108)],
              bottom=[("GND", 60)], chip=True)
    s.text(56, 50, "its highest low,", "middle", "m")
    s.text(56, 61, "0.45 V", "middle", "m")
    s.wire((98, 54), p["CLK"])
    g = s.gate("buf", 200, 54, schmitt=True)
    s.wire((150, 54), g["i"][0])
    s.wire(g["o"], (250, 54))
    s.probe((240, 54), "core clock, pin low", "core clock", dy=17)
    s.text(56, 108, "a weak TTL high,", "middle", "m")
    s.text(56, 119, "2.4 V", "middle", "m")
    s.wire((98, 112), p["in"])
    g = s.gate("buf", 200, 112)
    s.wire((150, 112), g["i"][0])
    s.wire(g["o"], (250, 112))
    s.probe((240, 112), "plain input, pin at 2.4 V", "core side", dy=17)
    s.wire(p["A"], (440, 50))
    s.probe((346, 50), "a switching pin", "8 or 16 pins")
    s.load((420, 50), "50 pF")
    s.dot((420, 50))
    s.wire(p["low"], (372, 92))
    s.probe((346, 92), "pad holding low", "held low", dy=17)
    s.wire(p["high"], (372, 128))
    s.probe((346, 128), "pad holding high", "held high", dy=17)
    e = coil(s, p["GND"][0], p["GND"][1], "the ground pads' leads, 5 or 15 nH")
    s.gnd(e)
    s.probe(p["GND"], "die ground", dx=-10, dy=4, a="end")


@circuit("chip_neighbour_pins", ["a neighbour", "input, at the pin", "input, on the board", "input pad, core side"], w=500, h=225)
def _(s):
    p = s.chip(8, 30, 96, 160, right=[("out", 28), ("in", 80), ("out ", 132)])
    for k, y in (("out", 58), ("out ", 162)):
        s.wire(p[k], (330, y))
        s.load((310, y), "30 pF")
        s.dot((310, y))
    s.wire(p["in"], (450, 110))
    s.pull((450, 110), "10 or 1 kΩ", side=-1)
    s.load((400, 110), "15 pF")
    s.dot((400, 110))
    s.probe((160, 58), "a neighbour")
    s.probe((160, 110), "input, at the pin", "at the pin", dy=17)
    s.probe((350, 110), "input, on the board", "on the board", dy=17)
    s.probe((60, 110), "input pad, core side", "core side", dy=17)
    for y in (84, 136):
        s.cap(220, y, v=True, dash=True, lead=26)
    s.dot((220, 58))
    s.dot((220, 110))
    s.dot((220, 162))
    s.text(232, 88, "3 or 8 pF, and", "start", "m")
    s.text(232, 99, "coupled 0.3 or 0.4", "start", "m")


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


@circuit("zx80_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC15 74LS05", "two outputs", [("pull", 150, "R20 330 Ω")])


@circuit("zx80_reset", ["RESET pin", "RESET pad, core side"], h=160)
def _(s):
    reset_rc(s, "R21 220 kΩ", "C10 1 µF", "also the expansion connector")


@circuit("zx80_load_pulse", ["Q", "pulse", "CLK pin", "MREQ", "load"], w=570, h=286)
def _(s):
    u = s.box(8, 20, 64, 150, "IC18", "74LS74", right=[("Q", 30), ("not Q", 120)])
    s.wire(u["Q"], (140, 50))
    s.probe((106, 50), "Q")
    s.cap(160, 50, "C11 47 pF")
    s.dot((360, 50))
    s.res(360, 74, "R25 470 Ω", v=True)
    s.gnd((360, 94))
    s.probe((270, 50), "pulse")
    g = s.gate("inv", 112, 140, "IC15, twice", below=True)
    s.wire(u["not Q"], g["i"][0])
    p = s.chip(250, 110, 70, 90, left=[("CLK", 30)], right=[("MREQ", 60)])
    s.wire(g["o"], p["CLK"])
    s.pull((180, 140), "R20 330 Ω", side=-1)
    s.dot((180, 140))
    s.probe((216, 140), "CLK pin", dy=17)
    a = s.gate("nand", 420, 110, "IC16")
    s.wire((180, 50), (400, 50), (400, 103), a["i"][0])
    s.wire(p["MREQ"], (400, 170), (400, 117), a["i"][1])
    s.probe((366, 170), "MREQ")
    v = s.box(496, 68, 66, 62, "IC9", "74LS165", left=[("LD", 42)])
    s.wire(a["o"], v["LD"])
    s.probe((466, 110), "load")
    fixes(s, 212, "MREQ")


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


# ---------------------------------------------- shapes that many boards share
def clock_from(s, title, sub, parts, src=None, y=100):
    """a clock source, the parts along its line -- ("pull" / "res" / "load", x, label[, side]) -- and this chip's
    CLK pad; src: the signal shown at the source's output"""
    u = s.box(8, y - 20, 88, 40, title, sub, right=[("", 20)])
    cur = u[""][0]
    if src:
        s.probe((cur + 12, y), src, "", dy=17)
    for kind, x, label, *side in parts:
        side = side[0] if side else (-1 if kind == "load" else 1)
        if kind == "res":
            s.wire((cur, y), (x - 20, y))
            s.res(x, y, label, side=side)
            cur = x + 20
        elif kind == "pull":
            s.pull((x, y), label, side=side)
            s.dot((x, y))
        else:
            s.load((x, y), label, side=side)
            s.dot((x, y))
    cpu_clock(s, y, cur)


def reset_rc(s, r, c, also, button=None):
    """RESET on a resistor and a capacitor, into this chip's Schmitt pad; button: the reset button across the
    capacitor, drawn open, since what is simulated is the capacitor charging after it is let go"""
    p = s.chip(300, 50, 160, 80, left=[("RESET", 40)], above=True)
    s.wire((110, 90), p["RESET"])
    s.pull((110, 90), r)
    s.load((160, 90), c, side=-1)
    s.dot((160, 90))
    if button:
        s.switch((204, 90), button)
        s.dot((204, 90))
    s.text(20, 146, also, "start", "m")
    s.probe((262 if button else 240, 90), "RESET pin")
    g = s.gate("buf", 372, 90, schmitt=True)
    s.wire((300, 90), g["i"][0])
    s.wire(g["o"], (450, 90))
    s.probe((428, 90), "RESET pad, core side", "core side", dy=18)


def own_wr(s, ic, part, sel):
    """a part that takes the data bus on the CPU's own WR; its select comes from a custom chip"""
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    u = s.box(340, 40, 120, 160, ic, part, left=[("WR", 20), ("CS", 60), ("D", 130)])
    s.wire(p["WR"], u["WR"])
    s.probe((112, 60), "WR")
    g = s.box(160, 80, 110, 40, sel, "select", left=[(" ", 20)], right=[("", 20)])
    s.wire(p["IORQ"], g[" "])
    s.probe((112, 100), "IORQ", dy=17)
    s.wire((282, 100), u["CS"])
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


def wait_gen(s, ic, sub, pull, load, buf=None, drv=None):
    """the wait state of an opcode fetch: M1 into a wait generator, WAIT back on a pull-up (pull None: no pull-up);
    buf: a gate before the CPU's pin; drv: an open-collector inverter after the generator"""
    p = s.chip(8, 40, 84, 130, right=[("M1", 25), ("WAIT", 95)])
    u = s.box(356, 40, 106, 130, ic, sub, left=[("M1", 25), ("WAIT", 95)])
    s.wire(p["M1"], u["M1"])
    s.probe((150, 65), "M1")
    x = 104
    if buf:
        g = s.gate("buf", 176, 135, buf, flip=True, below=True)
        s.wire(p["WAIT"], g["o"])
        x = g["i"][0][0]
    if drv:
        g = s.gate("inv", 336, 135, drv, flip=True, below=True)
        s.wire(g["i"][0], u["WAIT"])
        s.wire((x, 135), g["o"])
    else:
        s.wire((x, 135), u["WAIT"])
    if pull:
        s.pull((286 if drv else 316, 135), pull, side=-1)
        s.dot((286 if drv else 316, 135))
        s.load((244 if drv else 274, 135), load, side=-1)
        s.dot((244 if drv else 274, 135))
    s.probe((215 if buf else 160, 135), "WAIT")
    s.probe((24, 135), "WAIT pad, core side", "core side", dx=-10, dy=18, a="start")
    if "CLK" in s.sig:                                       # the clock both are on: the CPU's pin
        s.wire((40, 196), (40, 170))
        s.probe((40, 196), "CLK", "CLK pin", dx=10, dy=4, a="start")


# ------------------------------------------------------ Sega Master System
@circuit("sms_clock", ["video chip output", "CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC5 315-5124", "video chip", [("load", 200, "two connectors\n20 pF")], src="video chip output")


@circuit("sms_reset", ["RESET pin", "RESET pad, core side"], h=160)
def _(s):
    reset_rc(s, "R130 100 kΩ", "C131 10 µF", "also the video chip, the I/O chip, both connectors")


@circuit("sms_ram_refresh", ["MREQ", "RFSH"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 160, right=[("MREQ", 30), ("RFSH", 120)])
    m = s.box(350, 36, 110, 150, "IC3 µPD4168", "work RAM", left=[("CE", 24), ("RFSH", 114)])
    g = s.box(170, 36, 120, 48, "IC5, IC4", "two custom chips", left=[(" ", 24)], right=[("", 24)])
    s.wire(p["MREQ"], g[" "])
    s.probe((120, 60), "MREQ")
    s.wire((302, 60), m["CE"])
    s.wire(p["RFSH"], m["RFSH"])
    s.probe((120, 150), "RFSH")
    s.load((250, 150), "C125 180 pF,\nfitted or not", side=-1)
    s.dot((250, 150))


# ------------------------------------------------------- Philips NMS 8245
@circuit("nms8245_clock", ["S-3527 output", "CLK pin", "core clock"], h=150)
def _(s):
    clock_from(s, "U11 S-3527", "MSX-Engine", [("res", 150, "R82 47 Ω"), ("res", 208, "R2 47 Ω", -1)], src="S-3527 output", y=85)


@circuit("nms8245_fdc_write", ["IORQ", "WR", "data pin"], h=215)
def _(s):
    own_wr(s, "U8 WD2793", "floppy controller", "gate array")


# --------------------------------------------------------- Yamaha YIS-503
@circuit("yis503_clock", ["75451 output", "CLK pin", "core clock"], h=175)
def _(s):
    clock_from(s, "9B SN75451", "open collector", [("pull", 142, "R31 82 Ω"), ("load", 174, "filter\n270 pF, or none"),
                                                    ("res", 218, "R34 68 Ω")], src="75451 output")


@circuit("yis503_m1_wait", ["M1", "WAIT", "WAIT pad, core side", "CLK"], h=205)
def _(s):
    wait_gen(s, "YM5214", "two flip-flops\non the CPU's clock,\nopen collector", "R71 680 Ω", "three slots\n40 / 80 pF")


@circuit("yis503_printer_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    a = s.gate("buf", 118, 60, "1A 74LS367")
    s.wire(p["WR"], a["i"][0])
    s.probe((100, 60), "WR", dy=17)
    y = s.box(118, 80, 96, 40, "YM5214", "printer select", left=[(" ", 20)], right=[("", 20)])
    s.wire(p["IORQ"], y[" "])
    s.probe((94, 100), "IORQ", dy=17)
    o1 = s.gate("or", 254, 72, "5A 74LS32")
    s.wire(a["o"], (240, 60), (240, 65), o1["i"][0])
    s.wire((226, 100), (240, 100), (240, 79), o1["i"][1])
    o2 = s.gate("or", 306, 82, "5A", below=True)
    s.wire(o1["o"], (294, 72), (294, 75), o2["i"][0])
    s.wire((296, 89), o2["i"][1])
    s.text(293, 100, "A0", "end", "m")
    u = s.box(372, 50, 88, 150, "7A", "74LS374\nprinter", left=[("CLK", 32), ("D", 120)])
    s.wire(o2["o"], u["CLK"])
    s.probe((346, 82), "latch clock", "", dy=18)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


# -------------------------------------------------------------- Sam Coupé
@circuit("sam_clock", ["ASIC output", "CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "Z7 ASIC", "6 MHz", [("load", 200, "connector\n15 pF")], src="ASIC output")


@circuit("sam_reset", ["RESET pin", "RESET pad, core side"], h=160)
def _(s):
    reset_rc(s, "R9 10 kΩ", "C4 47 µF", "also the ASIC and the disk drives", "SW2,\nlet go")


@circuit("sam_sound_write", ["IORQ", "WR", "data pin"], h=215)
def _(s):
    own_wr(s, "Z8 SAA1099", "sound chip", "Z7 ASIC")


# -------------------------------------------------------- Panasonic FS-A1
@circuit("fsa1_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC9 74LS367", "from the V9938", [("pull", 140, "R18 270 Ω"), ("load", 200, "C61 100 pF")])


@circuit("fsa1_wait", ["M1", "WAIT", "WAIT pad, core side", "CLK"], h=205)
def _(s):
    wait_gen(s, "S1985", "MSX-Engine:\nYamaha's two\nflip-flops taken", "R29 1.5 kΩ", "two slots\n30 / 60 pF")


# ----------------------------------------------------------- Sony HB-F1XD
@circuit("hbf1xd_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC22 V9938", "NMOS output", [("pull", 140, "R59 680 Ω"), ("load", 200, "the net\n80 pF")])


@circuit("hbf1xd_wait", ["M1", "WAIT", "WAIT pad, core side", "CLK"], h=205)
def _(s):
    wait_gen(s, "S1985", "MSX-Engine:\nYamaha's two\nflip-flops taken", "RB3 4.7 kΩ", "two slots\n30 / 60 pF")


# ------------------------------------------------------------ Casio MX-10
@circuit("mx10_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "TMS9118", "NMOS output", [("pull", 140, "RCLK 100 kΩ"), ("load", 200, "the net\n25 pF")])


@circuit("mx10_wait", ["M1", "WAIT", "WAIT pad, core side", "CLK"], h=205)
def _(s):
    wait_gen(s, "U1 HG61H06", "gate array:\nYamaha's two\nflip-flops taken", "2 kΩ", "the slot\n25 / 45 pF", buf="U4D 74LS08")


# ----------------------------------------------------------- Sharp MZ-80K
@circuit("mz80k_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC35 74LS244", "2 MHz", [("pull", 150, "R43 330 Ω"), ("load", 205, "IC55\n10 pF")])


@circuit("mz80k_ram_strobes", ["MREQ", "RFSH", "RAS, addressed bank", "RAS, another bank", "select", "CAS"], w=560, h=285)
def _(s):
    p = s.chip(8, 25, 62, 250, right=[("MREQ", 30), ("RFSH", 225)])
    a = s.gate("buf", 112, 55, "IC35 74LS244", below=True)
    b = s.gate("buf", 112, 250, "IC35")
    s.wire(p["MREQ"], a["i"][0])
    s.wire(p["RFSH"], b["i"][0])
    s.probe((97, 55), "MREQ")
    s.probe((97, 250), "RFSH", dy=17)
    d = s.box(176, 31, 100, 48, "IC47 74154", "74LS20: the bank", left=[(" ", 24)], right=[("", 24)])
    s.wire(a["o"], d[" "])
    n1 = s.gate("nor", 196, 120, "IC52 74LS02")
    s.dot((154, 55))
    s.wire((154, 55), (154, 180))
    s.dot((154, 113))
    s.wire((154, 113), n1["i"][0])
    s.wire(b["o"], (142, 250), (142, 127), n1["i"][1])
    f = s.box(226, 140, 84, 80, "IC55 74LS74", left=[("D", 40), ("CLR", 54), ("CK", 68)], right=[("Q", 48)])
    i = s.gate("inv", 176, 180, "IC54", below=False)
    s.wire((154, 180), i["i"][0])
    s.wire(i["o"], f["D"])
    s.dot((142, 194))
    s.wire((142, 194), f["CLR"])
    s.wire((204, 208), f["CK"])
    s.text(201, 211.5, "CPU clock", "end", "m")
    g1 = s.gate("nor", 350, 62, "IC52 74LS02")
    g2 = s.gate("nor", 350, 120, "another bank", below=True)
    s.wire((288, 55), g1["i"][0])
    s.wire(n1["o"], (320, 120))
    s.dot((320, 120))
    s.wire((320, 120), (320, 69), g1["i"][1])
    s.wire((320, 120), (320, 127), g2["i"][1])
    s.wire((338, 113), g2["i"][0])
    m = s.box(440, 36, 112, 110, "24 × 4116", "three banks", left=[("RAS", 26), ("RAS ", 84)], bottom=[("CAS", 90)])
    s.wire(g1["o"], m["RAS"])
    s.wire(g2["o"], m["RAS "])
    s.probe((405, 62), "RAS, addressed bank", "")
    s.probe((405, 120), "RAS, another bank", "")
    x = s.box(352, 168, 96, 56, "IC53, IC56", "74S157", left=[("S", 20)], right=[("Y", 20)])
    s.wire(f["Q"], x["S"])
    s.probe((331, 188), "select", dy=17)
    c = s.gate("inv", 474, 188, "two 74LS04", below=True)
    s.wire(x["Y"], c["i"][0])
    s.wire(c["o"], (530, 188), m["CAS"])
    s.probe((530, 174), "CAS", "")
    s.text(270, 134, "a refresh", "middle", "m")


@circuit("mz80k_vram_write", ["MREQ", "WR", "write enable", "address at the RAM"], w=560, h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("MREQ", 30), ("WR", 140)])
    a = s.gate("buf", 112, 60, "IC35 74LS244", below=True)
    b = s.gate("buf", 112, 170, "IC35", below=True)
    s.wire(p["MREQ"], a["i"][0])
    s.wire(p["WR"], b["i"][0])
    s.probe((97, 60), "MREQ")
    s.probe((97, 170), "WR")
    d = s.box(170, 36, 92, 48, "IC47 74154", "block D000", left=[(" ", 24)], right=[("", 24)])
    s.wire(a["o"], d[" "])
    x = s.box(322, 40, 104, 56, "IC38-IC40", "74LS157", left=[("S", 20)], right=[("Y", 20)])
    s.wire((274, 60), x["S"])
    m = s.box(474, 36, 78, 150, "2 × 2114", "video RAM", left=[("A", 24), ("WE", 127)])
    s.wire(x["Y"], m["A"])
    s.probe((448, 60), "address at the RAM", "")
    n1 = s.gate("nor", 300, 163, "IC23 74LS02", below=True)
    s.dot((290, 60))
    s.wire((290, 60), (290, 156), n1["i"][0])
    s.wire(b["o"], n1["i"][1])
    i = s.gate("inv", 362, 163, "IC21 74LS04")
    s.wire(n1["o"], i["i"][0])
    s.wire(i["o"], m["WE"])
    s.probe((430, 163), "write enable", "", dy=17)
    s.text(374, 112, "S low: the CPU's address", "middle", "m")


# ------------------------------------------------------------ Santaka-002
@circuit("santaka_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "D14 PLA", "open collector", [("pull", 150, "R18\n330 Ω / 1 kΩ tried"), ("load", 205, "the net\n30 pF")])


@circuit("santaka_reset", ["RESET pin", "RESET pad, core side"], h=160)
def _(s):
    reset_rc(s, "R26", "C3", "also the edge connector", "S1,\nlet go")


@circuit("santaka_port_fe", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    a = s.gate("buf", 118, 60, "D24")
    s.wire(p["WR"], a["i"][0])
    s.probe((100, 60), "WR", dy=17)
    y = s.box(118, 80, 96, 40, "D26, D27, D11", "A0 low: port FE", left=[(" ", 20)], right=[("", 20)])
    s.wire(p["IORQ"], y[" "])
    s.probe((94, 100), "IORQ", dy=17)
    o = s.gate("or", 262, 82, "D24")
    s.wire(a["o"], (248, 60), (248, 75), o["i"][0])
    s.wire((226, 100), (248, 100), (248, 89), o["i"][1])
    u = s.box(360, 50, 100, 150, "D66", "latch: border,\nsound", left=[("CLK", 32), ("D", 120)])
    s.wire(o["o"], u["CLK"])
    s.probe((322, 82), "latch clock", dy=18)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


# ------------------------------------------------- Pac-Man and Galaxian
@circuit("arcade_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "8B 74LS368", "or 8D 74367", [("pull", 150, "R20 220 Ω\n(R55)"), ("load", 205, "10 pF")])


@circuit("pacman_int_ack", ["IORQ", "M1", "vector latch clock"], h=205)
def _(s):
    p = s.chip(8, 30, 62, 130, right=[("IORQ", 30), ("M1", 100)])
    u = s.box(210, 35, 96, 152, "U0 '139", "in 6D", left=[("enable", 25), ("select", 95)], right=[("IORQ, not M1", 60)])
    s.wire(p["IORQ"], u["enable"])
    s.probe((130, 60), "IORQ")
    s.wire(p["M1"], u["select"])
    s.probe((130, 130), "M1")
    a = s.box(384, 65, 78, 60, "U7 '374", "vector", left=[("CK", 30)])
    s.wire(u["IORQ, not M1"], a["CK"])
    s.probe((346, 95), "vector latch clock", "")


@circuit("pacman_vector_latch", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    s.wire(p["WR"], (150, 60))
    s.probe((106, 60), "WR")
    s.text(156, 63.5, "not used on this board", "start", "m")
    g = s.box(160, 80, 110, 40, "U0 '139", "IORQ, not M1", left=[(" ", 20)], right=[("", 20)])
    s.wire(p["IORQ"], g[" "])
    s.probe((112, 100), "IORQ", dy=17)
    u = s.box(360, 50, 100, 150, "U7 '374", "interrupt\nvector", left=[("CK", 50), ("D", 120)])
    s.wire(g[""], u["CK"])
    s.probe((316, 100), "latch clock", dy=18)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")


@circuit("galaxian_write_enable", ["WR", "WR buffered", "WEN", "write strobe"], w=520, h=215)
def _(s):
    p = s.chip(8, 30, 62, 80, right=[("WR", 30)])
    b = s.gate("buf", 124, 60, "8D 74367")
    s.wire(p["WR"], b["i"][0])
    s.probe((102, 60), "WR", dy=17)
    u = s.box(296, 36, 92, 160, "8M 74138", "write strobes", left=[("WR", 24), ("WEN", 96)], right=[("VRAM", 60)])
    s.wire(b["o"], u["WR"])
    s.probe((210, 60), "WR buffered")
    f = s.box(110, 116, 104, 72, "6S 7474", "wait, half a\nclock later", left=[("CK", 16)], right=[("/Q", 16)])
    s.wire((84, 132), f["CK"])
    s.text(81, 135.5, "board clock", "end", "m")
    s.wire(f["/Q"], u["WEN"])
    s.probe((256, 132), "WEN")
    m = s.box(442, 66, 70, 60, "video RAM", left=[("WE", 30)])
    s.wire(u["VRAM"], m["WE"])
    s.probe((415, 96), "write strobe", "")


@circuit("galaxian_latch_write", ["IORQ", "WR", "latch clock", "data pin"], h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    b = s.gate("buf", 124, 60, "8D 74367")
    s.wire(p["WR"], b["i"][0])
    s.probe((102, 60), "WR", dy=17)
    g = s.box(190, 36, 100, 48, "8M 74138", "MREQ, address", left=[(" ", 24)], right=[("", 24)])
    s.wire(b["o"], g[" "])
    s.wire(p["IORQ"], (130, 100))
    s.probe((106, 100), "IORQ", dy=17)
    s.text(136, 103.5, "not used on this board", "start", "m")
    u = s.box(372, 36, 88, 164, "9N 74259", "control bits", left=[("G", 24), ("D", 134)])
    s.wire(g[""], u["G"])
    s.probe((330, 60), "latch clock")
    t = s.gate("buf", 230, 170, "9B 74LS245")
    s.wire(p["D0-D7"], t["i"][0])
    s.wire(t["o"], u["D"])
    s.probe((150, 170), "data pin")


# ---------------------------------------------------- Spectravideo SV-328
@circuit("sv328_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "IC29 7406", "open collector", [("pull", 150, "R1 220 Ω"), ("load", 205, "5 pF")])


@circuit("sv328_m1_wait", ["M1", "WAIT", "WAIT pad, core side", "CLK"], h=205)
def _(s):
    wait_gen(s, "IC19 74LS74", "two flip-flops,\nclocked ahead\nof the CPU", None, "")


@circuit("sv328_vdp_write", ["IORQ", "WR", "CSW", "data pin"], w=560, h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("IORQ", 30), ("WR", 85), ("D0-D7", 140)])
    a = s.gate("inv", 108, 60, "IC23 74LS04")
    s.wire(p["IORQ"], a["i"][0])
    s.probe((95, 60), "IORQ", dy=17)
    b = s.gate("nand", 186, 67, "IC24 74LS00", below=True)
    s.wire(a["o"], b["i"][0])
    s.wire((174, 74), b["i"][1])
    s.text(171, 77.5, "M1", "end", "m")
    d = s.box(262, 43, 92, 48, "IC21 74LS138", "A7-A2", left=[(" ", 24)], right=[("", 24)])
    s.wire(b["o"], d[" "])
    c = s.gate("buf", 388, 67, "IC30 74LS08")
    s.wire(d[""], c["i"][0])
    u = s.box(462, 36, 90, 164, "TMS9918A", "video chip", left=[("CSW", 31), ("D", 134)])
    s.wire(c["o"], u["CSW"])
    s.probe((432, 67), "CSW", dy=17)
    s.wire(p["WR"], (130, 115))
    s.probe((106, 115), "WR")
    s.text(136, 118.5, "not used in the decoder", "start", "m")
    s.wire(p["D0-D7"], u["D"])
    s.probe((260, 170), "data pin")


# ----------------------------------------------------------- ColecoVision
@circuit("coleco_clock", ["74LS74 and Q2", "CLK pin", "core clock"], h=200)
def _(s):
    u = s.box(8, 80, 76, 76, "U8 74LS74", "7.16 MHz / 2", right=[("/Q", 46), ("Q", 60)])
    q = s.box(176, 62, 62, 40, "Q2 PNP", left=[("b", 16)], top=[(" ", 14)], bottom=[("", 14)])
    s.res(134, 78, "R13 ‖ C4")
    s.wire(u["/Q"], (102, 126), (102, 78), (114, 78))
    s.wire((154, 78), q["b"])
    s.vcc(q[" "])
    s.text(246, 70, "R13 1.1 kΩ, C4 68 pF", "start", "m")
    s.text(246, 81, "R11 180 Ω base to +5 V", "start", "m")
    s.wire(u["Q"], (200, 140))
    s.wire(q[""], (190, 140))
    s.dot((190, 140))
    s.probe((130, 140), "74LS74 and Q2", "", dy=17)
    s.text(96, 188, "also the video and sound chips' clocks", "start", "m")
    s.res(220, 140, "R60 47 Ω", side=-1)
    cpu_clock(s, 140, 240)


@circuit("coleco_wait", ["M1", "WAIT", "WAIT pad, core side"], h=205)
def _(s):
    wait_gen(s, "U8 74LS74", "toggles as the\nCPU's clock falls\nwhile M1 is low", "R15 2.7 kΩ", "30 pF", drv="U7 74LS05")


@circuit("coleco_io_decoder", ["IORQ", "WR", "CSR"], h=205)
def _(s):
    p = s.chip(8, 30, 62, 130, right=[("IORQ", 30), ("WR", 100)])
    u = s.box(190, 35, 100, 152, "U6 74LS138", "A7-A5", left=[("enable", 25), ("select", 95)], right=[("write", 40), ("read", 80)])
    s.wire(p["IORQ"], u["enable"])
    s.probe((130, 60), "IORQ")
    s.wire(p["WR"], u["select"])
    s.probe((130, 130), "WR")
    a = s.box(372, 50, 90, 90, "U9 TMS9928A", "video chip", left=[("CSW", 25), ("CSR", 65)])
    s.wire(u["write"], a["CSW"])
    s.wire(u["read"], a["CSR"])
    s.probe((332, 115), "CSR", dy=17)


# ---------------------------------- BBC Micro: Acorn Z80 Second Processor
@circuit("bbcz80_clock", ["CLK pin", "core clock"], h=200)
def _(s):
    u = s.box(8, 120, 76, 40, "IC17 74S74", "12 MHz / 2", right=[("Q", 20)])
    q = s.box(176, 62, 78, 40, "Q1 2N3906", left=[("b", 16)], top=[(" ", 14)], bottom=[("", 14)])
    s.res(134, 78, "R5 ‖ C7")
    s.dot((104, 140))
    s.wire((104, 140), (104, 78), (114, 78))
    s.wire((154, 78), q["b"])
    s.vcc(q[" "], "+5 V, R8 22 Ω")
    s.text(262, 70, "R5 1.2 kΩ, C7 33 pF", "start", "m")
    s.text(262, 81, "R6 220 Ω base to emitter", "start", "m")
    g = s.gate("inv", 140, 140, "IC24 74S04", below=True)
    s.wire(u["Q"], g["i"][0])
    s.wire(q[""], (190, 140))
    s.dot((190, 140))
    cpu_clock(s, 140, g["o"][0])


@circuit("bbcz80_rom_wait", ["MREQ", "RD", "WAIT", "WAIT pad, core side"], h=215)
def _(s):
    p = s.chip(8, 30, 84, 160, right=[("MREQ", 25), ("RD", 55), ("WAIT", 125)])
    o = s.gate("or", 160, 70, "IC22 74LS32")
    s.wire(p["MREQ"], (146, 55), (146, 63), o["i"][0])
    s.wire(p["RD"], (146, 85), (146, 77), o["i"][1])
    s.probe((118, 55), "MREQ")
    s.probe((118, 85), "RD", dy=17)
    f = s.box(214, 44, 96, 52, "IC16 74LS74", "two, on the\nCPU's clock", left=[(" ", 26)], right=[("", 26)])
    s.wire(o["o"], f[" "])
    g = s.gate("nand", 346, 70, "IC21 74LS00")
    s.wire(f[""], (334, 70), (334, 63), g["i"][0])
    s.wire((334, 77), g["i"][1])
    a = s.gate("nand", 360, 155, "IC19 74LS132", flip=True, below=True)
    b = s.gate("nand", 280, 155, "IC19", flip=True, below=True)
    s.wire(g["o"], (400, 70), (400, 155), (360, 155))
    s.wire(a["o"], (280, 155))
    s.wire(b["o"], p["WAIT"])
    s.probe((180, 155), "WAIT")
    s.probe((24, 155), "WAIT pad, core side", "core side", dx=-10, dy=18, a="start")


@circuit("bbcz80_rom_latch", ["M1", "MREQ", "A15", "latch clear"], h=195)
def _(s):
    p = s.chip(8, 30, 62, 130, right=[("M1", 25), ("A15", 60), ("MREQ", 95)])
    a = s.gate("inv", 130, 55, "IC24 74S04")
    b = s.gate("inv", 130, 125, "IC25 74LS04", below=True)
    s.wire(p["M1"], a["i"][0])
    s.wire(p["MREQ"], b["i"][0])
    s.probe((100, 55), "M1")
    s.probe((104, 90), "A15")
    s.probe((104, 125), "MREQ")
    g = s.gate("and", 216, 90, "IC20 74LS11", ins=3)
    s.wire(a["o"], (196, 55), (196, 81), g["i"][0])
    s.wire(p["A15"], g["i"][1])
    s.wire(b["o"], (196, 125), (196, 99), g["i"][2])
    c = s.gate("inv", 280, 90, "IC24 74S04")
    s.wire(g["o"], c["i"][0])
    u = s.box(372, 48, 90, 64, "IC15 74S74", "ROM paged in", left=[("CLR", 42)])
    s.wire(c["o"], u["CLR"])
    s.probe((336, 90), "latch clear", "")


# --------------------------------------------------------- Pentagon 128K
@circuit("pentagon_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "DD1 74ALS04", "14 MHz / 4", [("pull", 150, "10 kΩ"), ("load", 205, "DD45, DD5\n15 pF")])


@circuit("pentagon_reset", ["RESET pin", "RESET pad, core side"], h=160)
def _(s):
    reset_rc(s, "10 kΩ", "C8 10 µF", "also the paging latch and the disk interface", "button,\nlet go")


@circuit("pentagon_dos_latch", ["M1", "MREQ", "A14", "latch preset"], w=524, h=195)
def _(s):
    p = s.chip(8, 30, 62, 130, right=[("M1", 18), ("MREQ", 32), ("A14", 95)])
    a = s.gate("or", 130, 55, "DD77.2")
    s.wire(p["M1"], a["i"][0])
    s.wire(p["MREQ"], a["i"][1])
    s.probe((98, 48), "M1")
    s.probe((112, 62), "MREQ", dy=17)
    b = s.gate("or", 130, 125, "DD77.1", below=True)
    s.wire(p["A14"], (116, 125), (116, 118), b["i"][0])
    s.wire((118, 132), b["i"][1])
    s.text(115, 146, "A15", "end", "m")
    s.probe((98, 125), "A14")
    c = s.gate("inv", 180, 125, "DD84.5", below=True)
    s.wire(b["o"], c["i"][0])
    g = s.gate("or", 250, 90, "DD77.4")
    s.wire(a["o"], (232, 55), (232, 83), g["i"][0])
    s.wire(c["o"], (232, 125), (232, 97), g["i"][1])
    h = s.gate("and", 316, 97, "DD82.2")
    s.wire(g["o"], h["i"][0])
    s.wire((304, 104), h["i"][1])
    s.text(301, 116, "RESET", "end", "m")
    u = s.box(452, 67, 62, 60, "DD76.2", "TR-DOS", left=[("S", 30)])
    s.wire(h["o"], u["S"])
    s.load((396, 97), "C20 270 pF", side=-1, drop=16)
    s.dot((396, 97))
    s.probe((422, 97), "latch preset", "")


@circuit("pentagon_ay_strobes", ["IORQ", "WR", "BDIR", "BC1"], w=500, h=205)
def _(s):
    p = s.chip(8, 30, 62, 140, right=[("IORQ", 30), ("WR", 110)])
    g = s.box(140, 38, 108, 44, "DD105.3, DD104.3", "A15, A13, not A1", left=[(" ", 22)], right=[("", 22)])
    s.wire(p["IORQ"], g[" "])
    s.probe((106, 60), "IORQ")
    a = s.gate("nor", 316, 67, "DD105.1")
    b = s.gate("nor", 316, 133, "DD105.2", below=True)
    s.dot((276, 60))
    s.wire(g[""], (296, 60), a["i"][0])
    s.wire((298, 74), a["i"][1])
    s.text(295, 86, "A14, M1", "end", "m")
    s.wire((276, 60), (276, 126), b["i"][0])
    s.wire(p["WR"], b["i"][1])
    s.probe((106, 140), "WR")
    u = s.box(410, 22, 82, 140, "AY-3-8910", "sound chip", left=[("BC1", 45), ("BDIR", 111)])
    s.wire(a["o"], u["BC1"])
    s.wire(b["o"], u["BDIR"])
    s.probe((378, 67), "BC1")
    s.probe((378, 133), "BDIR")

# ---------------------------------------------------------- Heathkit H89
@circuit("h89_clock", ["CLK pin", "core clock"], h=165)
def _(s):
    clock_from(s, "U502 7492", "12.288 MHz / 6", [("pull", 150, "R503 330 Ω"), ("load", 205, "30 pF")])


@circuit("h89_nmi_decoder", ["IORQ", "M1", "M1 inverted", "NMI"], w=500, h=225)
def _(s):
    p = s.chip(8, 30, 62, 180, right=[("IORQ", 30), ("M1", 85), ("NMI", 150)])
    a = s.gate("buf", 130, 60, "U509 74LS241", below=True)
    b = s.gate("buf", 130, 115, "U509", below=True)
    s.wire(p["IORQ"], a["i"][0])
    s.probe((100, 60), "IORQ")
    s.wire(p["M1"], b["i"][0])
    s.probe((100, 115), "M1")
    c = s.gate("inv", 210, 115, "U562D 74LS132", below=True)
    s.wire(b["o"], c["i"][0])
    u = s.box(370, 36, 110, 164, "U550 PROM", "I/O ports,\nA7-A0", left=[("IORQ low", 24), ("M1 high", 79), ("NMI", 144)])
    s.wire(a["o"], u["IORQ low"])
    s.wire(c["o"], u["M1 high"])
    s.probe((300, 115), "M1 inverted")
    s.wire(u["NMI"], p["NMI"])
    s.pull((300, 180), "RP513 1 kΩ")
    s.dot((300, 180))
    s.probe((180, 180), "NMI")


@circuit("h89_write_enable", ["MREQ", "RD", "PROM enable", "WE"], w=590, h=225)
def _(s):
    p = s.chip(8, 30, 62, 150, right=[("RD", 30), ("MREQ", 100)])
    a = s.gate("buf", 130, 60, "U509 74LS241", below=True)
    s.wire(p["RD"], a["i"][0])
    s.probe((100, 60), "RD")
    b = s.gate("inv", 124, 130, "U562A", below=True)
    s.wire(p["MREQ"], b["i"][0])
    s.probe((98, 130), "MREQ")
    g = s.gate("nand", 290, 130, "U562B 74LS132")
    s.dot((180, 130))
    s.wire(b["o"], (180, 130), (180, 123), g["i"][0])
    s.res(216, 165, "R513 150 Ω", side=-1)
    s.wire((180, 130), (180, 165), (196, 165))
    s.wire((236, 165), (270, 165), (270, 137), g["i"][1])
    s.load((256, 165), "C554 270 pF")
    s.dot((256, 165))
    u = s.box(380, 36, 96, 150, "U517 PROM", "A15-A13,\nRFSH", left=[("RD", 24), ("CS", 94)], right=[("WE", 60)])
    s.wire(a["o"], u["RD"])
    s.wire(g["o"], u["CS"])
    s.probe((348, 130), "PROM enable", dy=17)
    m = s.box(526, 66, 56, 60, "RAM", "4116", left=[("W", 30)])
    s.wire(u["WE"], m["W"])
    s.pull((492, 96), "1 kΩ")
    s.dot((492, 96))
    s.probe((508, 96), "WE", dy=17)


@circuit("h89_gp_latch", ["IORQ", "WR", "latch clock", "data pin"], w=490, h=215)
def _(s):
    p = s.chip(8, 30, 62, 170, right=[("WR", 30), ("IORQ", 70), ("D0-D7", 140)])
    b = s.gate("buf", 124, 60, "U509 74LS241")
    s.wire(p["WR"], b["i"][0])
    s.probe((102, 60), "WR", dy=17)
    g = s.gate("or", 268, 67, "U553B 74LS32")
    s.wire(b["o"], g["i"][0])
    d = s.box(140, 84, 84, 32, "U550 PROM", left=[(" ", 16)], right=[("", 16)])
    s.wire(p["IORQ"], d[" "])
    s.probe((106, 100), "IORQ", dy=17)
    s.wire(d[""], (248, 100), (248, 74), g["i"][1])
    u = s.box(378, 36, 104, 164, "U552 74LS273", "ROM off,\nsingle step,\n2 ms clock", left=[("CK", 31), ("D", 134)])
    s.wire(g["o"], u["CK"])
    s.probe((334, 67), "latch clock", dy=17)
    s.wire(p["D0-D7"], u["D"])
    s.probe((215, 170), "data pin")
