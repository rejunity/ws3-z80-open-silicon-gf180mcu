#!/usr/bin/env python3
"""scenarios.py - the circuits run.py simulates.

Each scenario builds one or more decks (bench.Deck), runs them at a corner
and returns what it watched. Board circuits are from the machines' own
schematics (glitch/README.md lists the drawings and what could not be read
from them); part values are quoted in each scenario's `source`.
"""
import concurrent.futures
import itertools
import math

import bench
from bench import Deck, BI, IN_C, IN_S, VIL, VIH

ALL = {}
DATA = [f"D{i}" for i in range(8)]
ADDR = [f"A{i}" for i in range(16)]


def scenario(name, machine, title, what, source, expect="clean", reading=None):
    """machine: the board the circuit is on, or several that have the same circuit, part for part (the
    first is the one whose drawing is quoted; the others are in "also")"""
    def reg(fn):
        on = [machine] if isinstance(machine, str) else list(machine)
        ALL[name] = {"fn": fn, "machine": on[0], "title": title, "what": " ".join(what.split()),
                     "source": " ".join(source.split()), "expect": expect}
        if on[1:]:
            ALL[name]["also"] = on[1:]
        if reading:
            ALL[name]["reading"] = " ".join(reading.split())
        return fn
    return reg


def watch(w, node, t0, t1, expect, what, lo=VIL, hi=VIH):
    """One watched node from t0 to t1: should switch `expect` times."""
    sw = bench.switches(w, node, t0, t1, lo, hi)
    mn, mx = bench.extremes(w, node, t0, t1)
    v = "clean"
    if len(sw) > expect:
        v = "double"
    elif expect == 0 and mn < hi and mx > lo:      # holds, but not on its side of both levels
        v = "runt"
    return {"what": what, "expect": expect, "switched_at": sw, "min_V": mn, "max_V": mx, "verdict": v}


def view(views, label, w, t0, t1, traces):
    """One selectable plot of the site's figure: {the name a signal is shown by (and drawn by in circuits.py):
    its node} of w from t0 to t1 ns. A second call with the same label adds another deck's traces to it."""
    v = views.setdefault(label, {"t0": t0, "traces": {}})
    for name, node in traces.items():
        v["traces"][name] = bench.sample(w, [node], t0, t1, n=1500)[node]


def judge(views, label, *found):
    """What the site marks a view's button with: the worst of these watch() results or verdicts. So an NMOS Z80's
    case is judged as the chip's is without counting in the scenario's own verdict, which is about the chip.
    A view never judged takes its scenario's verdict."""
    v = views[label]
    for f in found:
        v["verdict"] = max(v.get("verdict", "clean"), f["verdict"] if isinstance(f, dict) else f,
                           key=("clean", "runt", "double").index)


# Fixes to try on a scenario whose circuit the chip does not pass: a change to the chip (a Schmitt pad where
# it has a plain one) and parts an adapter under the chip could carry (bench.Deck.adapter), or the board
# (a stronger pull-up). A scenario runs its circuit with every set of those that apply to it; each is a case of
# its plot, named "this chip + <fix> + <fix>", which the site offers as switches beside "this chip" and
# "NMOS Z80". They are judged as the chip's own case is and do not enter the scenario's verdict.
FIXES = (("schmitt", "Schmitt pad"), ("series", "150 Ω in series"), ("diode", "diode and 1 kΩ"), ("pullup", "2.2 kΩ pull-up"))


def fix_sets(*keys):
    """every set of these fixes: none, each alone, the pairs, ..."""
    return [c for n in range(len(keys) + 1) for c in itertools.combinations(keys, n)]


def who(cpu, fix=()):
    return " + ".join(["this chip" if cpu == "chip" else "NMOS Z80"] + [name for key, name in FIXES if key in fix])


def together(fn, cases):
    """fn over the cases, side by side (bench.SLOTS bounds the ngspice runs), in the cases' order"""
    with concurrent.futures.ThreadPoolExecutor(16) as ex:
        return list(ex.map(fn, cases))


def cured(figs, k, found):
    """The figure that says which fixes leave a circuit clean: `found` {a set of fixes: its verdict}.
    The smallest sets only: one that holds a clean set is not named again."""
    if found[()] == "clean":
        return
    ok = [set(f) for f, v in found.items() if v == "clean"]
    least = [f for f in ok if not any(g < f for g in ok)]
    figs[f"fixes that leave it clean{k}"] = "; ".join(
        " + ".join(name for key, name in FIXES if key in f) for f in least) if least else "none of those tried"


# The NMOS Z80 as a reference driver: twice the datasheet's guaranteed drive
# (2.0 mA at 0.4 V, 0.25 mA at 2.4 V), the pull-up a source follower with
# its square law, which gives 3.7 mA into a pin at 0 V and a rise of about
# 30 ns to 2.0 V on 50 pF. Not a characterised part: no typical curves are
# published.
def nmos_z80(d, q, node):
    d.nmos_out(q, node, ron=100.0, isat=0.012, kup=0.5e-3 / 1.4 ** 2)


# =========================================================== the chip alone
@scenario("chip_data_release", "chip", "data pad let go while its image changes",
          """Every write ends with the data pads' enable falling on the same rising clock edge on which the core's
          data image changes (census.py). The image is at the pad before the enable (arrivals.py), so for that long
          the pad pushes the pin toward the new image, then lets go. Simulated with this corner's longest such time
          over all eight pads and min / nominal / max wiring, into 10, 30 and 100 pF, in both directions. The verdict
          is read at 30 pF: a Z80's data bus carries a ROM, a RAM and its wiring at the least.""",
          "the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board",
          reading="""The pin is pushed for 1.4 to 3.8 ns and moves 0.5 to 0.6 V at 30 pF, under 0.2 V at 100 pF, and
          then floats there: it does not come back by itself and does not reach a logic level. It happens half a
          clock after WR has risen, when nothing reads the data bus. On a bare pin (10 pF) the push reaches the
          0.8 - 2.0 V band.""")
def chip_data_release(ctx, corner, arr):
    skew, pad = arr.skew(corner, DATA, "off")
    figs, watched, waves, views = {"longest push, ns": skew, "on pad": pad}, [], {}, {}
    for up in (0, 1):
        for load in (10, 30, 100):
            d = Deck(ctx, corner, f"data_release_{up}_{load}")
            t1 = 30.0
            d.core("a", 1 - up, [(t1, up)])
            d.core("oe", 1, [(t1 + skew, 0)])
            d.bi_t("pin", "a", "oe")
            d.c("pin", load)
            w = d.run(["a", "oe", "pin"], t1 + 50)
            rest = d.vio * (1 - up)
            end = bench.at(w, "pin", t1 + 49)
            figs[f"pin pushed {'up' if up else 'down'} by, V, {load} pF"] = round(abs(end - rest), 2)
            view(views, f"{load} pF", w, t1 - 2, t1 + 20, {"pin, was low" if up else "pin, was high": "pin"})
            if up:
                view(views, f"{load} pF", w, t1 - 2, t1 + 20, {"enable, core side": "oe"})
            if load == 30:
                watched.append(watch(w, "pin", t1 - 2, t1 + 49, 0, f"data pin at 30 pF, held {'low' if up else 'high'}"))
                waves.setdefault("data pin let go, 30 pF", {})["pushed up" if up else "pushed down"] = \
                    bench.sample(w, ["pin"], t1 - 2, t1 + 20)["pin"]
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "30 pF"}


@scenario("chip_address_takeup", "chip", "address pad taken up with a new address",
          """After a bus grant or the RESET idle the address pads' enable rises on the same clock edge on which the
          address changes. The address is at the pad before the enable at every pad and corner (arrivals.py), by as
          little as 0.1 ns. Simulated with this corner's smallest lead: the pin rests at the level of the new address
          bit (10 kohm), the image before it was the other level. If the enable won, the pin would be driven to the
          old image first.""",
          "the chip; a 10 kohm pull on the pin stands for whatever held the floating bus")
def chip_address_takeup(ctx, corner, arr):
    lead = -arr.skew(corner, ADDR, "on")[0]
    figs, watched, waves, views = {"smallest lead of the address over its enable, ns": round(lead, 2)}, [], {}, {}
    for new in (0, 1):
        for load in (10, 50):
            d = Deck(ctx, corner, f"addr_takeup_{new}_{load}")
            t1 = 30.0
            d.core("a", 1 - new, [(t1, new)])
            d.core("oe", 0, [(t1 + lead, 1)])
            d.bi_t("pin", "a", "oe")
            d.c("pin", load)
            d.r("pin", "dvdd" if new else "0", 10000)
            w = d.run(["a", "oe", "pin"], t1 + 40)
            mn, mx = bench.extremes(w, "pin", t1 - 2, t1 + 39)
            figs[f"pin resting {'high' if new else 'low'} moves by, V, {load} pF"] = round((d.vio - mn) if new else mx, 2)
            watched.append(watch(w, "pin", t1 - 2, t1 + 39, 0, f"address pin resting {'high' if new else 'low'}, {load} pF"))
            view(views, f"{load} pF", w, t1 - 2, t1 + 20, {"pin, rests high" if new else "pin, rests low": "pin"})
            if new:
                view(views, f"{load} pF", w, t1 - 2, t1 + 20, {"enable, core side": "oe"})
            if load == 10:
                waves.setdefault("address pin taken up, 10 pF", {})["rests high" if new else "rests low"] = \
                    bench.sample(w, ["pin"], t1 - 2, t1 + 20)["pin"]
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "10 pF"}


@scenario("chip_strobe_grant", "chip", "MREQ IORQ RD WR let go and taken up in a bus grant",
          """The four strobes are let go and taken up high with their image unchanged (census.py), so only the pad
          itself could move the pin: its enable turning off and on with the data high. The pin floats high on 30 pF
          with nothing else on it, then is taken up again.""",
          "the chip; no board")
def chip_strobe_grant(ctx, corner, arr):
    d = Deck(ctx, corner, "strobe_grant")
    d.add(f"V_a a 0 {d.vdd}")
    d.core("oe", 1, [(30, 0), (230, 1)])
    d.bi_t("pin", "a", "oe")
    d.c("pin", 30)
    w = d.run(["oe", "pin"], 280)
    mn, mx = bench.extremes(w, "pin", 28, 279)
    views = {}
    view(views, "a bus grant", w, 25, 260, {"strobe pin": "pin", "enable, core side": "oe"})
    return {"views": views, "figures": {"lowest level of the floating strobe, V": mn, "highest, V": mx},
            "watch": [watch(w, "pin", 28, 279, 0, "strobe pin through the grant")],
            "waves": {"strobe pin let go and taken up": bench.sample(w, ["pin", "oe"], 25, 260)}}


@scenario("chip_busak_release", "chip", "BUSAK falling against the bus pads letting go",
          """BUSAK falls on the rising clock edge on which the chip lets its bus go (census.py), and its data is at
          its pad before the last bus pad's enable has fallen (arrivals.py): can the pin say "the bus is yours"
          while a pad still drives? BUSAK's pad at its earliest into 15 pF, against the bus pad whose enable falls
          last, at its latest, holding a line low against 1 kohm to +5 V and nothing else: when that line
          starts up, and when BUSAK passes 1.3 V.""",
          "the chip (final netlist, OpenSTA arrivals, PDK pad netlist); no board",
          reading="""BUSAK reaches a TTL low 0.8 to 2.4 ns after the last pad has let go, on a light load and
          with the wiring's extremes against it: the pad that says so is no faster than the pads that do it. The NMOS Z80's datasheet promises no order
          between the two either, and whatever takes the bus has its own enable delay after BUSAK (a 7406 and a
          74LS08 on the Commodore 128, a clocked 8257 on the PC-8801).""")
def chip_busak_release(ctx, corner, arr):
    bus = DATA + ADDR + ["MREQ", "IORQ", "RD", "WR"]
    last, pad = max((arr.span(corner, p, "OE", "rise", "f")[1], p) for p in bus)
    d = Deck(ctx, corner, "busak_release")
    t0 = 30.0
    d.pin(arr, "BUSAK", "busak", 1, [(t0, "rise", 0)], when="early")
    d.c("busak", 15)
    d.core("oe", 1, [(t0 + last, 0)])
    d.bi_t("line", "lo", "oe")
    d.r("vcc", "line", 1000)                                  # nothing else on it: it rises as soon as the pad is off
    w = d.run(["busak", "line", "oe"], t0 + 60)
    off = bench.crossing(w, "line", 1.0, True, t0)
    ack = bench.crossing(w, "busak", 1.3, False, t0)
    figs = {"BUSAK's data at its pad before the last bus pad's enable falls, ns": round(last - arr.span(corner, "BUSAK", "A", "rise", "f")[0], 2),
            "that pad": pad,
            "the pad has let go (its line at 1.0 V) after the CLK pin's edge, ns": round(off - t0, 1),
            "BUSAK passes 1.3 V after the CLK pin's edge, ns": round(ack - t0, 1),
            "BUSAK is low after the bus is let go by, ns": round(ack - off, 1)}
    views = {}
    view(views, "the bus let go", w, t0, t0 + 40, {"BUSAK": "busak", "bus line": "line", "bus pad's enable, core side": "oe"})
    return {"figures": figs, "views": views,
            "watch": [watch(w, "busak", t0 - 5, t0 + 59, 1, "BUSAK pin"),
                      watch(w, "line", t0 - 5, t0 + 59, 1, "the bus line, let go low and pulled up by 1 kohm")],
            "waves": {"BUSAK falling as a bus pad lets go": bench.sample(w, ["busak", "line", "oe"], t0, t0 + 40)}}


@scenario("chip_clock_slow_edge", "chip", "CLK pad on slow and noisy edges",
          """Can the core's clock switch twice on one edge of CLK? The CLK pad is a Schmitt trigger (in_s). CLK ramps
          from 0.2 V to 0.2 V under the supply and back in 30 ns (the Z80A's limit), 200 ns and 2 us, with a 20 MHz
          sine of 0.3 V peak to peak on it the whole time. Counted on the pad's core side.""",
          "the chip; no board",
          reading="""The pad's hysteresis is the figure to hold a board's clock against: noise on a slow edge under
          it cannot make a second clock.""")
def chip_clock_slow_edge(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    for edge in (30, 200, 2000):
        d = Deck(ctx, corner, f"clk_edge_{edge}")
        ramp = edge / 0.8
        t1, t2 = 20.0, 20.0 + ramp + 60
        tend = t2 + ramp + 40
        lo, hi = 0.2, d.vio - 0.2          # the noise stays inside the rails
        d.pwl("ramp", [(0, lo), (t1, lo), (t1 + ramp, hi), (t2, hi), (t2 + ramp, lo)])
        d.add("V_n clk ramp SIN(0 0.15 20meg)")
        d.in_pad(IN_S, "clk", "y")
        w = d.run(["clk", "y", "ramp"], tend, tmax=min(0.25, edge / 400))
        up, dn = bench.crossing(w, "y", d.vdd / 2, True), bench.crossing(w, "y", d.vdd / 2, False, t2)
        if edge == 2000:
            figs["CLK level where the core clock rises, V"] = bench.at(w, "ramp", up)
            figs["where it falls, V"] = bench.at(w, "ramp", dn)
            figs["hysteresis, V"] = round(figs["CLK level where the core clock rises, V"] - figs["where it falls, V"], 2)
        half = d.vdd / 2
        watched.append(watch(w, "y", 0, tend, 2, f"core clock, {edge} ns edges with 0.3 V of noise", half - 0.5, half + 0.5))
        view(views, {30: "30 ns edge", 200: "200 ns edge", 2000: "2 µs edge"}[edge], w, t1 - 10, t1 + ramp + 20,
             {"CLK pin": "clk", "core clock": "y"})
        if edge == 200:
            waves["CLK with 0.3 V of noise, 200 ns edge"] = bench.sample(w, ["clk", "y"], t1, t1 + ramp + 20)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "200 ns edge"}


# ==================================================================== ZX81
def ula_out(d, q, node, strong):
    """A Ferranti ULA output. Its strength is not published: two guesses,
    a weak one (TTL-level, 1.6 mA class) and a strong one (LS class)."""
    if strong:
        d.nmos_out(q, node, ron=30.0, isat=0.03, voh=3.6, rup=300.0)
    else:
        d.nmos_out(q, node, ron=120.0, isat=0.008, voh=3.6, rup=1500.0)


def clock_stage(d, src, pin, rb, cb, rc, model="npnsw", cbe=None):
    """The Sinclair clock driver: src -> rb || cb -> base of an NPN,
    emitter grounded, collector to +5 V through rc and to the CPU's pin"""
    d.r(src, "tb", rb)
    d.c(src, cb, "tb")
    if cbe:
        d.c("tb", cbe)
    d.npn(pin, "tb", "0", model)
    d.r("vcc", pin, rc)


@scenario("zx81_clock", "ZX81", "clock stage TR2 into the CLK pad",
          """The ULA's phi-bar drives TR2 (ZTX313) through R6 2k2 with C7 47 pF across it; the collector, pulled to
          +5 V by R5 330 ohm, is the CPU's clock at 3.25 MHz. Into the chip's CLK pad and 15 pF of track: the level
          the pin reaches, its edges, and whether the core's clock switches once per edge.""",
          "Sinclair drawing SRC 049 (TR2, R5, R6, C7); the ULA's output is a model, weak and strong")
def zx81_clock(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    T = 1000 / 3.25
    for strong in (0, 1):
        d = Deck(ctx, corner, f"zx81_clock_{strong}")
        ev = [(20 + i * T / 2, i % 2) for i in range(8)]         # phi-bar: low first, so the pin starts high
        d.drive("q", 1, [(t, 1 - v) for t, v in ev], tr=4)
        ula_out(d, "q", "phib", strong)
        clock_stage(d, "phib", "clk", 2200, 47, 330)
        d.c("clk", 15)
        d.in_pad(IN_S, "clk", "y")
        tend = 20 + 4 * T
        w = d.run(["phib", "clk", "y"], tend)
        k = "strong" if strong else "weak"
        mn, mx = bench.extremes(w, "clk", 20 + T, tend)
        figs[f"CLK pin low / high, V ({k} ULA)"] = f"{mn:.2f} / {mx:.2f}"
        r0 = bench.crossing(w, "clk", 0.1 * d.vio, True, 20 + T)
        figs[f"CLK rise 10-90 %, ns ({k} ULA)"] = round(bench.crossing(w, "clk", 0.9 * d.vio, True, r0) - r0, 1)
        half = d.vdd / 2
        watched.append(watch(w, "y", 20 + T, tend, 6, f"core clock over three periods ({k} ULA)", half - 0.5, half + 0.5))
        view(views, f"{k} ULA", w, 20 + T, 20 + 2.6 * T, {"ULA output": "phib", "CLK pin": "clk", "core clock": "y"})
        if strong:
            waves["ZX81 clock at the CLK pin"] = bench.sample(w, ["phib", "clk", "y"], 20 + T, 20 + 2.6 * T)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "strong ULA"}


@scenario("zx81_halt_nmi_wait", "ZX81", "HALT through TR1 onto the NMI and WAIT pins",
          """SLOW mode. HALT reaches TR1's base through R1 10k with C1 47 pF across it; TR1's emitter is on the NMI
          line that the ULA drives, its collector is WAIT with R17 1k to +5 V. The CPU waits in HALT, the ULA pulls
          NMI low, the CPU leaves HALT: HALT rises while NMI is low, and C1 passes the edge's current through the
          base into the NMI line. Later the ULA lets NMI go high and the CPU halts again. Watched: the NMI pad's
          core side, which must fall once and rise once (a second fall is a second NMI), and WAIT's. The chip's HALT
          pad against the NMOS reference driver, with the ULA's NMI output weak and strong.""",
          "Sinclair drawing SRC 049 (TR1 ZTX313, R1, C1, R17); the ULA's NMI output is a model",
          expect="double",
          reading="""The chip's HALT edge puts its charge through C1 and TR1's base into the NMI line within a few
          nanoseconds, where the reference driver takes tens: the line is lifted to the figure given while the ULA
          holds it low, and with the weak ULA model (and with the strong one at the fast corner) the NMI pad's core
          side goes high and low again: a second falling edge on NMI. The weak model is the floor: the board itself
          asks the ULA to sink 5.4 mA here through R17 and R1. The second edge does nothing in this chip, for two
          reasons that nmi_window.py checks on the RTL: the lift is over within tens of nanoseconds
          of the clock edge that raised HALT, so neither of the core's samplers sees NMI high, and a fall with no
          high seen before it is no new edge; and for the first ten T-states after HALT
          rises (the NMI response) the core holds its NMI latch clear, as the NMOS Z80 does. Of the fixes tried,
          only the diode and 1 kΩ in HALT removes the second edge at every corner: the lift is then 1.0 to
          1.4 V, and HALT rests at 3.1 to 4.1 V. 150 Ω in series lowers the lift to 1.5 to 2.3 V, which is not
          enough alone, nor is a Schmitt pad on NMI; the two together are enough at the slow corner only. With
          the strong ULA model any one of the three is enough.""")
def zx81_halt_nmi_wait(ctx, corner, arr):
    figs, watched, waves, views, found = {}, [], {}, {}, {0: {}, 1: {}}
    cases = [("chip", f, u) for f in fix_sets("schmitt", "series", "diode") for u in (0, 1)] + [("nmos", (), 0), ("nmos", (), 1)]

    def one(case):
        cpu, fix, strong = case
        d = Deck(ctx, corner, f"zx81_halt_{cpu}_{strong}" + "".join("_" + f for f in fix), fix)
        # NMI low at 60, HALT rises at 200 (+ the pad), NMI high at 520, HALT falls at 640
        d.drive("qn", 1, [(60, 0), (520, 1)], tr=5)
        ula_out(d, "qn", "nmi", strong)
        if cpu == "chip":
            d.pin(arr, "HALT", "halt", 0, [(200, "fall", 1), (640, "fall", 0)])
        else:
            d.drive("qh", 0, [(210, 1), (650, 0)], tr=3)
            nmos_z80(d, "qh", "halt")
        d.c("halt", 15)                                   # ULA pin, edge connector, track
        d.r("halt", "tb", 10000)
        d.c("halt", 47, "tb")
        d.npn("wait", "tb", "nmi")
        d.r("vcc", "wait", 1000)
        d.c("wait", 12)
        d.c("nmi", 15)
        d.in_pad(IN_C, "nmi", "ynmi")
        d.in_pad(IN_C, "wait", "ywait")
        return d, d.run(["halt", "nmi", "wait", "ynmi", "ywait", "tb"], 760, tmax=0.1)

    for (cpu, fix, strong), (d, w) in zip(cases, together(one, cases)):
        k = f"{'chip' if cpu == 'chip' else 'NMOS reference'}, {'strong' if strong else 'weak'} ULA"
        label = f"{who(cpu, fix)}, {'strong' if strong else 'weak'} ULA"
        view(views, label, w, 195, 290, {"HALT": "halt", "NMI": "nmi", "WAIT": "wait", "NMI pad, core side": "ynmi"})
        half = d.vdd / 2
        seen = [watch(w, "ynmi", 30, 759, 2, f"NMI pad's core side ({k})", half - 0.5, half + 0.5),
                watch(w, "ywait", 30, 759, 2, f"WAIT pad's core side ({k})", half - 0.5, half + 0.5)]
        judge(views, label, *seen)
        if cpu == "chip":
            found[strong][fix] = views[label]["verdict"]
        if fix:
            continue
        figs[f"NMI line lifted to, V, as HALT rises ({k})"] = bench.extremes(w, "nmi", 190, 400)[1]
        figs[f"NMI line 300 ns later, V, TR1 on ({k})"] = bench.at(w, "nmi", 510)
        if cpu == "chip":
            sw = bench.switches(w, "ynmi", 190, 400, half - 0.5, half + 0.5)
            figs[f"NMI pad's core side high for, ns ({k})"] = round(sw[1] - sw[0], 1) if len(sw) > 1 else 0
            watched += seen
            if not strong:
                waves["HALT rising with NMI low, weak ULA"] = bench.sample(w, ["halt", "nmi", "wait"], 195, 280)
    for strong in (0, 1):
        cured(figs, f" ({'strong' if strong else 'weak'} ULA)", found[strong])
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "this chip, weak ULA"}


# ============================================================ ZX Spectrum
# The 16K/48K board by issue, the 128K and Amstrad's +2A. A circuit
# that is the same on several of them, part for part, is one scenario on
# all of those; what an issue has of its own is a scenario of its own.
# Two boards have no entry of their own, since nothing on the CPU's pins is theirs alone but a clean clock buffer:
# issue 6A is issue 3 with the 128K's upper RAM, the grey +2 a 128K with a 74HCU04 in the clock.
I2, I3 = "ZX Spectrum Issue 2", "ZX Spectrum Issue 3"
S128, P2A = "ZX Spectrum 128K", "ZX Spectrum +2A"


@scenario("spectrum_clock", (I3, I2), "clock stage TR3 into the CLK pad, with the clock held",
          """The ULA's phi-CPU-bar (R73 1k to +5 V) drives TR3 (ZTX313) through R24 1k with C67 100 pF across it;
          the collector, R25 180 ohm to +5 V, is the CPU's clock at 3.5 MHz. Issue 3 and 3B; issue 2 once it has
          its "mandatory modification" (as built: spectrum2_clock). Two periods,
          then the ULA holds the clock high for a contended access (three periods), then two more. Into the
          chip's CLK pad and 15 pF: levels, edges, and one switch of the core's clock per edge.""",
          "Sinclair service manual drawings, issues 2 (the modification's box), 3 and 3B (TR3, R24, R25, R73, "
          "C67); the ULA's output is a model")
def spectrum_clock(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    T = 1000 / 3.5
    for strong in (0, 1):
        d = Deck(ctx, corner, f"spectrum_clock_{strong}")
        ev, t = [], 20.0
        for i in range(8):                # CPU clock: low T/2, high T/2; the 3rd high lasts 3 T more
            ev += [(t, 0), (t + T / 2, 1)]
            t += T + (3 * T if i == 2 else 0)
        d.drive("q", 0, [(x, 1 - v) for x, v in ev], tr=4)        # phi-bar is the inverse
        ula_out(d, "q", "phib", strong)
        d.r("vcc", "phib", 1000)
        clock_stage(d, "phib", "clk", 1000, 100, 180)
        d.c("clk", 15)
        d.in_pad(IN_S, "clk", "y")
        tend = 20 + 9.5 * T
        w = d.run(["phib", "clk", "y"], tend)
        k = "strong" if strong else "weak"
        mn, mx = bench.extremes(w, "clk", 20 + T, tend)
        figs[f"CLK pin low / high, V ({k} ULA)"] = f"{mn:.2f} / {mx:.2f}"
        r0 = bench.crossing(w, "clk", 0.1 * d.vio, True, 20 + T)
        figs[f"CLK rise 10-90 %, ns ({k} ULA)"] = round(bench.crossing(w, "clk", 0.9 * d.vio, True, r0) - r0, 1)
        half = d.vdd / 2
        watched.append(watch(w, "y", 20 + T * 0.75, tend, 11, f"core clock, six periods and a hold ({k} ULA)",
                             half - 0.5, half + 0.5))
        view(views, f"{k} ULA", w, 20 + T, 20 + 3.2 * T, {"ULA output": "phib", "CLK pin": "clk", "core clock": "y"})
        if strong:
            waves["Spectrum clock at the CLK pin"] = bench.sample(w, ["phib", "clk", "y"], 20 + T, 20 + 3.2 * T)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "strong ULA"}


@scenario("spectrum_data_bus", (I3, I2, S128), "data bus behind R1-R8: the end of a write, and a write against the video RAM",
          """The CPU's side of a data line carries the ROM, eight upper RAMs, the edge connector (60 pF taken) and an
          8k2 pull-up; R1-R8, 470 ohm, lead to the ULA and the lower RAM (40 pF). First the end of a write: the
          pad lets go as its image changes (chip_data_release) on this bus, low and high. Then the CPU writes a 1
          while a 4116 on the far side drives a 0 for the ULA: the level the ULA reads, the chip against the NMOS
          reference.""",
          "Sinclair service manual drawings, issues 2, 3 and 3B, and the 128K's (R1-R8 470R, R9-R16 8k2); "
          "capacitances estimated; the 4116's output from its datasheet's 4.2 mA at 0.4 V (the 128K has 4164s "
          "there)")
def spectrum_data_bus(ctx, corner, arr):
    skew, pad = arr.skew(corner, DATA, "off")
    figs, watched, waves, views = {}, [], {}, {}
    for up in (0, 1):
        d = Deck(ctx, corner, f"spectrum_data_end_{up}")
        t1 = 40.0
        d.core("a", 1 - up, [(t1, up)])
        d.core("oe", 1, [(t1 + skew, 0)])
        d.bi_t("dcpu", "a", "oe")
        d.c("dcpu", 60)
        d.r("vcc", "dcpu", 8200)
        d.r("dcpu", "dula", 470)
        d.c("dula", 40)
        w = d.run(["dcpu", "dula"], t1 + 120)
        rest = d.vio * (1 - up)
        mn, mx = bench.extremes(w, "dcpu", t1, t1 + 30)
        figs[f"CPU side pushed {'up' if up else 'down'} by, V, as the write ends"] = round(mx - rest if up else rest - mn, 2)
        watched.append(watch(w, "dcpu", t1 - 2, t1 + 30, 0, f"data line, CPU side, written {'low' if up else 'high'}"))
        watched.append(watch(w, "dula", t1 - 2, t1 + 30, 0, f"data line, ULA side, written {'low' if up else 'high'}"))
        waves.setdefault("end of a write on the Spectrum's data bus", {})[f"CPU side, was {'low' if up else 'high'}"] = \
            bench.sample(w, ["dcpu"], t1 - 2, t1 + 40)["dcpu"]
        view(views, f"a write ends, line {'low' if up else 'high'}", w, t1 - 2, t1 + 40, {"CPU side": "dcpu", "ULA side": "dula"})
    for cpu in ("chip", "nmos"):
        d = Deck(ctx, corner, f"spectrum_data_fight_{cpu}")
        if cpu == "chip":
            d.core("a", 1, [])
            d.bi_t("dcpu", "a", "hi")
        else:
            d.add("V_q q 0 1")
            nmos_z80(d, "q", "dcpu")
        d.c("dcpu", 60)
        d.r("vcc", "dcpu", 8200)
        d.r("dcpu", "dula", 470)
        d.c("dula", 40)
        d.add("V_qr qr 0 0")
        d.nmos_out("qr", "dula", ron=95.0, isat=0.015)          # a 4116 output holding a 0
        w = d.run(["dcpu", "dula"], 60)
        figs[f"ULA side reads a RAM 0 at, V, CPU writing 1 ({'chip' if cpu == 'chip' else 'NMOS reference'})"] = bench.at(w, "dula", 59)
        view(views, f"{'this chip' if cpu == 'chip' else 'NMOS Z80'} writes 1, RAM drives 0", w, 20, 59, {"CPU side": "dcpu", "ULA side": "dula"})
        if cpu == "chip":
            figs["current through R, mA (chip)"] = round((bench.at(w, "dcpu", 59) - bench.at(w, "dula", 59)) / 0.47, 1)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views}


@scenario("spectrum_upper_ram", (I3, I2), "upper RAM's RAS, address select and CAS through an opcode fetch",
          """The upper 32K gets all its strobes from the CPU's pins: RAS is MREQ through IC23 (74LS32); the address
          multiplexers' select is IC23's OR of MREQ delayed by R71 / C63 (220 ohm, 47 pF) and IC24's NAND of A15
          with the NAND of WR and RD; CAS is IC23's OR of RAS and the select delayed by R70 / C64 (220 ohm,
          100 pF). An opcode fetch from the upper RAM at 3.5 MHz and its refresh with A15 low: A15 rises, MREQ and
          RD fall on one clock edge, MREQ and RD rise as A15 falls on another, then MREQ's refresh pulse. RAS must
          fall and rise twice, the select and CAS once; and the select must leave the row address on the RAMs
          long enough after RAS.""",
          "Sinclair service manual drawings, issues 2 and 3, and Fig. 1.2 (IC23 74LS32, IC24 74LS00, R70, R71, C63, "
          "C64 100 pF; IC15-IC22 4532 / 3732). The issue 2 drawing has RAS and CAS crossed at the RAMs, taken as a "
          "slip of the pen; C64 is overstruck on the 3B drawing and 180 pF from issue 4. Gate delays 10 ns; "
          "capacitances of the RAS and CAS lines are assumptions")
def spectrum_upper_ram(ctx, corner, arr):
    d = Deck(ctx, corner, "spectrum_upper_ram")
    T, t0 = 1000 / 3.5, 30.0
    f1, r3, f3, f4, r1 = t0 + T / 2, t0 + 2 * T, t0 + 2.5 * T, t0 + 3.5 * T, t0 + 4 * T
    d.pin(arr, "A15", "a15", 0, [(t0, "rise", 1), (r3, "rise", 0), (r1, "rise", 1)])
    d.pin(arr, "MREQ", "mreq", 1, [(f1, "fall", 0), (r3, "rise", 1), (f3, "fall", 0), (f4, "fall", 1)])
    d.pin(arr, "RD", "rd", 1, [(f1, "fall", 0), (r3, "rise", 1)])
    for n, c in (("a15", 30), ("mreq", 30), ("rd", 30)):
        d.c(n, c)
    d.gate("ras", "hi(v(mreq))", ["mreq", "mreq"], tpd=10)
    d.c("ras", 40)
    d.r("ras", "dm", 220)
    d.c("dm", 47)
    d.gate("p6", "1-hi(v(rd))", ["rd"], tpd=10)               # NAND of RD and the buffered WR, which is high
    d.gate("p8", "1-hi(v(p6))*hi(v(a15))", ["p6", "a15"], tpd=10)
    d.gate("sel", OR2.format("dm", "p8"), ["dm", "p8"], tpd=10)
    d.c("sel", 10)
    d.r("sel", "ds", 220)
    d.c("ds", 100)
    d.gate("cas", OR2.format("ras", "ds"), ["ras", "ds"], tpd=10)
    d.c("cas", 40)
    tend = r1 + 60
    w = d.run(["a15", "mreq", "rd", "ras", "sel", "cas"], tend, tmax=0.1)
    ras, sel = bench.crossing(w, "ras", 1.3, False, f1), bench.crossing(w, "sel", 1.3, False, f1)
    cas = bench.crossing(w, "cas", 1.3, False, f1)
    figs = {"select falls after RAS (the row address stays that long, and the multiplexers' delay), ns": round(sel - ras, 1),
            "CAS falls after the select, ns": round(cas - sel, 1),
            "CAS through the refresh, lowest, V": bench.extremes(w, "cas", r3 + 60, tend)[0]}
    views = {}
    view(views, "the fetch starts", w, f1, f1 + 90, {"MREQ": "mreq", "RD": "rd", "RAS": "ras", "select": "sel", "CAS": "cas"})
    view(views, "the fetch ends", w, r3, r3 + 90, {"MREQ": "mreq", "A15": "a15", "RAS": "ras", "select": "sel", "CAS": "cas"})
    return {"figures": figs, "views": views,
            "watch": [watch(w, "ras", t0 - 5, tend, 4, "RAS"), watch(w, "sel", t0 - 5, tend, 2, "address select"),
                      watch(w, "cas", t0 - 5, tend, 2, "CAS")],
            "waves": {"the fetch's start: MREQ and RD fall together": bench.sample(w, ["mreq", "rd", "ras", "sel", "cas"], f1, f1 + 90),
                      "its end: MREQ and RD rise as A15 falls": bench.sample(w, ["mreq", "a15", "ras", "sel", "cas"], r3, r3 + 90)}}


# NMI is the one input the chip takes by its edge, in a flip-flop clocked by
# the pad itself (z80_top's nmi_hold): a second falling edge of any width is
# a second NMI once a sampler has seen the pad high in between.
NMI_STEP, NMI_N = 4.0, 16


def nmi_release(ctx, corner, arr, tag, cell, rup, cc, vth=1.5, fix=()):
    """NMI_N copies of an NMI line, each let go NMI_STEP ns after the last so
    that they cross the pad's threshold (`vth`, roughly) from 16 ns before to
    44 ns after the CLK edge that takes the chip's MREQ low: `rup` ohm to
    +5 V, 15 pF, `cc` pF to the MREQ pin (to a copy of it, so that the sixteen
    do not load the pin). Per line: when the pad's core side first rises,
    whether it falls again and for how long, and whether the chip's
    falling-edge sampler saw it high in between (a second NMI)."""
    d = Deck(ctx, corner, f"nmi_release_{tag}", fix)
    tau = rup * (15 + cc + 3) * 1e-3
    cross = -tau * math.log(1 - vth / d.vcc)
    te = round(cross + 30)                                   # the CLK pin's falling edge that takes MREQ low
    d.pin(arr, "MREQ", "mreq", 1, [(te, "fall", 0)])
    d.c("mreq", 30 + cc)
    d.add("E_mq mq 0 mreq 0 1")
    first = te - cross - 16
    for i in range(NMI_N):
        d.drive(f"q{i}", 0, [(first + i * NMI_STEP, 1)], tr=2)
        d.oc_out(f"q{i}", f"nmi{i}")                         # 4 pF of the 15
        d.r("vcc", f"nmi{i}", rup)
        d.c(f"nmi{i}", 11)
        d.c(f"nmi{i}", cc, "mq")
        d.in_pad(cell, f"nmi{i}", f"y{i}")
    tend = te + 130
    w = d.run(["mreq"] + [f"nmi{i}" for i in range(NMI_N)] + [f"y{i}" for i in range(NMI_N)], tend, tmax=0.1)
    half, seen = d.vdd / 2, te + arr.nmi_sample(corner)
    rows = []
    for i in range(NMI_N):
        sw = bench.switches(w, f"y{i}", 0, tend, half - 0.5, half + 0.5)
        again = len(sw) >= 3
        rows.append({"i": i, "sw": [round(x - te, 1) for x in sw], "again": again,
                     "low": round(sw[2] - sw[1], 1) if again else 0.0,
                     "second": again and sw[0] < seen < sw[1]})
    _, v = bench.window(w, "nmi0", te, te + 60)              # the line that crossed first: how far MREQ takes it down
    top, dip = v[0], 0.0
    for y in v:
        top = max(top, y)
        dip = max(dip, top - y)
    return w, te, rows, round(dip, 2)


# The NMOS Z80's NMI input as the die has it (the Visual 6502 project's netlist of a Zilog Z80, by the node
# numbers perfectz80 uses): two inverters (52, 60), a stage that passes a low only once it has lasted two more
# inverters (1054, 1048, 1056 -> 59), and two cross-coupled latches: 58 / 1043, armed once NMI has been high
# since the last NMI was accepted, and 56 / 68, set by 59 when armed -- the NMI taken, with no clock in it.
# The netlist has no device sizes. Taken: a depletion-load process of the time (enhancement 0.8 V, depletion
# -3 V, 25 uA/V2, 70 nm oxide), the first inverter's ratio for a TTL threshold (1.4 V), 0.1 pF of wiring on
# every node. So built it takes a clean falling edge after 45 ns and catches a low pulse from 30 ns up; the
# datasheet promises 80 ns (TwNMI).
ZNMI = """
.model zne nmos level=1 vto=0.8 kp=25u gamma=0.4 phi=0.6 lambda=0.02 tox=70n cgso=0.3n cgdo=0.3n
.model znd nmos level=1 vto=-3.0 kp=25u gamma=0.4 phi=0.6 lambda=0.02 tox=70n cgso=0.3n cgdo=0.3n
.subckt znmi nmi acc vcc n59 n56
M1 n52 nmi 0 0 zne w=80u l=5u temp=25
ML1 vcc n52 n52 0 znd w=5u l=6.25u temp=25
M2 n60 n52 0 0 zne w=40u l=5u temp=25
ML2 vcc n60 n60 0 znd w=5u l=5u temp=25
M3 n1054 n60 0 0 zne w=10u l=5u temp=25
ML3 vcc n1054 n1054 0 znd w=5u l=10u temp=25
M4 n1048 n1054 0 0 zne w=10u l=5u temp=25
ML4 vcc n1048 n1048 0 znd w=5u l=10u temp=25
M5a n1056 n60 0 0 zne w=10u l=5u temp=25
M5b n1056 n1048 0 0 zne w=10u l=5u temp=25
ML5 vcc n1056 n1056 0 znd w=5u l=10u temp=25
M6u vcc n1056 n59 0 zne w=20u l=5u temp=25
M6a n59 n60 0 0 zne w=20u l=5u temp=25
M6b n59 n1048 0 0 zne w=20u l=5u temp=25
ML7 vcc n58 n58 0 znd w=5u l=10u temp=25
M7a n58 acc 0 0 zne w=10u l=5u temp=25
M7b n58 n1043 x2767 0 zne w=20u l=5u temp=25
M7c x2767 n59 0 0 zne w=20u l=5u temp=25
ML8 vcc n1043 n1043 0 znd w=5u l=10u temp=25
M8 n1043 n58 0 0 zne w=10u l=5u temp=25
ML9 vcc n56 n56 0 znd w=5u l=10u temp=25
M9a n56 acc 0 0 zne w=10u l=5u temp=25
M9b n56 n68 0 0 zne w=10u l=5u temp=25
M9c n56 n59 x2779 0 zne w=20u l=5u temp=25
M9d x2779 n1043 0 0 zne w=20u l=5u temp=25
ML10 vcc n68 n68 0 znd w=5u l=10u temp=25
M10a n68 n56 0 0 zne w=10u l=5u temp=25
M10b n68 n59 x2773 0 zne w=20u l=5u temp=25
M10c x2773 n58 0 0 zne w=20u l=5u temp=25
C52 n52 0 0.1p
C60 n60 0 0.1p
C1054 n1054 0 0.1p
C1048 n1048 0 0.1p
C1056 n1056 0 0.1p
C59 n59 0 0.1p
C58 n58 0 0.1p
C1043 n1043 0 0.1p
C56 n56 0 0.1p
C68 n68 0 0.1p
.ends
"""


def nmi_release_nmos(ctx, corner, tag, rup, cc, vth=1.4):
    """nmi_release with an NMOS Z80 in the chip's place: its MREQ pin is the reference driver, its NMI input
    ZNMI. The last NMI has been accepted (`acc`) with the line still low, as after a press. Per line: whether
    the input, having seen the line high, takes an NMI again."""
    d = Deck(ctx, corner, f"nmi_release_nmos_{tag}")
    d.add(ZNMI, f"V_acc acc 0 PWL(0 {d.vcc} 5n {d.vcc} 7n 0)")
    tau = rup * (15 + cc + 3) * 1e-3
    cross = -tau * math.log(1 - vth / d.vcc)
    te = round(cross + 62)                                   # the NMOS Z80's MREQ starts down
    d.drive("qm", 1, [(te, 0)], tr=3)
    nmos_z80(d, "qm", "mreq")
    d.c("mreq", 25 + cc)
    d.add("E_mq mq 0 mreq 0 1")
    first = te - cross - 48                                  # the lines pass 1.4 V from 48 ns before MREQ moves to 12 ns after:
    for i in range(NMI_N):                                   # this input needs longer to have seen the line high
        d.drive(f"q{i}", 0, [(first + i * NMI_STEP, 1)], tr=2)
        d.oc_out(f"q{i}", f"nmi{i}")
        d.r("vcc", f"nmi{i}", rup)
        d.c(f"nmi{i}", 11)
        d.c(f"nmi{i}", cc, "mq")
        d.add(f"X{d.uid()} nmi{i} acc vcc s{i} p{i} znmi")
    tend = te + 160
    w = d.run(["mreq"] + [f"{n}{i}" for n in ("nmi", "s", "p") for i in range(NMI_N)], tend, tmax=0.1)
    rows = []
    for i in range(NMI_N):
        sw = bench.switches(w, f"s{i}", 10, tend, 1.0, 2.0)  # the input's own picture of NMI: falls as the line rises
        up = bench.crossing(w, f"p{i}", d.vcc / 2, True, 10)
        rows.append({"i": i, "sw": [round(x - te, 1) for x in sw], "again": len(sw) >= 2, "second": up is not None,
                     "low": round(sw[2] - sw[1], 1) if len(sw) >= 3 else 0.0})
    _, v = bench.window(w, "nmi0", te, te + 60)
    top, dip = v[0], 0.0
    for y in v:
        top = max(top, y)
        dip = max(dip, top - y)
    return w, te, rows, round(dip, 2), mreq_fall(w, te)


def mreq_fall(w, te):
    """how MREQ falls from te on: "<V> V in <ns> ns", the time from 90 to 10 % of that swing"""
    v0, v1 = bench.at(w, "mreq", te - 1), bench.at(w, "mreq", te + 100)
    a, b = (bench.crossing(w, "mreq", v1 + x * (v0 - v1), False, te - 1) for x in (0.9, 0.1))
    return f"{v0 - v1:.1f} V in {b - a:.1f} ns" if a and b else "-"


def nmi_figures(figs, k, rows, dip):
    again, second = [r for r in rows if r["again"]], [r for r in rows if r["second"]]
    figs[f"NMI line taken down by, V ({k})"] = dip
    figs[f"release timings that give the pad's core side a second falling edge, ns wide ({k})"] = len(again) * NMI_STEP
    figs[f"of those seen high first, a second NMI, ns wide ({k})"] = len(second) * NMI_STEP
    figs[f"core side low for, ns ({k})"] = f"{min(r['low'] for r in again)} to {max(r['low'] for r in again)}" if again else "-"
    return second, again


def nmi_view(views, label, w, te, rows):
    """the release timing in the middle of those that give a second NMI, or a second edge, or of all"""
    pick = [r for r in rows if r["second"]] or [r for r in rows if r["again"]] or [rows[8]]
    i = pick[len(pick) // 2]["i"]
    view(views, label, w, te - 40, te + 80, {"MREQ": "mreq", "NMI line": f"nmi{i}", "NMI pad, core side": f"y{i}"})


def nmi_watch(what, rows):
    """One NMI release should give the chip no NMI: watched over all release timings"""
    second = [r for r in rows if r["second"]]
    return {"what": what, "expect": 0, "switched_at": second[0]["sw"] if second else [],
            "min_V": 0.0, "max_V": 0.0, "verdict": "double" if second else "clean"}


@scenario("spectrum_nmi_release", (I3, I2, S128, P2A), "NMI let go on its 10k pull-up while MREQ falls beside it",
          """NMI on a Spectrum is R28, 10k to +5 V, the CPU pin and the edge connector: whatever pulls it low (a
          snapshot button, an interface's open collector) lets it rise on that resistor, about 20 mV a nanosecond
          through the pad's threshold. If the chip's MREQ pin falls just then, capacitance between the two tracks
          takes the line back down. Sixteen copies of the line (15 pF), let go 4 ns apart around that MREQ edge,
          with 1, 2 and 4 pF to MREQ (and 8 pF, to find where an NMOS Z80 gives in): does the NMI pad's core side
          fall a second time, and has the chip's falling-edge sampler seen it high first (OpenSTA: when that
          sampler takes the pad)? That is a second NMI from one press. Then the same board with an NMOS Z80 in
          the chip's place: its MREQ pin the reference driver, its NMI input the die's own circuit.""",
          "Sinclair and Amstrad service manual drawings: NMI is 10k to +5 V, the CPU pin and the edge connector on every "
          "one of these boards (R28; R1 on the +2A); the coupling "
          "capacitance is not on any drawing: 1 to 4 pF is a guess at two tracks that run from the CPU to the edge "
          "connector (pins 17 and 19, HALT between them). The NMOS Z80's NMI input is the die's switch-level netlist "
          "(the one perfectz80 simulates): two inverters, a stage that passes a low only once it has lasted, and "
          "two latches that take NMI by its edge, without a clock. That netlist has no device sizes: a "
          "depletion-load process of the time is assumed, with a 1.4 V threshold; so built it takes a clean edge "
          "after 45 ns and catches a low pulse from 30 ns (the datasheet promises 80 ns)",
          expect="double",
          reading="""Found by a ChatGPT review of this chip and reproduced here. The chip takes NMI as the NMOS
          Z80 does, in a flip-flop clocked by the pin, so a dip of a few nanoseconds counts once a sampler has seen
          the pin high (nmi_window.py); and its input pad has no hysteresis. The line rises 20 mV a nanosecond and
          MREQ's edge takes it down by 0.04 to 0.17 V with 1 pF between them, 0.2 to 0.4 V with 2 pF and 0.6 to
          0.9 V with 4 pF. With 1 pF no release timing gives a second NMI. With 2 pF a window of 8 to 12 ns of
          release timing does at the typical and fast corners, none at the slow one; with 4 pF one of 24 ns or
          more at every corner. MREQ falls every 600 ns or so while a program runs, so that is one or two
          releases in a hundred at 2 pF, if nothing else falls beside NMI. The coupling is a guess: the tracks
          have not been measured. With 8 pF, twice the guess, the window is 24 to 36 ns. An NMOS Z80 on the
          same board is less exposed, as far as it can be modelled: its MREQ pin swings 3.3 to 4.3 V in about
          10 ns and takes the line down half as far (0.2 V with 2 pF), and its input wants a low to last before
          it passes it on. It takes no second NMI with 1 or 2 pF at any corner, with 4 pF in one 4 ns step of
          release timing at the typical corner only, and with 8 pF over 40 ns: it gives in at about twice the
          coupling. Its device sizes are assumed, so that factor is an indication, not a measurement. Only a
          board that lets NMI rise on the pull-up is exposed (a button, an open collector); a totem-pole output
          is not. Of the fixes tried, at the 2 pF guess a Schmitt pad on NMI or a 2.2 kΩ pull-up in R28's
          place each removes it at every corner; 150 Ω in series with MREQ does at the typical and slow corners
          and not at the fast one; the diode and 1 kΩ does nothing here, since MREQ still falls through the
          diode at the pad's full speed. With 4 pF the pull-up alone still does, and the Schmitt pad needs both
          adapter parts beside it; with 8 pF it takes the pull-up and any two of the other three.""")
def spectrum_nmi_release(ctx, corner, arr):
    figs, watched, waves, views, found = {}, [], {}, {}, {}
    cs = (1, 2, 4, 8)
    cases = [(f, cc) for f in fix_sets("schmitt", "series", "diode", "pullup") for cc in cs]

    def one(case):
        fix, cc = case
        sch = "schmitt" in fix
        return nmi_release(ctx, corner, arr, "_".join(("c",) + (fix or ("10k",)) + (str(cc),)), IN_S if sch else IN_C,
                           2200 if "pullup" in fix else 10000, cc, 1.8 if sch else 1.5, fix)

    for (fix, cc), (w, te, rows, dip) in zip(cases, together(one, cases)):
        label = f"{who('chip', fix)}, {cc} pF"
        nmi_view(views, label, w, te, rows)
        judge(views, label, nmi_watch("", rows))
        found.setdefault(cc, {})[fix] = views[label]["verdict"]
        if fix:
            continue
        second, again = nmi_figures(figs, f"{cc} pF", rows, dip)
        if cc == 1:
            figs["MREQ pin falls by (this chip)"] = mreq_fall(w, te)
        if cc >= 2:
            watched.append(nmi_watch(f"NMIs from one release, {cc} pF to MREQ", rows))
        if cc == 2:
            pick = second or again or [rows[6]]
            i = pick[len(pick) // 2]["i"]
            waves["NMI let go as MREQ falls, 2 pF between them"] = bench.sample(w, ["mreq", f"nmi{i}", f"y{i}"], te - 40, te + 80)
    # the same board with an NMOS Z80: not this chip, not watched
    for cc, (w, te, rows, dip, fall) in zip(cs, together(lambda cc: nmi_release_nmos(ctx, corner, f"10k_{cc}", 10000, cc), cs)):
        k = f"NMOS Z80, {cc} pF"
        taken = [r for r in rows if r["second"]]
        figs[f"NMI line taken down by, V ({k})"] = dip
        figs[f"release timings at which it takes an NMI again, ns wide ({k})"] = \
            f"{len(taken) * NMI_STEP:g} or more" if rows[0]["second"] else len(taken) * NMI_STEP
        if cc == 1:
            figs["MREQ pin falls by (NMOS Z80)"] = fall
        pick = taken or [r for r in rows if len(r["sw"]) >= 3] or [rows[8]]
        i = pick[len(pick) // 2]["i"]
        view(views, k, w, te - 40, te + 120, {"MREQ": "mreq", "NMI line": f"nmi{i}", "NMOS Z80: NMI inside": f"s{i}",
                                              "NMOS Z80: NMI taken": f"p{i}"})
        judge(views, k, "double" if taken else "clean")
    for cc in cs:
        cured(figs, f" ({cc} pF)", found[cc])
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "this chip, 2 pF"}


def clock_run(d, k, T, figs, watched, views, src, edges=13):
    """a clock stage's deck, built up to the CLK pin: the pad, the run, the figures every clock scenario gives"""
    d.c("clk", 15)
    d.in_pad(IN_S, "clk", "y")
    tend = 20 + 9.5 * T
    w = d.run([src, "clk", "y"], tend)
    mn, mx = bench.extremes(w, "clk", 20 + T, tend)
    figs[f"CLK pin low / high, V ({k})"] = f"{mn:.2f} / {mx:.2f}"
    r0 = bench.crossing(w, "clk", 0.1 * d.vio, True, 20 + T)
    r1 = bench.crossing(w, "clk", 0.9 * d.vio, True, r0) if r0 else None
    figs[f"CLK rise 10-90 %, ns ({k})"] = round(r1 - r0, 1) if r1 else "-"
    half = d.vdd / 2
    sw = bench.switches(w, "y", 20 + T * 4.4, tend, half - 0.5, half + 0.5)      # after the hold: a low and a high time
    if len(sw) >= 3:
        figs[f"core clock low / high, ns of {T:.0f} ({k})"] = f"{sw[1] - sw[0]:.0f} / {sw[2] - sw[1]:.0f}"
    watched.append(watch(w, "y", 10, tend, edges, f"core clock, seven periods and a hold ({k})", half - 0.5, half + 0.5))
    view(views, k, w, 20 + T, 20 + 3.2 * T, {"ULA output": src, "CLK pin": "clk", "core clock": "y"})
    judge(views, k, watched[-1])
    return w


def held_clock(T):
    """the CPU clock's levels: low T/2, high T/2, eight times; the third high lasts 3 T more: [(ns, level)]"""
    ev, t = [], 20.0
    for i in range(8):
        ev += [(t, 0), (t + T / 2, 1)]
        t += T + (3 * T if i == 2 else 0)
    return ev


@scenario("spectrum2_clock", I2, "clock stage TR3 as issue 2 was built: a diode across R24",
          """Issue 2 before its "mandatory modification": the ULA's phi-CPU-bar reaches TR3's base through R24 3k3
          with D14 (1N4148) across it, anode at the ULA, and has no pull-up; R25 180 ohm is the collector's load
          as later. The diode turns TR3 on hard and only 3k3 turns it off: the clock's rising edge waits for the
          transistor to come out of saturation. Sinclair's manual calls it "this very unreliable circuit" and
          replaces it (spectrum_clock). The same clock with a hold as there, into the chip's CLK pad and 15 pF.""",
          "Sinclair service manual drawing, issue 2 (TR3, R24 3k3, D14, R25; no R73); the ULA's output is a model; the "
          "transistor is a 2N2369-class model with 12 ns of storage, not a characterised ZTX313")
def spectrum2_clock(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T = 1000 / 3.5
    for strong in (0, 1):
        d = Deck(ctx, corner, f"spectrum2_clock_{strong}")
        d.drive("q", 0, [(x, 1 - v) for x, v in held_clock(T)], tr=4)
        ula_out(d, "q", "phib", strong)
        d.r("phib", "tb", 3300)
        d.diode("phib", "tb")
        d.npn("clk", "tb", "0")
        d.r("vcc", "clk", 180)
        clock_run(d, "strong ULA" if strong else "weak ULA", T, figs, watched, views, "phib")
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "strong ULA"}


@scenario("spectrum2_rfsh_ras", I2, "RFSH tied to the lower RAM's RAS through R57",
          """On issues 1 and 2 the CPU's RFSH pin, with C54 470 pF on it, is joined by R57 330 ohm to the ULA's RAS
          output, which is the RAS of the eight 4116s (and, through R32, the select of their address
          multiplexers): each refresh cycle of the CPU pulls RAS low. Two outputs on one net. While RFSH is high
          and the ULA takes RAS low for the screen, the CPU's pin feeds current into the ULA's output: an NMOS
          Z80's high is a milliamp or two once C54 has emptied into the ULA, the chip's pad is the 5 V rail
          behind 90 ohm for as long as RAS is low. The ULA's RAS output is taken as a transistor to ground with
          a 3k3 pull-up that can sink 30 mA, or only 12 mA: a RAS pulse of 150 ns from the ULA with RFSH high,
          then RFSH low for a refresh. How low does RAS get in the ULA's pulse and how soon (the 4116 wants
          0.8 V), and what do RFSH's edges look like on 470 pF?""",
          "Sinclair service manual drawing, issue 2 (R57 330R, C54 470 pF on pin 28, R32 330R drawn and 100R listed); "
          "later issues have neither part. The ULA's RAS output is not published: that it is a pull-down with a "
          "weak pull-up is inferred from the manual's own modification for National RAMs (1k from RAS to +12 V, R57 "
          "removed); what it can sink is two guesses. 60 pF on the RAS net",
          expect="runt",
          reading="""With RFSH high the ULA's RAS output must sink what R57 brings. From the chip's pad that is 9 to
          13 mA for as long as RAS is low. From an NMOS Z80 it is mostly C54's charge: as much at first, 6 to
          8 mA left at the end of a 150 ns pulse and falling, since the pin's own pull-up gives under 1 mA. A
          ULA that can sink 30 mA holds RAS at 0.2 to 0.5 V with either. One that can sink only 12 mA gets RAS
          under 0.8 V after 60 to 110 ns with the NMOS reference; with the chip it does so only at the slow
          corner (4.5 V) and stays at 0.9 to 1.5 V at the other two. What a Ferranti 5C102 or 5C112 sinks
          there is not published, hence the verdict. RAS in the CPU's own refresh (0.7 to 0.9 V) is set by
          the 3k3 taken for the ULA's pull-up, not by the CPU. Issue 3 and later have neither R57 nor C54.
          On an adapter, a diode and 1 kΩ in RFSH (the pin then pulls high about as weakly as an NMOS pin)
          lets the 12 mA ULA take RAS to 0.3 to 0.55 V at every corner; 150 Ω in series is enough at the
          typical corner and not at the fast one (0.9 V).""")
def spectrum2_rfsh_ras(ctx, corner, arr):
    figs, watched, views, found = {}, [], {}, {0: {}, 1: {}}
    t1, t2, tf, tr = 40.0, 190.0, 330.0, 620.0          # the ULA's RAS falls, rises; the CLK edges that move RFSH
    cases = [("chip", f, u) for f in fix_sets("series", "diode") for u in (0, 1)] + [("nmos", (), 0), ("nmos", (), 1)]

    def one(case):
        cpu, fix, strong = case
        d = Deck(ctx, corner, f"spectrum2_rfsh_{cpu}_{strong}" + "".join("_" + f for f in fix), fix)
        if cpu == "chip":
            d.pin(arr, "RFSH", "rfsh", 1, [(tf, "rise", 0), (tr, "rise", 1)])
        else:
            d.drive("qr", 1, [(tf + 10, 0), (tr + 10, 1)], tr=3)
            nmos_z80(d, "qr", "rfsh")
        d.c("rfsh", 470 + 15)
        d.r("rfsh", "ras", 330)
        d.drive("qu", 1, [(t1, 0), (t2, 1)], tr=4)
        d.add(f"B{d.uid()} ras 0 I = (1-v(qu))*{0.03 if strong else 0.012}*tanh(v(ras)/{0.9 if strong else 0.36})",
              f"R{d.uid()} ras 0 10Meg")
        d.r("vcc", "ras", 3300)
        d.c("ras", 60)
        d.r("ras", "msel", 330)
        d.ls_in("msel", 2)
        return d, d.run(["rfsh", "ras"], tr + 200, tmax=0.1)

    for (cpu, fix, strong), (d, w) in zip(cases, together(one, cases)):
        k = f"{who(cpu, fix)}, ULA sinks {30 if strong else 12} mA"
        low = bench.at(w, "ras", t2 - 5)
        seen = [{"what": f"RAS at a low level by the end of the ULA's pulse ({k})", "expect": 0, "switched_at": [],
                 "min_V": bench.extremes(w, "ras", t1 + 40, t2 - 2)[0], "max_V": low,
                 "verdict": "clean" if low <= VIL else "runt"},
                watch(w, "rfsh", tf - 5, tr + 199, 2, f"RFSH pin on C54 ({k})")]
        view(views, k, w, 0, tr + 200, {"RFSH": "rfsh", "RAS": "ras"})
        judge(views, k, *seen)
        if cpu == "chip":
            found[strong][fix] = views[k]["verdict"]
        if fix:
            continue
        got = bench.crossing(w, "ras", VIL, False, t1)
        figs[f"RAS at the end of the ULA's pulse, RFSH high, V ({k})"] = low
        figs[f"RAS under 0.8 V after the ULA's edge, ns ({k})"] = round(got - t1, 1) if got and got < t2 else "never"
        figs[f"into the ULA's RAS output through R57, mA, 20 ns into the pulse / at its end ({k})"] = "{:.1f} / {:.1f}".format(
            *((bench.at(w, "rfsh", x) - bench.at(w, "ras", x)) / 0.33 for x in (t1 + 20, t2 - 5)))
        figs[f"RAS in the CPU's refresh, V ({k})"] = bench.at(w, "ras", tr - 5)
        if cpu == "chip":
            f0 = bench.crossing(w, "rfsh", 0.9 * d.vio, False, tf)
            f1 = bench.crossing(w, "rfsh", 0.1 * d.vio, False, tf)
            figs[f"RFSH pin falling 90-10 % on C54, ns ({k})"] = round(f1 - f0, 1) if f0 and f1 else "-"
            watched += seen
    for strong in (0, 1):
        cured(figs, f" (ULA sinks {30 if strong else 12} mA)", found[strong])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "this chip, ULA sinks 12 mA"}


@scenario("spectrum_iorq_gate", (I3, I2, S128), "IORQ to the ULA behind R27, with TR6 from A0",
          """The ULA must see IORQ only for even ports. The CPU's IORQ reaches it through R27 470 ohm, and TR6
          (ZTX313), base straight on A0 and collector on +5 V, holds the ULA's side up whenever A0 is high: two
          CPU pins on one net, and the IORQ pin sinking what TR6 delivers. An I/O cycle at an odd port (the
          ULA's IORQ must stay high) and at an even one (it must follow), the chip against the NMOS reference.
          Some issue 2 boards have, in TR6's place, 4k7 from +12 V on A0 and a diode from A0 to the ULA's side,
          with R27 680 ohm: then the +12 V rail feeds the A0 pin whenever it is high.""",
          "Sinclair service manual drawings: R27 and TR6 on issues 2 and 3 and the 128K; "
          "the box 'alternative to TR6' on the issue 2 drawing. 15 pF on the ULA's side. Issue 2 boards with "
          "the 5C102 ULA have a 74LS00 on A14, A15 and RFSH there instead: not simulated")
def spectrum_iorq_gate(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1, t2 = 40.0, 240.0
    # issue 2's diode with this chip only: what holds an NMOS pin under 4k7 to +12 V is not in the reference driver
    for cpu, diode, a0 in ((c, x, a) for c, x in (("chip", 0), ("nmos", 0), ("chip", 1)) for a in (1, 0)):
        tag = f"{cpu}_{'odd' if a0 else 'even'}_{'d' if diode else 't'}"
        k = f"{'this chip with issue 2 diode' if diode else 'this chip' if cpu == 'chip' else 'NMOS Z80'}, {'odd' if a0 else 'even'} port"
        d = Deck(ctx, corner, f"spectrum_iorq_{tag}")
        if cpu == "chip":
            d.pin(arr, "IORQ", "iorq", 1, [(t1, "rise", 0), (t2, "fall", 1)])
            d.core("a0c", a0, [])
            d.bi_t("a0", "a0c", "hi")
        else:
            d.drive("qi", 1, [(t1 + 10, 0), (t2 + 10, 1)], tr=3)
            nmos_z80(d, "qi", "iorq")
            d.add(f"V_qa qa 0 {a0}")
            nmos_z80(d, "qa", "a0")
        d.c("iorq", 30)
        d.c("a0", 50)
        d.r("iorq", "iorqula", 680 if diode else 470)
        d.c("iorqula", 15)
        if diode:
            d.add("V_p12 p12 0 12")
            d.r("p12", "a0", 4700)
            d.diode("a0", "iorqula")
        else:
            d.npn("vcc", "a0", "iorqula")
        w = d.run(["iorq", "a0", "iorqula"], t2 + 120, tmax=0.1)
        figs[f"IORQ at the ULA while the CPU's is low, V ({k})"] = bench.at(w, "iorqula", t2 - 5)
        figs[f"into the IORQ pin then, mA ({k})"] = round((bench.at(w, "iorqula", t2 - 5) - bench.at(w, "iorq", t2 - 5)) / (0.68 if diode else 0.47), 1)
        if diode:
            figs[f"A0 pin with IORQ high, V ({k})"] = bench.at(w, "a0", t1 - 5)
            figs[f"from the +12 V rail into the A0 pin then, mA ({k})"] = round((12 - bench.at(w, "a0", t1 - 5)) / 4.7, 1)
        seen = watch(w, "iorqula", t1 - 10, t2 + 119, 0 if a0 else 2, f"IORQ at the ULA, {k}")
        if cpu == "chip":
            watched.append(seen)
        view(views, k, w, t1 - 10, t2 + 110, {"IORQ": "iorq", "A0": "a0", "IORQ at the ULA": "iorqula"})
        judge(views, k, seen)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "this chip, odd port"}


@scenario("spectrum128_upper_ram", S128, "upper RAM's RAS and CAS from the ZX8401 through an opcode fetch",
          """One Mullard chip, the ZX8401, makes the strobes of the RAM above 8000h (it came with issue 5 of the
          48K board, in place of six 74LS). RAS is MREQ through two 74LS04 inverters. That RAS, through R88 1k
          with R89 8k2 to +5 V and C103 25 pF, is the chip's "delayed MREQ"; the chip also takes MREQ and RD
          straight from the CPU, A15 through the PAL and WR through two more inverters, and gives CAS onto
          180 pF (C105) and the eight RAMs. C103 is on the drawing; the 48K's parts list has it "not used" and
          a third party reports it not fitted on the 128K: both are run. The same opcode fetch and refresh as
          spectrum_upper_ram: RAS must fall and rise twice, CAS once, and CAS must come late enough after RAS
          for the row address.""",
          "Spectrum 128 schematic (IC27 ZX8401, IC28 74LS04, R88, R89, C103, C105), which is the 48K issue 6A's on "
          "these parts but for the PAL; the grey +2 has the same as R68, R69, C61, C80. What is inside the ZX8401 "
          "is J. L. Novellon's reconstruction from the issue 4 and 5 drawings, not Mullard's; its gates are taken "
          "as 10 ns each and its outputs as LS-TTL; without C103, 6 pF of pin and track; the PAL as 25 ns")
def spectrum128_upper_ram(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T, t0 = 1000 / 3.5, 30.0
    f1, r3, f3, f4, r1 = t0 + T / 2, t0 + 2 * T, t0 + 2.5 * T, t0 + 3.5 * T, t0 + 4 * T
    for tag, k, cdl in (("c103", "with C103", 25), ("noc", "without C103", 6)):
        d = Deck(ctx, corner, f"spectrum128_ram_{tag}")
        d.pin(arr, "A15", "a15", 0, [(t0, "rise", 1), (r3, "rise", 0), (r1, "rise", 1)])
        d.pin(arr, "MREQ", "mreq", 1, [(f1, "fall", 0), (r3, "rise", 1), (f3, "fall", 0), (f4, "fall", 1)])
        d.pin(arr, "RD", "rd", 1, [(f1, "fall", 0), (r3, "rise", 1)])
        for n in ("a15", "mreq", "rd"):
            d.c(n, 30)
        d.gate("mi", "1-hi(v(mreq))", ["mreq"], tpd=10)
        d.gate("ras", "1-hi(v(mi))", ["mi"], tpd=10)
        d.c("ras", 40)
        d.r("ras", "dm", 1000)
        d.r("vcc", "dm", 8200)
        d.c("dm", cdl)
        d.gate("a15u", "hi(v(a15))", ["a15"], tpd=25)                           # the PAL
        a15 = "a15u"
        # inside the ZX8401: select = delayed MREQ OR NOT (A15 AND NOT (WR AND RD)); CAS = MREQ OR select
        d.gate("p6", "1-hi(v(rd))", ["rd"], tpd=10, load=False)                 # WR, through its inverters, is high
        d.gate("p8", f"1-hi(v(p6))*hi(v({a15}))", ["p6", a15], tpd=10, load=False)
        d.gate("sel", OR2.format("dm", "p8"), ["dm", "p8"], tpd=10, load=False)
        d.gate("mb", "hi(v(mreq))", ["mreq"], tpd=10, load=False)
        d.gate("cas", OR2.format("mb", "sel"), ["mb", "sel"], tpd=10, load=False)
        d.c("cas", 180 + 40)
        tend = r1 + 60
        w = d.run(["a15", "mreq", "rd", "ras", "dm", "sel", "cas"], tend, tmax=0.1)
        ras, cas = bench.crossing(w, "ras", 1.3, False, f1), bench.crossing(w, "cas", 1.3, False, f1)
        sel = bench.crossing(w, "sel", 1.3, False, f1)
        figs[f"address select (inside the ZX8401) falls after RAS: the row address stays that long, ns ({k})"] = round(sel - ras, 1) if ras and sel else "-"
        figs[f"CAS falls after RAS, ns ({k})"] = round(cas - ras, 1) if ras and cas else "-"
        figs[f"delayed MREQ, low level, V ({k})"] = bench.at(w, "dm", r3 - 5)
        figs[f"CAS through the refresh, lowest, V ({k})"] = bench.extremes(w, "cas", r3 + 150, tend)[0]
        watched += [watch(w, "ras", t0 - 5, tend, 4, f"RAS ({k})"), watch(w, "cas", t0 - 5, tend, 2, f"CAS ({k})")]
        tr = {"MREQ": "mreq", "RD": "rd", "RAS": "ras", "MREQ delayed": "dm", "CAS": "cas"}
        view(views, f"{k}: the fetch starts", w, f1, f1 + 110, tr)
        if tag != "noc":
            view(views, f"{k}: the fetch ends", w, r3, r3 + 110, {**tr, "A15": "a15"})
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "with C103: the fetch starts"}


@scenario("plus2a_clock", P2A, "clock from the gate array through R45 into the CLK pad",
          """On the +2A (and the +3, one board) the gate array's clock output reaches the CPU's pin through R45
          47 ohm and nothing else. The same clock with a hold, at 3.55 MHz, into the chip's CLK pad and 15 pF.""",
          "Amstrad Spectrum +3 / +2A service manual, Z70830 (gate array pin 87, R45 47R); the gate array's output is "
          "not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken")
def plus2a_clock(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T = 1000 / 3.5469
    for strong in (0, 1):
        d = Deck(ctx, corner, f"plus2a_clock_{strong}")
        d.drive("q", 0, held_clock(T), tr=4)
        d.add(f"B{d.uid()} qv 0 V = v(q)*v(vcc)")
        d.r("qv", "nzck", 25 if strong else 100)
        d.c("nzck", 10)                                 # the pin, the track and the 74HCU04 that makes the edge connector's clock
        d.r("nzck", "clk", 47)
        clock_run(d, "strong gate array" if strong else "weak gate array", T, figs, watched, views, "nzck", edges=12)
    for v in views.values():
        v["traces"] = {("gate array output" if n == "ULA output" else n): p for n, p in v["traces"].items()}
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "strong gate array"}


@scenario("plus2a_int_wait", P2A, "INT and WAIT pulled low by the gate array through diodes",
          """On the +2A the gate array does not drive INT and WAIT: each has a pull-up (R5 10k on INT, R6 1k on
          WAIT) and a 1N4148 from the CPU's pin to the gate array's output, so that the expansion connector can
          pull them too. The CPU's pin never sees less than the gate array's low plus a diode, and rises on the
          resistor when the gate array lets go. One low pulse on each, with 25 pF of pin, track and connector:
          the low level at the pin, and whether the pad's core side falls and rises once.""",
          "Amstrad Spectrum +3 / +2A service manual, Z70830 (R5, R6, D3, D4; gate array pins 88 and 89); the gate "
          "array's output is taken as 50 ohm to ground")
def plus2a_int_wait(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1, t2 = 30.0, 330.0
    for name, rup in (("INT", 10000), ("WAIT", 1000)):
        d = Deck(ctx, corner, f"plus2a_{name.lower()}")
        d.drive("q", 1, [(t1, 0), (t2, 1)], tr=4)
        d.add(f"B{d.uid()} qv 0 V = v(q)*v(vcc)")
        d.r("qv", "ga", 50)
        d.c("ga", 5)
        d.diode("pin", "ga")
        d.r("vcc", "pin", rup)
        d.c("pin", 25)
        d.in_pad(IN_C, "pin", "y")
        tend = t2 + 600
        w = d.run(["ga", "pin", "y"], tend, tmax=0.1)
        half = d.vdd / 2
        figs[f"{name} pin held low at, V"] = bench.at(w, "pin", t2 - 5)
        up = bench.crossing(w, "y", half, True, t2)
        figs[f"{name}: core side high after the gate array lets go, ns"] = round(up - t2, 1) if up else "-"
        if name == "INT" and up:
            figs["the pad takes its pin as high from, V (INT's slow rise)"] = bench.at(w, "pin", up)
        watched.append(watch(w, "y", t1 - 10, tend, 2, f"{name} pad, core side", half - 0.5, half + 0.5))
        view(views, name, w, t1 - 10, t2 + 300, {"gate array output": "ga", f"{name} pin": "pin", f"{name} pad, core side": "y"})
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "INT"}


@scenario("plus2a_printer_latch", P2A, "printer latch IC14 clocked by the gate array at the end of an I/O write",
          """The +2A's printer port is IC14 (74HCT273) on the data bus, clocked by the gate array's PRNT output. If
          PRNT ends with the write, as such strobes do, the latch takes the bus one gate array delay after IORQ
          and WR rise and relies on the CPU holding its data, as on the CPC464. At 3.55 MHz: how long is the
          data still there when the latch's clock arrives, against the 5 ns taken for the 74HCT273?""",
          "Amstrad Spectrum +3 / +2A service manual, Z70830 and the +2B's sheet (IC14 74HCT273, clock from gate array "
          "pin 34 PRNT, D inputs straight from the bus). PRNT's polarity and timing are not given anywhere: the "
          "end of IORQ or WR plus 30 ns is an assumption")
def plus2a_printer_latch(ctx, corner, arr):
    def chain(d):
        q = d.logic(OR2.format("wr", "iorq"), 30)
        d.add(f"B{d.uid()} lckv 0 V = v({q})*v(vcc)")
        d.r("lckv", "lck", 50)
        d.c("lck", 10)
        return "lck"
    return write_latch(ctx, corner, arr, "plus2a_printer", 1000 / 3.5469 / 2, chain, 5)


# ================================================== the chip alone, continued
CONTROL = ["M1", "MREQ", "IORQ", "RD", "WR", "RFSH", "HALT", "BUSAK"]


@scenario("chip_same_edge_order", "chip", "two pins changing on one clock edge: which reaches a TTL input first",
          """Several control pins change on the same clock edge (census.py lists them): M1, MREQ and RD rise as RFSH
          falls in every opcode fetch; RFSH rises as M1 falls at the next; RFSH rises as BUSAK falls in a bus grant;
          MREQ rises as HALT falls. A gate on a board that takes two of them sees both in their old or both in their
          new state for as long as one is ahead. Inside the chip all eight leave within a nanosecond or two of each
          other; the pad's rising and falling edges and the loads decide the rest. A rising and a falling pad into
          15, 50 and 100 pF: when each passes 1.3 V, the LS-TTL threshold.""",
          "the chip; no board",
          reading="""A rising pin passes 1.3 V before a falling one with the same load: the active-low signal that
          ends is gone before the one that starts has arrived, so a gate that acts on both being low sees nothing,
          and a gate that acts on both being high sees them so for the time given. Only a rising pin with several
          times the load of the falling one turns the order round.""")
def chip_same_edge_order(ctx, corner, arr):
    figs, watched, waves, views, x = {}, [], {}, {}, {}
    t0 = 20.0
    lo = min(arr.span(corner, p, "A", "rise", tr)[0] for p in CONTROL for tr in "rf")
    hi = max(arr.span(corner, p, "A", "rise", tr)[1] for p in CONTROL for tr in "rf")
    figs["the eight control pads' data after a rising CLK edge, ns, first to last"] = f"{lo:.1f} .. {hi:.1f}"
    for up in (0, 1):
        for load in (15, 50, 100):
            d = Deck(ctx, corner, f"order_{up}_{load}")
            d.pin(arr, "MREQ" if up else "RFSH", "pin", 1 - up, [(t0, "rise", up)])
            d.c("pin", load)
            w = d.run(["pin"], t0 + 110)
            x[up, load] = bench.crossing(w, "pin", 1.3, bool(up), t0) - t0
            figs[f"{'rising' if up else 'falling'} pin at 1.3 V, ns after the CLK pin's edge, {load} pF"] = round(x[up, load], 1)
            watched.append(watch(w, "pin", t0 - 2, t0 + 109, 1, f"{'rising' if up else 'falling'} pin, {load} pF"))
            view(views, f"{load} pF", w, t0, t0 + 70, {"rising pin" if up else "falling pin": "pin"})
            if load == 50:
                waves.setdefault("a rising and a falling pad from one clock edge, 50 pF", {})["rising" if up else "falling"] = \
                    bench.sample(w, ["pin"], t0, t0 + 60)["pin"]
    figs["both high for, ns, equal loads of 50 pF"] = round(x[0, 50] - x[1, 50], 1)
    figs["both high for, ns, falling pin 100 pF and rising pin 15 pF"] = round(x[0, 100] - x[1, 15], 1)
    figs["both low for, ns, rising pin 100 pF and falling pin 15 pF (under 0: never)"] = round(x[1, 100] - x[0, 15], 1)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "50 pF"}


# ======================================================= ZX Spectrum 128K
@scenario("spectrum128_ay", S128, "sound chip's BDIR behind R124 and D27 at the end of a register read",
          """The AY-3-8912's BDIR is RD through R124 470 ohm, held down by D27 (1N4148) into the PAL's PSG output:
          a diode-resistor AND (BC1 is the same from A14 with R125 and D26). While a register is read RD is low
          and PSG high. At the end RD and IORQ rise from one clock edge, and PSG falls one PAL delay (25 ns taken)
          after IORQ: until then BDIR follows RD up. On the AY that is BDIR = BC1 = 1, 'latch address', with the
          register's own value on the bus. The chip's RD pad against the NMOS reference: how high BDIR gets and for
          how long, and where BDIR rests afterwards (RD high, PSG low, the current through R124 and D27).""",
          "Spectrum 128 schematic (R124, R125 470R; D26, D27 1N4148; PAL PSG); the PAL's delay and output, the AY's 10 pF and RD's other loads (40 pF) are "
          "estimates",
          expect="double",
          reading="""The board makes this pulse with any Z80: the question is its height. The chip's pad takes
          BDIR to the rail for the PAL's delay. The reference driver gets it to the figure given, but it is too weak
          a reference here: it cannot hold RD itself at a TTL high against R124 and D27 (RD at rest), which every
          NMOS Z80 in a working Spectrum 128 does, so a real NMOS part makes a higher pulse than the reference's
          and the difference to the chip is smaller than these figures. The AY's datasheet asks for strobes
          hundreds of nanoseconds long; a pulse of one PAL delay is far outside what it promises to act on or to
          ignore. At rest the chip holds RD at the supply and R124 passes the current given into the PAL, with
          BDIR at about 0.8 V, the limit of a TTL low. BC1 does the same from A14. No fix tried removes the pulse,
          since the board makes it. 150 Ω in series with RD lowers it to 3.0 to 4.1 V, still over 2.0 V; a
          diode and 1 kΩ lowers it to 1.8 to 2.05 V, and both together to 1.7 to 1.95 V, under 2.0 V at every
          corner like the reference's. The price of the diode and 1 kΩ: RD then rests at 1.8 to 2.2 V while
          PSG is low, at the limit of a TTL high for everything else that reads RD.""")
def spectrum128_ay(ctx, corner, arr):
    figs, watched, waves, views, found = {}, [], {}, {}, {}
    t1, t2 = 30.0, 230.0
    cases = [("chip", f) for f in fix_sets("series", "diode")] + [("nmos", ())]

    def one(case):
        cpu, fix = case
        d = Deck(ctx, corner, f"s128_ay_{cpu}" + "".join("_" + f for f in fix), fix)
        if cpu == "chip":
            d.pin(arr, "RD", "rd", 1, [(t1, "rise", 0), (t2, "fall", 1)])
            d.pin(arr, "IORQ", "iorq", 1, [(t1, "rise", 0), (t2, "fall", 1)])
        else:
            d.drive("qrd", 1, [(t1 + 10, 0), (t2 + 10, 1)], tr=3)
            nmos_z80(d, "qrd", "rd")
            nmos_z80(d, "qrd", "iorq")
        d.c("rd", 40)
        d.c("iorq", 40)
        d.r("rd", "bdir", 470)
        d.diode("bdir", "psg")
        d.c("bdir", 10)
        q = d.logic("1-hi(v(iorq))", 25)                        # the PAL: PSG from IORQ (and the address)
        d.ls_out(q, "psg", sink=20.0)
        return d.run(["rd", "iorq", "bdir", "psg"], t2 + 200)

    for (cpu, fix), w in zip(cases, together(one, cases)):
        k = "chip" if cpu == "chip" else "NMOS reference"
        seen = watch(w, "bdir", t2 - 20, t2 + 199, 0, f"BDIR as the read ends ({k})")
        view(views, who(cpu, fix), w, t2 - 5, t2 + 90, {"RD": "rd", "BDIR": "bdir", "PSG": "psg"})
        judge(views, who(cpu, fix), seen)
        if cpu == "chip":
            found[fix] = seen["verdict"]
        if fix:
            continue
        figs[f"RD at rest, V ({k})"] = bench.at(w, "rd", t2 + 195)
        figs[f"BDIR at the end of a read, highest, V ({k})"] = bench.extremes(w, "bdir", t2, t2 + 150)[1]
        up = bench.crossing(w, "bdir", VIH, True, t2)
        dn = bench.crossing(w, "bdir", VIH, False, up) if up else None
        figs[f"BDIR over 2.0 V for, ns ({k})"] = round(dn - up, 1) if up and dn else 0
        figs[f"BDIR at rest (RD high, PSG low), V ({k})"] = bench.at(w, "bdir", t2 + 195)
        figs[f"current out of RD at rest, mA ({k})"] = round((bench.at(w, "rd", t2 + 195) - bench.at(w, "bdir", t2 + 195)) / 0.47, 1)
        if cpu == "chip":
            watched.append(seen)
        waves.setdefault("BDIR at the end of an AY read", {})[k] = bench.sample(w, ["bdir"], t2 - 5, t2 + 90)["bdir"]
        if cpu == "chip":
            waves["BDIR at the end of an AY read"]["RD pin (chip)"] = bench.sample(w, ["rd"], t2 - 5, t2 + 90)["rd"]
    cured(figs, "", found)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "this chip"}


# ==================================================================== MSX
@scenario("msx_inta_decode", "MSX (Philips VG8020)", "I/O decoder U22 at the end of an interrupt acknowledge",
          """U22 (74LS138) is enabled by IORQ straight from the CPU's pin (low) and by M1 after a 74LS367 section
          (high). In an interrupt acknowledge both are low; at its end both rise from one clock edge. If M1's copy
          is high while IORQ is still low the decoder is enabled, and its Y4 goes to the sound chip's BDIR and BC1
          with no RD or WR between. M1's pad at its earliest with a light load, IORQ's at its latest with the
          heavier one, and the 74LS367 typical (10 ns) and fast (4 ns).""",
          "Philips VG8020 service manual (U22 74LS138 pins 4 and 6, U40 74LS367)")
def msx_inta_decode(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    t1 = 30.0
    for tpd in (10, 4):
        d = Deck(ctx, corner, f"msx_inta_{tpd}")
        d.pin(arr, "IORQ", "iorq", 0, [(t1, "rise", 1)], when="late")
        d.pin(arr, "M1", "m1", 0, [(t1, "rise", 1)], when="early")
        d.c("iorq", 25)
        d.ls_in("iorq")                                         # U40's own input
        d.c("m1", 10)
        d.gate("m1d", "hi(v(m1))", ["m1"], tpd=tpd)
        d.ls_in("m1d", 3)
        d.gate("y4", "1-(1-hi(v(iorq)))*hi(v(m1d))", ["iorq", "m1d"], tpd=12)
        d.c("y4", 15)
        w = d.run(["iorq", "m1", "m1d", "y4"], t1 + 90)
        a, b = bench.crossing(w, "iorq", 1.3, True, t1), bench.crossing(w, "m1d", 1.3, True, t1)
        figs[f"IORQ is high before M1's copy by, ns (74LS367 {tpd} ns)"] = round(b - a, 1)
        figs[f"Y4, lowest, V (74LS367 {tpd} ns)"] = bench.extremes(w, "y4", t1, t1 + 89)[0]
        watched.append(watch(w, "y4", t1 - 5, t1 + 89, 0, f"decoder output Y4 (74LS367 {tpd} ns)"))
        view(views, f"74LS367 {tpd} ns", w, t1, t1 + 60, {"IORQ": "iorq", "M1": "m1", "M1 buffered": "m1d", "Y4": "y4"})
        if tpd == 4:
            waves["end of an interrupt acknowledge at U22"] = bench.sample(w, ["iorq", "m1d", "y4"], t1, t1 + 60)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "74LS367 4 ns"}


# ------------------------------------------------ latches clocked by the end of a write
def write_latch(ctx, corner, arr, tag, half_t, chain, need):
    """The end of an I/O write on a board that latches the data bus on the
    rising edge of a decode of IORQ and WR. Both rise after a falling CLK edge
    (their latest arrival); half a clock (half_t ns) later the data pad's
    image changes (its earliest arrival) and its enable falls. chain(d)
    builds the board's gates from the nodes iorq and wr at their slowest and
    returns the latch clock's node. For a 0 and a 1 written: how long after
    the latch's clock passes 1.3 V the data pin first moves 0.1 V, against
    the hold time the latch needs."""
    pad = arr.skew(corner, DATA, "off")[1]
    figs, watched, waves, views = {}, [], {}, {}
    for v in (0, 1):
        d = Deck(ctx, corner, f"{tag}_{v}")
        t0 = 60.0
        d.pin(arr, "IORQ", "iorq", 0, [(t0, "fall", 1)], when="late")
        d.pin(arr, "WR", "wr", 0, [(t0, "fall", 1)], when="late")
        d.c("iorq", 40)
        d.c("wr", 40)
        t1 = t0 + half_t
        d.core("a", v, [(t1 + arr.span(corner, pad, "A", "rise", "f" if v else "r")[0], 1 - v)])
        d.core("oe", 1, [(t1 + arr.span(corner, pad, "OE", "rise", "f")[1], 0)])
        d.bi_t("dbus", "a", "oe")
        d.c("dbus", 50)
        ck = chain(d)
        tend = t1 + 40
        w = d.run(["iorq", "wr", "dbus", ck], tend, tmax=0.1)
        rest = v * d.vio
        up = bench.crossing(w, ck, 1.3, True, t0)
        t, y = bench.window(w, "dbus", t0, tend)
        moved = next((x for x, u in zip(t, y) if abs(u - rest) > 0.1), tend)
        hold = round(moved - up, 1)
        figs[f"latch clock rises after the CLK pin's falling edge, ns (a {v} written)"] = round(up - t0, 1)
        figs[f"data pin still at its level after the latch's clock for, ns (a {v} written)"] = hold
        watched.append({"what": f"a {v} written: data held past the latch's clock for the {need} ns it needs", "expect": 0,
                        "switched_at": [], "min_V": 0.0, "max_V": 0.0, "verdict": "clean" if hold >= need else "double"})
        view(views, f"a {v} written", w, t0 - 5, tend, {"IORQ": "iorq", "WR": "wr", "latch clock": ck, "data pin": "dbus"})
        if v:
            waves["the end of the write: strobes, latch clock, data pin"] = bench.sample(w, ["iorq", "wr", ck, "dbus"], t0 - 5, tend)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "a 1 written"}


OR2 = "1-(1-hi(v({0})))*(1-hi(v({1})))"


# ========================================================== Amstrad CPC464
@scenario("cpc464_expansion_line", "Amstrad CPC464", "IORQ down the unbuffered expansion connector",
          """The CPC464 takes the CPU's pins to the expansion connector with no buffer, so a peripheral's cable hangs
          on the pad itself. IORQ with the board's own loads (gate array, two LS inputs), then 0.5 m and 1 m of
          ribbon (100 ohm, 3 and 6 ns) open at the far end but for two LS inputs and 15 pF. An edge faster than the
          cable's round trip comes back as a step that can cross a threshold twice.""",
          "Amstrad CPC464 service manual (expansion connector wired to the Z80 pins); cable and loads are assumptions")
def cpc464_expansion_line(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    t1, t2 = 30.0, 150.0
    for td in (3, 6):
        d = Deck(ctx, corner, f"cpc_line_{td}")
        d.pin(arr, "IORQ", "near", 1, [(t1, "rise", 0), (t2, "fall", 1)])
        d.c("near", 20)
        d.ls_in("near", 2)
        d.line("near", "far", 100, td)
        d.ls_in("far", 2)
        d.c("far", 15)
        w = d.run(["near", "far"], t2 + 110)
        mn, mx = bench.extremes(w, "far", t1, t2 + 109)
        figs[f"far end, lowest / highest, V ({td} ns of cable)"] = f"{mn:.2f} / {mx:.2f}"
        watched.append(watch(w, "far", t1 - 5, t2 + 109, 2, f"far end of {td} ns of cable"))
        watched.append(watch(w, "near", t1 - 5, t2 + 109, 2, f"the pin, {td} ns of cable"))
        view(views, f"{td / 6:g} m of cable", w, t1, t1 + 80, {"pin": "near", "far end": "far"})
        if td == 6:
            waves["IORQ into 1 m of ribbon"] = bench.sample(w, ["near", "far"], t1, t1 + 80)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "1 m of cable"}


@scenario("cpc464_printer_latch", "Amstrad CPC464", "printer latch IC106 clocked by the end of an I/O write",
          """IC106 (74LS273) takes the data bus on the rising edge of IC112 pin 11 = (WR OR IORQ) OR A12: two
          74LS32 gates after the strobes, at their slowest (22 ns each). It relies on the CPU holding its data
          after WR and IORQ rise. At 4 MHz: the strobes rise after a falling clock edge, the data pad lets go
          after the next rising one. How long is the data still there when the latch's clock arrives, against
          the 5 ns the 74LS273 needs?""",
          "Amstrad CPC464 service manual (IC112 74LS32 pins 1-3 and 11-13, IC106 74LS273); gate delays are the "
          "datasheet's maxima; bus capacitances are assumptions")
def cpc464_printer_latch(ctx, corner, arr):
    def chain(d):
        d.gate("iowr", OR2.format("wr", "iorq"), ["wr", "iorq"], tpd=22)
        d.gate("lck", "hi(v(iowr))", ["iowr"], tpd=22)       # OR with A12, which is low
        d.ls_in("lck")
        return "lck"
    return write_latch(ctx, corner, arr, "cpc_printer", 125.0, chain, 5)


# ========================================================= TRS-80 Model I
@scenario("trs80_halt_nmi", "TRS-80 Model I", "HALT back into the chip's own NMI",
          """HALT goes to Z53 (74LS132) with the reset switch's node, then through Z37 (74LS02, inputs tied) to the
          CPU's own NMI pin: a HALT instruction interrupts itself. The same term makes SYSRES on the expansion
          connector. HALT falls and rises once; NMI must do the same. The 74LS132 is taken without its hysteresis.""",
          "TRS-80 Model I technical manual, sheet 1 (Z53 pins 1-3, Z37 pins 11-13, Z40 pin 17)")
def trs80_halt_nmi(ctx, corner, arr):
    d = Deck(ctx, corner, "trs80_halt")
    t1, t2 = 30.0, 190.0
    d.pin(arr, "HALT", "halt", 1, [(t1, "fall", 0), (t2, "fall", 1)])
    d.c("halt", 10)
    d.gate("z53", "1-hi(v(halt))", ["halt"], tpd=15)
    d.ls_in("z53", 3)
    d.gate("nmi", "1-hi(v(z53))", [], tpd=10, load=False)
    d.c("nmi", 10)
    d.in_pad(IN_C, "nmi", "ynmi")
    w = d.run(["halt", "z53", "nmi", "ynmi"], t2 + 110)
    half = d.vdd / 2
    views = {}
    view(views, "HALT and back", w, t1, t2 + 80, {"HALT": "halt", "NMI": "nmi", "NMI pad, core side": "ynmi"})
    return {"views": views,
            "figures": {"NMI falls after HALT, ns": round(bench.crossing(w, "nmi", 1.3, False, t1) - bench.crossing(w, "halt", 1.3, False, t1), 1)},
            "watch": [watch(w, "nmi", t1 - 5, t2 + 109, 2, "NMI pin"),
                      watch(w, "ynmi", t1 - 5, t2 + 109, 2, "NMI pad's core side", half - 0.5, half + 0.5)],
            "waves": {"HALT into NMI": bench.sample(w, ["halt", "nmi"], t1, t2 + 80)}}


@scenario("trs80_port_ff_latch", "TRS-80 Model I", "port FF latch Z59 clocked by the end of an I/O write",
          """Z59 (74LS175: cassette output, motor relay, 32 / 64 columns) takes D0-D3 on the rising edge of
          OUTSIG* = (IORQ OR WR) OR the port FF decode, with the CPU's strobes buffered first: a 74LS367 and two
          74LS32 gates at their slowest (16, 22 and 22 ns). At 1.774 MHz. How long is the data still there
          when the latch's clock arrives, against the 5 ns the 74LS175 needs?""",
          "TRS-80 Technical Reference Handbook, sheet 2 (Z25 and Z36 74LS32, Z59 74LS175; the strobes through the "
          "74LS367 buffers of sheet 1); gate delays are the datasheet's maxima; bus capacitances are assumptions")
def trs80_port_ff_latch(ctx, corner, arr):
    def chain(d):
        d.gate("ziorq", "hi(v(iorq))", ["iorq"], tpd=16)
        d.gate("zwr", "hi(v(wr))", ["wr"], tpd=16)
        d.gate("out", OR2.format("zwr", "ziorq"), ["zwr", "ziorq"], tpd=22)
        d.gate("outsig", "hi(v(out))", ["out"], tpd=22)      # OR with the decode, which is low
        d.ls_in("outsig", 2)
        return "outsig"
    return write_latch(ctx, corner, arr, "trs80_port_ff", 281.8, chain, 5)


# ============================================================ Luxor ABC 80
ABC = "Luxor ABC 80"
ABC_T = 4000 / 11.9808          # the 11.9808 MHz crystal by four: 2.9952 MHz


@scenario("abc80_clock", ABC, "clock from a 7474 with R8 330 ohm into the CLK pad",
          """The CPU's clock is the inverted output of F6, half a 7474 that takes the video chain's 3 MHz phase
          on the 6 MHz clock, with R8 330 ohm to +5 V to lift its high level; the same net clocks the Z80A PIO.
          The flip-flop's other output clocks the RAM's control flip-flops and, through a 7406, the bus
          connector. At 2.9952 MHz into the chip's CLK pad with 15 pF, and 20 pF more for the PIO's pin and the
          track: the levels the pin reaches, its edges, and whether the core's clock switches once per edge.""",
          "Luxor ABC 80 service manual, circuit diagram \"Computer\" (F6 7474, R8 330R); a standard TTL output is a "
          "model: 20 ohm low, 120 ohm from a diode drop under the supply high")
def abc80_clock(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T = ABC_T
    d = Deck(ctx, corner, "abc80_clock")
    d.drive("q", 1, [(20 + i * T / 2, i % 2) for i in range(8)], tr=4)
    d.ls_out("q", "clk", sink=20.0)
    d.r("vcc", "clk", 330)
    d.c("clk", 35)
    d.in_pad(IN_S, "clk", "y")
    tend = 20 + 4 * T
    w = d.run(["clk", "y"], tend)
    mn, mx = bench.extremes(w, "clk", 20 + T, tend)
    figs["CLK pin low / high, V"] = f"{mn:.2f} / {mx:.2f}"
    r0 = bench.crossing(w, "clk", 0.1 * d.vio, True, 20 + T)
    figs["CLK rise 10-90 %, ns"] = round(bench.crossing(w, "clk", 0.9 * d.vio, True, r0) - r0, 1)
    half = d.vdd / 2
    sw = bench.switches(w, "y", 20 + T, tend, half - 0.5, half + 0.5)
    if len(sw) >= 3:
        a, b = sorted((sw[1] - sw[0], sw[2] - sw[1]))
        figs[f"core clock's shorter / longer half, ns of {T:.0f}"] = f"{a:.0f} / {b:.0f}"
    watched.append(watch(w, "y", 20 + T, tend, 6, "core clock over three periods", half - 0.5, half + 0.5))
    view(views, "3 MHz", w, 20 + T, 20 + 2.6 * T, {"CLK pin": "clk", "core clock": "y"})
    judge(views, "3 MHz", watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "3 MHz"}


def jk_set(d, x, ck, tpd=20.0):
    """Half a 74LS107 as the ABC 80 uses it: J and the reset on one node x (electrical), K low. Q (a logic
    node) is set when the logic node ck rises while x is high, and cleared as soon as x is low: a master
    that follows x while ck is low, a slave that takes it over on the edge, and a switch that empties both."""
    ckh, ckl, rs, m, sl = d.uid("ckh"), d.uid("ckl"), d.uid("rs"), d.uid("m"), d.uid("s")
    d.add(f"B{d.uid()} {ckh} 0 V = v({ck}) > 0.7 ? 1 : 0", f"B{d.uid()} {ckl} 0 V = v({ck}) < 0.3 ? 1 : 0",
          f"B{d.uid()} {rs} 0 V = 1-hi(v({x}))",
          f"B{d.uid()} {m}i 0 V = hi(v({x}))", f"S{d.uid()} {m}i {m} {ckl} 0 sws", f"C{d.uid()} {m} 0 1p",
          f"S{d.uid()} {m} 0 {rs} 0 sws",
          f"B{d.uid()} {sl}i 0 V = lev(v({m}))", f"S{d.uid()} {sl}i {sl} {ckh} 0 sws", f"C{d.uid()} {sl} 0 1p",
          f"S{d.uid()} {sl} 0 {rs} 0 sws")
    return d.logic(f"lev(v({sl}))", tpd)


def abc80_fetch(ctx, corner, arr, tag, rom, t04, t132):
    """One opcode fetch with its refresh and the start of the next on the ABC 80's RAM control; rom: the
    address decoder says "not RAM". t04, t132: the delays of the 74LS04 and the 74LS132. Returns the
    waves and the CLK pin's edges e (e[0] is T1's rising edge, e[1] its falling edge, and so on)."""
    e = [20 + i * ABC_T / 2 for i in range(11)]
    d = Deck(ctx, corner, f"abc80_ram_{tag}")
    d.pin(arr, "MREQ", "mreq", 1, [(e[1], "fall", 0), (e[4], "rise", 1), (e[5], "fall", 0), (e[7], "fall", 1), (e[9], "fall", 0)])
    d.pin(arr, "RFSH", "rfsh", 1, [(e[4], "rise", 0), (e[8], "rise", 1)])
    d.c("mreq", 25)
    d.c("rfsh", 15)
    d.gate("x", "1-hi(v(mreq))", ["mreq"], tpd=t04)                              # E6 74LS04: MREQ, active high
    d.gate("s", f"1-hi(v(rfsh))*{int(rom)}", ["rfsh"], tpd=t132)                 # F7 74LS132: refresh, or RAM addressed
    d.gate("ras", "1-hi(v(x))*hi(v(s))", ["x", "x", "s"], tpd=10)                # E5 74LS10
    d.c("ras", 80)
    d.drive("ck", 0, [(t, (i + 1) % 2) for i, t in enumerate(e)], tr=4)          # the CPU's clock, as a level
    q = jk_set(d, "x", "ck")                                                     # B5 74LS107
    nq = d.uid("nq")
    d.add(f"B{d.uid()} {nq} 0 V = 1-v({q})")
    d.ls_out(nq, "sel")
    d.ls_in("sel", 2)                                                            # B3, B4 74LS257A: the address select
    d.gate("y1", "(1-hi(v(sel)))*hi(v(rfsh))", ["rfsh"], tpd=14)                 # B4's spare section: RFSH when columns are selected
    d.r("y1", "rc", 220)
    d.c("rc", 330)
    d.gate("dl", "hi(v(rc))", ["rc"], tpd=10)                                    # E3 74LS08
    d.gate("cas", "1-hi(v(dl))*hi(v(s))*hi(v(x))", ["dl", "s", "x"], tpd=10)     # E5 74LS10
    d.c("cas", 80)
    return d.run(["mreq", "rfsh", "x", "s", "ras", "sel", "cas"], e[10] + 40, tmax=0.1), e


@scenario("abc80_ram_strobes", ABC, "RAS, address select and CAS of the 16K RAM through an opcode fetch",
          """RAS of the eight 4116s is a 74LS10: MREQ inverted, and F7 (74LS132), which is high in a refresh or
          when the address decoder says RAM. Half a 74LS107, held clear until MREQ falls, is set by the next
          rising edge of the CPU's clock and turns the address multiplexers to the columns; a spare section of
          one multiplexer passes that on (and nothing in a refresh), R62 220 ohm and C79 330 pF delay it, and
          the second 74LS10 makes CAS of it. When the opcode read ends MREQ rises and RFSH falls on one clock
          edge, and both reach the first 74LS10: an opcode from the ROM must not leave a RAS pulse there. One
          fetch with its refresh and the start of the next, for an opcode from RAM and one from ROM, with the
          gates at their typical delays and with the 74LS04 slow and the 74LS132 fast, the pairing that brings
          the two closest. RAS should switch with MREQ's edges and no more, CAS once down and once up.""",
          "Luxor ABC 80 service manual, circuit diagram \"Computer\" (E6 74LS04, F7 74LS132, E5 74LS10, B5 74LS107, "
          "B3 and B4 74LS257A, R62 220R, C79 330 pF, E3 74LS08; 8 x TMS 4116-25). The decoder PROM E7's \"not RAM\" "
          "is taken as settled before MREQ. The 74LS107's clock is the 7474's other output, taken as falling when "
          "the CLK pin rises. Gate delays are datasheet typicals; the slow / fast pair is 15 and 10 ns. The "
          "write strobe (B5's other half) is not simulated",
          reading="""The chip's MREQ and RFSH leave one clock edge within a few nanoseconds of each other, MREQ's
          rise first, where an NMOS Z80A's datasheet gives each a maximum only (85 and 130 ns) and no order. What
          keeps RAS high after an opcode from ROM is then the board's two gates: the 74LS132 that lets refresh in
          is typically 5 ns slower than the 74LS04 that takes MREQ away. With the pair the other way round, 15
          and 10 ns, both are at the gate for 1 to 3 ns. The model's 74LS10 passes nothing shorter than its own
          10 ns, and a real one would not pass 3 ns either; a board whose two gates were further apart than
          that would make a RAS pulse too short for a 4116. Everything else has room: the row address is held
          128 to 149 ns after RAS (a 4116-25 asks for 35), and CAS is low 214 to 231 ns before the opcode is
          taken (165).""")
def abc80_ram_strobes(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    cases = [(rom, slow) for slow in (0, 1) for rom in (0, 1)]
    half = ABC_T / 2

    def one(case):
        rom, slow = case
        return abc80_fetch(ctx, corner, arr, f"{'rom' if rom else 'ram'}_{slow}", rom, 15 if slow else 10, 10 if slow else 15)

    sig = {"MREQ": "mreq", "RFSH": "rfsh", "RAS": "ras", "select": "sel", "CAS": "cas"}
    for (rom, slow), (w, e) in zip(cases, together(one, cases)):
        k = ("opcode from ROM" if rom else "opcode from RAM") + (", 74LS04 slow and 74LS132 fast" if slow else ", typical gates")
        short = ("ROM" if rom else "RAM") + (", slow / fast gates" if slow else "")
        tend = e[10] + 39
        seen = [watch(w, "ras", 10, tend, 2 if rom else 5, f"RAS ({short})"), watch(w, "cas", 10, tend, 0 if rom else 2, f"CAS ({short})")]
        watched += seen
        for part, (t0, t1) in (("the whole fetch", (10, tend)), ("the opcode read ends", (e[4] - 5, e[4] + 70))):
            view(views, f"{k}, {part}", w, t0, t1, sig)
            judge(views, f"{k}, {part}", *seen)
        xf, sr = bench.crossing(w, "x", 1.3, False, e[4]), bench.crossing(w, "s", 1.3, True, e[4])
        if rom:
            figs[f"refresh reaches the RAS gate after MREQ has left it by, ns; negative: both are there ({short})"] = round(sr - xf, 1)
            figs[f"RAS as the opcode read ends, lowest, V ({short})"] = bench.extremes(w, "ras", e[4] - 5, e[5] - 5)[0]
            continue
        rf = bench.crossing(w, "ras", 1.3, False, e[1])
        sf = bench.crossing(w, "sel", 1.3, False, e[1])
        cf = bench.crossing(w, "cas", 1.3, False, e[1])
        figs[f"RAS falls after the CLK pin's falling edge, ns ({short})"] = round(rf - e[1], 1)
        figs[f"row address held after RAS for, ns ({short})"] = round(sf - rf, 1)
        figs[f"CAS falls after the address select, ns ({short})"] = round(cf - sf, 1)
        figs[f"CAS low before the opcode is taken (T3's rising edge), ns ({short})"] = round(e[4] - cf, 1)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "opcode from ROM, typical gates, the opcode read ends"}


@scenario("abc80_nmi", ABC, "NMI from the vertical sync through R14, C44 and a 74LS132",
          """The ABC 80 takes its 50 Hz clock tick on NMI. The video chain's vertical sync goes through R14
          220 ohm with C44 10 nF to ground (2.2 us) into a section of F7, a 74LS132 Schmitt NAND with its other
          input high, and that gate's output is the CPU's NMI pin, with no pull-up and nothing else on it. One
          sync pulse, shortened to 20 us: the NMI pad's core side should fall once and rise once.""",
          "Luxor ABC 80 service manual, circuit diagram \"Computer\" (K2's V-sync, R14 220R, C44 10 nF, F7 74LS132); "
          "the gate's thresholds are the datasheet's typical 1.6 and 0.8 V; the sync output is an LS-TTL model")
def abc80_nmi(ctx, corner, arr):
    d = Deck(ctx, corner, "abc80_nmi")
    t0, t1, tend = 2000.0, 22000.0, 34000.0
    d.drive("qv", 0, [(t0, 1), (t1, 0)], tr=6)
    d.ls_out("qv", "vs")
    d.r("vs", "rc", 220)
    d.c("rc", 10000)
    d.ls_in("rc")
    h = d.uid("h")                                                               # the Schmitt input: high over 1.6 V until under 0.8 V
    d.add(f"B{d.uid()} {h}a 0 V = v(rc) > 1.6 - 0.8*v({h}) ? 1 : 0", f"R{d.uid()} {h}a {h}d 1k", f"C{d.uid()} {h}d 0 {15 / 0.693:.4f}p",
          f"B{d.uid()} {h} 0 V = lev(v({h}d))", f"B{d.uid()} {h}n 0 V = 1-v({h})")
    d.ls_out(f"{h}n", "nmi")
    d.c("nmi", 15)
    d.in_pad(IN_C, "nmi", "y")
    w = d.run(["vs", "rc", "nmi", "y"], tend, tmax=2.0)
    half = d.vdd / 2
    seen = watch(w, "y", 100, tend - 1, 2, "NMI pad's core side over one sync pulse", half - 0.5, half + 0.5)
    views = {}
    view(views, "one sync pulse", w, 0, tend - 1, {"V-sync": "vs", "74LS132 input": "rc", "NMI": "nmi", "NMI pad, core side": "y"})
    judge(views, "one sync pulse", seen)
    f0 = bench.crossing(w, "nmi", 2.0, False, t0)
    f1 = bench.crossing(w, "nmi", 0.8, False, t0)
    return {"figures": {"NMI falls after the sync's edge, us": round((f1 - t0) / 1000, 2),
                        "NMI pin's fall from 2.0 to 0.8 V, ns": round(f1 - f0, 1),
                        "NMI pin low / high, V": "{:.2f} / {:.2f}".format(*bench.extremes(w, "nmi", 100, tend - 1))},
            "watch": [seen], "waves": {}, "views": views, "view": "one sync pulse"}


@scenario("abc80_sound_latch", ABC, "sound latch G7 clocked by the end of an I/O write",
          """G7 (74LS273) holds the SN76477 sound generator's controls: OUT 6. Its clock is output 6 of E9, an
          8205 one-of-eight decoder that the CPU's IORQ and WR enable, unbuffered, and it rises when the first
          of the two does: one decoder at its slowest, 18 ns. The bus cards' strobes (OUT, C1 to C4) leave the
          same decoder. At 2.9952 MHz. How long is the data still there when the latch's clock arrives,
          against the 5 ns the 74LS273 needs?""",
          "Luxor ABC 80 service manual, circuit diagram \"Computer\" (E9 8205, G7 74LS273, E6 74LS04). Which of the "
          "decoder's three enables each strobe reaches was not followed pin by pin: IORQ and WR are both taken "
          "straight to it; the decoder's delay is Intel's maximum; bus capacitances are assumptions")
def abc80_sound_latch(ctx, corner, arr):
    def chain(d):
        d.gate("out6", OR2.format("wr", "iorq"), ["wr", "iorq"], tpd=18)
        d.ls_in("out6", 1)
        return "out6"
    return write_latch(ctx, corner, arr, "abc80_sound", ABC_T / 2, chain, 5)


# ============================================================ NEC PC-8801
@scenario("pc8801_dma_handover", "NEC PC-8801", "MREQ handed to the 8257 and back",
          """The 8257 DMA controller sits on the CPU's own strobe and address pins; the strobes have 5.1 kohm
          pull-ups and an LS244 behind them. This is the C64's AEC case: a pin let go by one driver and taken by
          another. The chip lets MREQ go high and unchanged (census.py), the pull-up holds it, the 8257 makes one
          memory read on it and lets go, the chip takes it up high. The LS244's output must show the 8257's one
          pulse and nothing at either hand-over.""",
          "PC-8801 schematic as traced by Shuwa (8257 on the Z80's pins, 5.1 kohm pull-ups, LS244); the 8257's output "
          "is a model")
def pc8801_dma_handover(ctx, corner, arr):
    d = Deck(ctx, corner, "pc88_dma")
    t1, t2 = 30.0, 330.0
    d.add(f"V_a a 0 {d.vdd}")
    d.core("oe", 1, [(t1 + arr.at(corner, "MREQ", "OE", "rise", "f"), 0), (t2 + arr.at(corner, "MREQ", "OE", "rise", "r"), 1)])
    d.bi_t("mreq", "a", "oe")
    d.r("vcc", "mreq", 5100)
    d.c("mreq", 30)
    d.drive("q57", 1, [(t1 + 120, 0), (t1 + 190, 1)])
    d.drive("en57", 0, [(t1 + 80, 1), (t1 + 285, 0)])
    d.nmos_out("q57", "mreq", ron=60.0, isat=0.02, rup=1500.0, en="en57")
    d.gate("memr", "hi(v(mreq))", ["mreq"], tpd=12)
    w = d.run(["mreq", "memr", "oe"], t2 + 60)
    figs = {"MREQ let go, lowest before the 8257 drives, V": bench.extremes(w, "mreq", t1, t1 + 78)[0],
            "MREQ after the 8257 lets go, lowest, V": bench.extremes(w, "mreq", t1 + 290, t2 + 59)[0]}
    views = {}
    view(views, "a DMA cycle", w, t1 - 5, t2 + 50, {"MREQ": "mreq", "LS244 output": "memr", "chip's enable, core side": "oe"})
    return {"figures": figs, "views": views,
            "watch": [watch(w, "mreq", t1 - 5, t2 + 59, 2, "MREQ line"), watch(w, "memr", t1 - 5, t2 + 59, 2, "LS244 output")],
            "waves": {"MREQ through a DMA cycle": bench.sample(w, ["mreq", "memr"], t1 - 5, t2 + 50)}}


# =============================================================== Sharp X1
@scenario("x1_dram_strobes", "Sharp X1", "RAS and the CAS flip-flops' preset through an opcode fetch",
          """RAS of all eight DRAMs is a 74F32 copy of MREQ from the CPU's pin. The presets of the two 74S74 that
          make CAS and the multiplexer select come from IC47 (74LS27): MREQ from the pin, RFSH through an LS540,
          and the ROM select. When MREQ rises and RFSH falls on the edge that ends an opcode read, both of the
          NOR's inputs rise, RFSH's a buffer later. One opcode fetch with its refresh and the start of the next
          (the clock shortened to 120 ns; the edges are the chip's): RAS switches with MREQ's five edges and no
          more, the preset three times, and stays put through the refresh.""",
          "Sharp X1 (CZ-800C) schematic, sheet 1 (IC73 74F32, IC47 74LS27, IC69 74LS540, IC89 74S74)")
def x1_dram_strobes(ctx, corner, arr):
    d = Deck(ctx, corner, "x1_dram")
    d.pin(arr, "MREQ", "mreq", 1, [(90, "fall", 0), (270, "rise", 1), (330, "fall", 0), (450, "fall", 1), (570, "fall", 0)])
    d.pin(arr, "RFSH", "rfsh", 0, [(30, "rise", 1), (270, "rise", 0), (510, "rise", 1)])
    d.c("mreq", 25)
    d.c("rfsh", 10)
    d.gate("ras", "hi(v(mreq))", ["mreq"], tpd=3.5)
    d.c("ras", 40)
    d.gate("rfn", "1-hi(v(rfsh))", ["rfsh"], tpd=10)
    d.gate("pre", "(1-hi(v(mreq)))*(1-hi(v(rfn)))", ["mreq", "rfn"], tpd=10)
    w = d.run(["mreq", "rfsh", "ras", "rfn", "pre"], 640, tmax=0.1)
    views, sig = {}, {"MREQ": "mreq", "RFSH": "rfsh", "RAS": "ras", "RFSH inverted": "rfn", "preset": "pre"}
    view(views, "the opcode read ends", w, 265, 330, sig)
    view(views, "the whole fetch", w, 20, 639, sig)
    return {"views": views,
            "figures": {"preset during the refresh, highest, V": bench.extremes(w, "pre", 350, 560)[1]},
            "watch": [watch(w, "ras", 20, 639, 5, "RAS (74F32)"), watch(w, "pre", 20, 639, 3, "preset of the CAS flip-flops (74LS27)")],
            "waves": {"MREQ, RFSH and the preset as the opcode read ends": bench.sample(w, ["mreq", "rfsh", "pre"], 265, 330)}}


# ========================================================== Commodore 128
@scenario("c128_bus_handover", "Commodore 128", "address bus between the Z80 and the 8502, and WR while the Z80 is off",
          """The Z80 and the 8502 drive the same sixteen address wires. The 8502's AEC is the Z80's BUSAK through
          U37 (7406, 1 kohm pull-up) and U61 (74LS08): the 8502 comes on and goes off two gates and its own delay
          (40 ns taken) after BUSAK, while the Z80's pads follow the clock edge at once. Given back the bus, the
          chip drives its address against the 8502's for that long. One address line each way: the level in the
          fight, the current, and whether the line switches more than once per hand-over. WR (3.3 kohm pull-up)
          goes only to U31's latch, where any low pulse becomes a bus write: the latch through the grant and back.""",
          "C128 schematic 310378 rev 7A (U37, U61, U31, RP2 1k, RP7 3k3); the 8502's outputs and its AEC delay are "
          "models",
          reading="""The fight is the board's own, with any Z80: what changes is its outcome. The reference driver
          loses to the 8502 until that lets go. The chip's pad holds a low outright; a high it pulls to the level
          given, which at the typical corner is in the middle of TTL's band for the 70 ns or so of the fight, with
          the current given through both drivers. Either way the line changes once, and no strobe is active then.
          WR is let go high and taken up high and the latch does not move.""")
def c128_bus_handover(ctx, corner, arr):
    figs, watched, waves, views = {}, [], {}, {}
    t1, t2 = 30.0, 250.0
    for cpu in ("chip", "nmos"):
        d = Deck(ctx, corner, f"c128_{cpu}")
        if cpu == "chip":
            d.pin(arr, "BUSAK", "busak", 1, [(t1, "rise", 0), (t2, "rise", 1)])
        else:
            d.drive("qb", 1, [(t1 + 10, 0), (t2 + 10, 1)], tr=3)
            nmos_z80(d, "qb", "busak")
        d.c("busak", 10)
        d.ls_in("busak")
        q = d.logic("1-hi(v(busak))", 12)
        d.oc_out(q, "u37", sink=20.0)
        d.r("vcc", "u37", 1000)
        d.c("u37", 15)
        d.gate("aec", "hi(v(u37))", ["u37"], tpd=10)
        en = d.logic("hi(v(aec))", 40)
        for new in (0, 1):                # the Z80's address bit; the 8502 drives the other level
            n = f"a{new}"
            if cpu == "chip":
                d.core(f"i{new}", new, [])
                d.core(f"e{new}", 1, [(t1 + arr.at(corner, "A0", "OE", "rise", "f"), 0), (t2 + arr.at(corner, "A0", "OE", "rise", "r"), 1)])
                d.bi_t(f"p{new}", f"i{new}", f"e{new}")
            else:
                d.add(f"V_i{new} i{new} 0 {new}")
                d.drive(f"e{new}", 1, [(t1 + 10, 0), (t2 + 10, 1)], tr=3)
                d.nmos_out(f"i{new}", f"p{new}", ron=100.0, isat=0.012, kup=0.5e-3 / 1.4 ** 2, en=f"e{new}")
            d.r(f"p{new}", n, 1)
            d.add(f"V_o{new} o{new} 0 {1 - new}")
            d.nmos_out(f"o{new}", n, ron=60.0, isat=0.02, kup=0.5e-3 / 1.4 ** 2, en=en)
            d.c(n, 60)
            d.ls_in(n, 2)
        if cpu == "chip":
            d.add(f"V_w w 0 {d.vdd}")
            d.core("ew", 1, [(t1 + arr.at(corner, "WR", "OE", "rise", "f"), 0), (t2 + arr.at(corner, "WR", "OE", "rise", "r"), 1)])
            d.bi_t("wr", "w", "ew")
            d.r("vcc", "wr", 3300)
            d.c("wr", 15)
            d.ls_in("wr")
            # U31: the latch a low on WR sets (U56's /Q high throughout)
            d.add("Bl6a l6a 0 V = time < 3n ? 1 : 1-v(l3)", "Rl6 l6a l6d 1k", "Cl6 l6d 0 14.43p", "Bl6 l6 0 V = lev(v(l6d))",
                  "Bl3a l3a 0 V = 1-hi(v(wr))*v(l6)", "Rl3 l3a l3d 1k", "Cl3 l3d 0 14.43p", "Bl3 l3 0 V = lev(v(l3d))")
        w = d.run(["busak", "aec", "a0", "a1", "p0", "p1"] + (["wr", "l3"] if cpu == "chip" else []), t2 + 160, tmax=0.1)
        k = "chip" if cpu == "chip" else "NMOS reference"
        tf = t2 + 45                                             # both drive
        view(views, "this chip" if cpu == "chip" else "NMOS Z80", w, t2 - 10, t2 + 150,
             {"BUSAK": "busak", "AEC": "aec", "line, Z80 drives 0": "a0", "line, Z80 drives 1": "a1"})
        judge(views, "this chip" if cpu == "chip" else "NMOS Z80", watch(w, "a1", t1 - 5, t2 + 159, 2, ""), watch(w, "a0", t1 - 5, t2 + 159, 2, ""))
        figs[f"Z80 drives 1 against the 8502's 0: line, V ({k})"] = bench.at(w, "a1", tf)
        figs[f"Z80 drives 0 against the 8502's 1: line, V ({k})"] = bench.at(w, "a0", tf)
        if cpu == "chip":
            figs["current in that fight, mA (driving 1 / driving 0)"] = \
                f"{(bench.at(w, 'p1', tf) - bench.at(w, 'a1', tf)) * 1000:.0f} / {(bench.at(w, 'a0', tf) - bench.at(w, 'p0', tf)) * 1000:.0f}"
            off = bench.crossing(w, "aec", 1.3, False, t2)
            figs["the 8502 is told to let go after the clock edge, ns (and takes 40 more)"] = round(off - t2, 1)
            watched += [watch(w, "a1", t1 - 5, t2 + 159, 2, "address line, Z80 1 and 8502 0"),
                        watch(w, "a0", t1 - 5, t2 + 159, 2, "address line, Z80 0 and 8502 1"),
                        watch(w, "l3", t1 - 5, t2 + 159, 0, "U31's write latch", 0.3, 0.7)]
            judge(views, "this chip", *watched)
            figs["WR let go, lowest, V"] = bench.extremes(w, "wr", t1, t2 + 159)[0]
            waves["address lines handed back to the Z80"] = bench.sample(w, ["a0", "a1", "aec"], t2 - 10, t2 + 150)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views}


# ================================================= Z-80 SoftCard (Apple II)
@scenario("softcard_bus_enable", "Z-80 SoftCard (Apple II)", "the card's bus enable from RFSH and BUSAK",
          """Every buffer of the card onto the Apple's bus, and its DMA request, hang on U1 (74LS00) of RFSH and
          BUSAK from the CPU's pins: the card has the bus only while both are high. In a bus grant that follows an
          opcode fetch RFSH rises and BUSAK falls on one clock edge (census.py): the NAND's output should stay
          high, and for as long as both pins are high it is told to go low, which would enable the buffers and
          pull DMA. RFSH's pad at its earliest, BUSAK's at its latest. Before that, RFSH falling alone, which
          releases the bus once. BUSAK is used on the card only with switch S1-2 closed, for a DMA card in a lower
          slot.""",
          "Microsoft SoftCard rev E schematic (U1 74LS00, U3 74LS32, U2 74LS05, U13 74LS367); the Apple's DMA pull-up "
          "(1 kohm) and capacitance (60 pF) are assumptions",
          reading="""A rising pad passes the TTL threshold before a falling one (chip_same_edge_order), so the two
          pins are both high for the time given. Whether the NAND answers that is the verdict.""")
def softcard_bus_enable(ctx, corner, arr):
    d = Deck(ctx, corner, "softcard")
    t1, t2 = 30.0, 170.0
    d.pin(arr, "RFSH", "rfsh", 1, [(t1, "rise", 0), (t2, "rise", 1)], when="early")
    d.pin(arr, "BUSAK", "busak", 1, [(t2, "rise", 0)], when="late")
    d.c("rfsh", 10)
    d.c("busak", 10)
    d.gate("u1_8", "1-hi(v(busak))*hi(v(rfsh))", ["busak", "rfsh"], tpd=10)
    d.gate("req", "hi(v(u1_8))", ["u1_8"], tpd=10)
    d.gate("u1_6", "1-hi(v(req))", ["req", "req"], tpd=10)
    q = d.logic("1-hi(v(u1_6))", 12)
    d.ls_in("u1_6")
    d.oc_out(q, "dma", sink=25.0)
    d.r("vcc", "dma", 1000)
    d.c("dma", 60)
    d.gate("dmab", "hi(v(dma))", ["dma"], tpd=12)
    d.gate("act", "1-(1-hi(v(req)))*(1-hi(v(dmab)))", ["req", "dmab"], tpd=10)
    w = d.run(["rfsh", "busak", "u1_8", "req", "dma", "act"], t2 + 130, tmax=0.1)
    a, b = bench.crossing(w, "rfsh", 1.3, True, t2), bench.crossing(w, "busak", 1.3, False, t2)
    figs = {"RFSH and BUSAK both high for, ns": round(b - a, 1),
            "U1's output during that, lowest, V": bench.extremes(w, "u1_8", t2, t2 + 129)[0],
            "buffer enable (high: off) during that, lowest, V": bench.extremes(w, "act", t2, t2 + 129)[0],
            "DMA line during that, lowest, V": bench.extremes(w, "dma", t2, t2 + 129)[0]}
    views = {}
    view(views, "a bus grant", w, t2, t2 + 70, {"RFSH": "rfsh", "BUSAK": "busak", "U1 output": "u1_8", "buffer enable": "act"})
    return {"figures": figs, "views": views,
            "watch": [watch(w, "u1_8", t1 - 5, t2 + 129, 1, "U1 pin 8, NAND of RFSH and BUSAK"),
                      watch(w, "act", t1 - 5, t2 + 129, 1, "buffer enable"),
                      watch(w, "dma", t1 - 5, t2 + 129, 1, "Apple's DMA line")],
            "waves": {"RFSH rising as BUSAK falls": bench.sample(w, ["rfsh", "busak", "u1_8", "act"], t2, t2 + 70)}}


# ============================================== for the results page and site
# Where each machine's circuit was read (glitch/README.md says how far each
# drawing could be trusted).
SCHEMATICS = {
    "ZX81": [("Sinclair circuit diagram", "https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX81/Service%20and%20Assembly%20Manual/ZX81%20Circuit%20Diagram.gif"),
             ("service manual", "https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZX81_ServiceManualAndAssemblyInstructions.pdf")],
    "ZX Spectrum Issue 2": [("circuit diagram, issue 2", "https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/"),
                            ("service manual", "https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf")],
    "ZX Spectrum Issue 3": [("circuit diagrams, issues 3 and 3B", "https://k1.spdns.de/Vintage/Sinclair/82/Sinclair%20ZX%20Spectrum/Circuit%20Diagrams/"),
                            ("service manual", "https://spectrumcomputing.co.uk/pub/sinclair/technical-docs/ZXSpectrum48K_ServiceManual.pdf")],
    "ZX Spectrum 128K": [("circuit diagrams (I. Worsley's redraw)", "https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/Circuit%20Diagrams/"),
                         ("the ZX8401 reconstructed (J. L. Novellon), not Mullard's", "https://trastero.speccy.org/cosas/JL/pcf1306p/PCF1306P.html"),
                         ("service manual", "https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B%20128K/Repair/")],
    "ZX Spectrum +2A": [("circuit diagram, +2A / +3", "https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Circuit%20Diagrams/XL/"),
                        ("Amstrad service manuals, +2A / +3 and the +2B / +3B amendment", "https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum%2B2A%2C%20%2B2B/Repair/Service%20Manuals/")],
    "MSX (Philips VG8020)": [("Philips VG 8020/00 service manual", "https://archive.org/details/philipsvg8020sm")],
    "Amstrad CPC464": [("Amstrad service manual, 1985", "https://archive.org/details/Amstrad_CPC464_Service_Manual_1985_Amstrad_Consumer_Electronics")],
    "TRS-80 Model I": [("Technical Reference Handbook, 2nd edition", "https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_2nd_1982_Radio_Shack"),
                       ("1st edition (sheet 1)", "https://archive.org/details/TRS-80_Micro_Computer_Technical_Reference_Handbook_1st_1978_Radio_Shack")],
    "Luxor ABC 80": [("Luxor service manual, circuit diagram on p. 51", "https://www.abc80.net/archive/luxor/ABC80/ABC80-servicemanual.pdf")],
    "NEC PC-8801": [("the trace in \"PC-8801 N88-BASIC\" (Shuwa), not NEC's drawing", "https://archive.org/details/PC-8801N88-BASIC")],
    "Sharp X1": [("CZ-800C schematic", "https://eaw.app/sharpx1-manuals")],
    "Commodore 128": [("schematic 310378 rev 7A", "http://www.zimmers.net/anonftp/pub/cbm/schematics/computers/c128/"),
                      ("Programmer's Reference Guide, ch. 16", "https://www.pagetable.com/docs/Commodore%20128%20Programmer's%20Reference%20Guide.pdf")],
    "Z-80 SoftCard (Apple II)": [("rev E schematic", "https://mirrors.apple2.org.za/Apple%20II%20Documentation%20Project/Interface%20Cards/Z80%20Cards/Microsoft%20SoftCard/")],
}

# Each scenario in a few words for the results page and the site: the name on
# its tab, the question, and the answer the simulation gave (figures are the
# range over tt, ss and ff). The long form is each scenario's `what` and
# `reading`.
NOTES = {
    "chip_data_release": (
        "Data pad let go",
        "Does a data pad drive the next value before it lets go?",
        "Yes, for 1.4 to 3.8 ns: the pin moves 0.5 to 0.6 V at 30 pF and floats there, half a clock after WR has "
        "risen. No logic level is reached."),
    "chip_address_takeup": (
        "Address taken up",
        "Is the old address driven first when the address pads turn on?",
        "No: the address is at the pad 0.1 to 4.2 ns before its enable, and the pin moves under 0.1 V."),
    "chip_strobe_grant": (
        "Strobes in a bus grant",
        "Do MREQ, IORQ, RD and WR dip when they are let go and taken back?",
        "No: let go high and taken up high, the pin stays at the supply."),
    "chip_busak_release": (
        "BUSAK against the bus",
        "Does BUSAK say \"the bus is yours\" while a bus pad still drives?",
        "No: BUSAK is low 0.8 to 2.4 ns after the last pad has let go."),
    "chip_clock_slow_edge": (
        "Slow, noisy CLK",
        "Can a slow or noisy CLK edge clock the core twice?",
        "No: one core clock per edge at 30 ns to 2 µs with 0.3 V of noise. The pad's hysteresis is 0.30 to 0.35 V."),
    "chip_same_edge_order": (
        "Two pins, one edge",
        "Two pins change on one clock edge in opposite directions: which gets there first?",
        "The rising one, by 4 to 8 ns at equal loads: both are high that long, and never both low."),
    "zx81_clock": (
        "Clock",
        "Does TR2's clock stage give the core one clock per edge?",
        "Yes: full swing, 14 ns rise."),
    "zx81_halt_nmi_wait": (
        "HALT into NMI",
        "HALT's edge reaches the NMI line through C1 and TR1 while the ULA holds it low: a second edge on NMI?",
        "Yes: NMI is lifted to 1.7 to 2.8 V for 19 to 36 ns and the pad follows. The core takes no second NMI: "
        "no clock edge sees so short a high (checked on the RTL). Fix: a diode and 1 kΩ in HALT; 150 Ω in series "
        "or a Schmitt pad is not enough."),
    "spectrum_clock": (
        "Clock",
        "One core clock per edge from TR3, also while the ULA holds the clock?",
        "Yes: full swing, 8 ns rise."),
    "spectrum_data_bus": (
        "Data bus",
        "Behind R1-R8: extra switching as a write ends, or a wrong level against the video RAM?",
        "No. With the RAM driving 0 against the chip's 1 the ULA reads 0.6 to 0.9 V (0.2 V with an NMOS Z80), "
        "6 to 9 mA through the resistor."),
    "spectrum_upper_ram": (
        "Upper RAM",
        "MREQ, RD and A15 change on one clock edge: a sliver on RAS, the address select or CAS?",
        "No: RAS switches twice a fetch, the select and CAS once. The select follows RAS by 26 to 29 ns, CAS "
        "the select by 44 to 50 ns."),
    "spectrum_nmi_release": (
        "NMI let go",
        "NMI rises slowly on its 10 kΩ pull-up; MREQ falling on the next track pulls it back: a second NMI?",
        "Yes, from 2 pF between the tracks (a window of 8 to 12 ns of release timing, typical and fast corners); "
        "never at 1 pF. An NMOS Z80, its NMI input rebuilt from the die's netlist with assumed sizes, does so "
        "only from 4 pF up. The coupling is a guess. Fix: a Schmitt pad on NMI, or 2.2 kΩ in the pull-up's place."),
    "spectrum128_ay": (
        "Sound chip's BDIR",
        "RD reaches BDIR through R124, and the PAL pulls it down one delay late: a BDIR pulse after every "
        "register read?",
        "Yes: BDIR goes to 3.4 to 5.0 V, over 2.0 V for 15 to 20 ns (under 1.7 V with the NMOS reference), and "
        "rests at 0.8 V. What the AY does with it is not known. No fix removes it: 150 Ω in series plus a diode "
        "and 1 kΩ in RD keeps it under 2.0 V, as an NMOS Z80 does."),
    "abc80_clock": (
        "Clock",
        "Does the 7474 with its 330 Ω pull-up give the core one clock per edge?",
        "Yes: 0.3 V to the supply, 22 to 24 ns rise."),
    "abc80_ram_strobes": (
        "RAM strobes",
        "MREQ rises and RFSH falls on one clock edge, and both reach the gate that makes RAS: a RAS pulse after an opcode from ROM?",
        "No. With typical gates refresh reaches that gate 7 to 9 ns after MREQ has left it. With a slow 74LS04 and a "
        "fast 74LS132 the two overlap by 1 to 3 ns, which is too short for the gate to pass. RAS and CAS switch as "
        "often as they should."),
    "abc80_nmi": (
        "NMI from V-sync",
        "The 50 Hz tick reaches NMI through 2.2 µs of RC and a Schmitt gate: one NMI per field?",
        "Yes: the gate takes the pin from rail to rail in about 1 ns, 1.6 to 2.4 µs after the sync's edge. No pull-up "
        "lifts this line, so a neighbouring track has nothing slow to pull back."),
    "abc80_sound_latch": (
        "Sound latch",
        "The sound latch is clocked by a decode of IORQ and WR as the write ends: is the data still there?",
        "Yes: for 135 to 138 ns after the latch's clock, which needs 5."),
    "msx_inta_decode": (
        "Interrupt acknowledge",
        "IORQ and M1 rise on one clock edge and M1 passes a buffer: does the I/O decoder pulse?",
        "No: IORQ is high 1 to 9 ns before M1's copy, and no select moves."),
    "cpc464_expansion_line": (
        "Expansion cable",
        "IORQ runs unbuffered down a ribbon cable: do reflections cross the threshold twice?",
        "No: it over- and undershoots to -0.5 and 6.1 V and switches once per edge."),
    "cpc464_printer_latch": (
        "Printer latch",
        "The latch is clocked two gates after the write ends: is the data still there?",
        "Yes: for 66 to 69 ns after the latch's clock. The latch needs 5."),
    "trs80_halt_nmi": (
        "HALT into NMI",
        "HALT drives the CPU's own NMI through two gates: any extra edge?",
        "No: NMI follows HALT by about 27 ns, once each way."),
    "trs80_port_ff_latch": (
        "Port FF latch",
        "The latch is clocked three gates after the write ends: is the data still there?",
        "Yes: for 205 to 209 ns after the latch's clock. The latch needs 5."),
    "pc8801_dma_handover": (
        "MREQ to the 8257",
        "MREQ is let go to the DMA controller and taken back: does it dip while nobody drives it?",
        "No: it stays at the supply, and the buffer behind it shows only the 8257's own pulse."),
    "x1_dram_strobes": (
        "DRAM strobes",
        "MREQ rises as RFSH falls on one clock edge: a sliver on RAS or on the CAS flip-flops' preset?",
        "No: both switch as often as the fetch asks, and the preset stays at 0 V through the refresh."),
    "c128_bus_handover": (
        "Bus hand-over",
        "The Z80 and the 8502 share the address bus through BUSAK and AEC: a line switching twice, or a false write?",
        "No: each line changes once. Taking the bus back, the chip drives against the 8502 for about 70 ns "
        "(11 to 20 mA); WR and the write latch do not move."),
    "softcard_bus_enable": (
        "Bus enable",
        "RFSH rises as BUSAK falls on one clock edge: does the NAND of the two turn the card's buffers on?",
        "No: both are high for 1.7 to 3.7 ns, and the NAND does not answer."),
    "spectrum2_clock": (
        "Clock, as built",
        "TR3 is turned on through a diode and off through 3.3 kΩ: one core clock per edge?",
        "Yes, one per edge, but late and lopsided: the pin rises in 44 to 48 ns and the clock's high lasts "
        "121 to 129 ns of 143 with a weak ULA output, 74 to 80 ns with a strong one (the Z80A asks 30 ns and "
        "110 ns). That is the transistor model's storage time, not a measured ZTX313. Sinclair's "
        "modification, the tab Clock, removes it."),
    "spectrum2_rfsh_ras": (
        "RFSH onto RAS",
        "RFSH is tied to the lower RAM's RAS through 330 Ω: can the ULA still pull RAS low against the chip's pad?",
        "It depends on the ULA, and that is not published. If its RAS output sinks 30 mA: yes, 0.3 to 0.5 V. "
        "If only 12 mA: RAS stays at 0.9 to 1.5 V at the typical and fast corners against the pad's 9 to 13 "
        "mA, where an NMOS Z80 lets it under 0.8 V after 60 to 110 ns. Fix: a diode and 1 kΩ in RFSH."),
    "spectrum_iorq_gate": (
        "IORQ gate",
        "TR6 holds the ULA's IORQ high from A0 while the IORQ pin pulls it down through R27: does it stay high at "
        "an odd port?",
        "Yes: 3.8 to 4.8 V at the ULA (2.4 to 3.3 V with the NMOS reference), the IORQ pin sinking 7 to 10 "
        "mA; at an even port it follows, once each way. With issue 2's diode 3.4 to 4.6 V, and the +12 V rail "
        "feeds 1.5 mA back through the A0 pad, lifting the pin 0.03 to 0.11 V over its supply."),
    "spectrum128_upper_ram": (
        "Upper RAM",
        "The ZX8401 makes CAS from MREQ, RD, A15 and a delayed MREQ: a sliver on RAS or CAS?",
        "No: RAS falls and rises twice, CAS once. CAS follows RAS by 65 to 75 ns with C103 and by 37 to 40 ns "
        "without; the row address stays 47 to 55 ns, or 18 to 20 ns. All with 10 ns "
        "taken for each gate inside the ZX8401."),
    "plus2a_clock": (
        "Clock",
        "One core clock per edge from the gate array through R45?",
        "Yes: full swing, 4 to 8 ns rise."),
    "plus2a_int_wait": (
        "INT and WAIT",
        "The gate array pulls INT and WAIT low through diodes: a low enough level, and one edge each way?",
        "Yes for this chip, one edge each way. INT rests at 0.57 V, WAIT at 0.83 to 0.89 V: over a TTL low of "
        "0.8 V, and the pad reads a low up to 1.4 V. Let go, INT is seen high after 25 to 32 ns on its 10 kΩ."),
    "plus2a_printer_latch": (
        "Printer latch",
        "IC14 takes the data bus when the gate array's strobe ends, after the write: is the data still there?",
        "Yes: the latch's clock comes 43 to 58 ns after the clock edge that ends the write and the data stays "
        "another 99 to 102 ns; the latch needs 5. When the strobe ends is assumed, it is not on the drawing."),
}
# scenarios that try a remedy on another one's circuit: not this chip on this board
# what a reader should know of a board before its circuits: which build, what was not read from a drawing
ABOUT = {
    "ZX Spectrum Issue 2": "As built, and with Sinclair's \"mandatory modification\", which makes its clock stage issue 3's. "
                           "Boards with the 5C102 ULA and its added 74LS00 are not simulated.",
    "ZX Spectrum Issue 3": "Issue 3B is the same on every net here; issues 4A and 4B differ by C64 (180 pF). Issue 6A "
                           "with a Ferranti ULA is this board with the 128K's upper RAM circuit.",
    "ZX Spectrum 128K": "Its clock stage has 100 pF more on TR3's base (C129) and is not simulated. What is inside the "
                        "ZX8401 is a third party's reconstruction. The grey +2 (Z70500) is this board with a 74HCU04 "
                        "and 47 ohm in the clock, which the chip's pad takes cleanly.",
    "ZX Spectrum +2A": "Board Z70830, the +3's without the disk parts; the +2B (Z70833) is the same on these nets. The data bus "
                       "split, the paging latches, the RAM's strobes and the sound chip's control are inside the gate array: "
                       "what the CPU's pins meet there is not published.",
}
ABOUT["Luxor ABC 80"] = ("The RAM's write strobe, the video RAM's switch between the CPU and the picture, the keyboard "
                         "PIO's interrupt and the bus connector's drivers are not simulated.")
for _n, (_tab, _ask, _answer) in NOTES.items():
    ALL[_n]["tab"], ALL[_n]["ask"], ALL[_n]["answer"] = _tab, _ask, _answer
assert set(NOTES) == set(ALL), set(NOTES) ^ set(ALL)
# the order the results are listed in: a board's own variant of a circuit beside the one it replaces
for _n, _prev in (("spectrum2_clock", "spectrum_clock"), ("plus2a_clock", "spectrum2_clock"),
                  ("spectrum_iorq_gate", "spectrum_data_bus"), ("spectrum128_upper_ram", "spectrum_upper_ram"),
                  ("spectrum2_rfsh_ras", "spectrum128_upper_ram"), ("spectrum128_ay", "spectrum_nmi_release"),
                  ("plus2a_int_wait", "spectrum128_ay"), ("plus2a_printer_latch", "plus2a_int_wait"),
                  ("chip_same_edge_order", "chip_clock_slow_edge")):
    _names = [x for x in ALL if x != _n]
    _names.insert(_names.index(_prev) + 1, _n)
    ALL = {x: ALL[x] for x in _names}
