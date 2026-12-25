#!/usr/bin/env python3
"""scenarios.py - the circuits run.py simulates.

Each scenario builds one or more decks (bench.Deck), runs them at a corner
and returns what it watched. Board circuits are from the machines' own
schematics (circuits/README.md lists the drawings and what could not be read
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


def scenario(name, machine, title, what, source, expect="clean", reading=None, wired=None, own=False, says=None):
    """machine: the board the circuit is on, or several that have the same circuit, part for part (the
    first is the one whose drawing is quoted; the others are in "also"). wired: the verdict expected with the
    leads' and tracks' parasitics in (bench.WIRING), where it is not `expect`; own: the scenario is about
    parasitics and has its own, so it is not run a second time with them; says: what a verdict is called on
    the site where "extra edge" and "runt" would be the wrong words, {"double": ..., "runt": ...}"""
    def reg(fn):
        on = [machine] if isinstance(machine, str) else list(machine)
        ALL[name] = {"fn": fn, "machine": on[0], "title": title, "what": " ".join(what.split()),
                     "source": " ".join(source.split()), "expect": expect, "expect_wired": wired or expect}
        if own:
            ALL[name]["own"] = True
            del ALL[name]["expect_wired"]
        if on[1:]:
            ALL[name]["also"] = on[1:]
        if reading:
            ALL[name]["reading"] = " ".join(reading.split())
        if says:
            ALL[name]["says"] = says
        return fn
    return reg


def watch(w, node, t0, t1, expect, what, lo=VIL, hi=VIH):
    """One watched node from t0 to t1: should switch `expect` times. Where it does not do as it should is
    flagged in w (flag), for the plots."""
    sw = bench.switches(w, node, t0, t1, lo, hi)
    mn, mx = bench.extremes(w, node, t0, t1)
    v = "clean"
    if len(sw) > expect:
        v = "double"
    elif expect == 0 and mn < hi and mx > lo:      # holds, but not on its side of both levels
        v = "runt"
    if v != "clean":
        for a, b in (away(w, node, t0, t1, lo, hi, sw) if expect == 0 else extra(sw, expect)):
            flag(w, a, b, node, ("leaves the level it should hold" if expect == 0 else "a pulse too many" if b > a else "an edge too many"), what)
    return {"what": what, "expect": expect, "switched_at": sw, "min_V": mn, "max_V": mx, "verdict": v}


def away(w, node, t0, t1, lo, hi, sw):
    """For a node that should hold its level: the spans [(from, to)] in which it is not on its side of both
    levels. One it has not come back from by t1 (a pin left floating, a line that rests just off its level)
    ends where the node has settled: within 0.1 V of where it is at t1."""
    t, v = bench.window(w, node, t0, t1)
    home, a, out = None, None, []
    for x, y in zip(t, v):
        if home is None:
            home = 1 if y > hi else 0 if y < lo else None
            if home is None:
                continue
        off = y < hi if home else y > lo
        if off and a is None:
            a = x
        elif not off and a is not None:
            out.append((a, x))
            a = None
    if home is None:
        return [(t[0], t[0])]
    if a is not None:
        out.append((a, max([a] + [x for x, y in zip(t, v) if abs(y - v[-1]) > 0.1])))
    return out


def extra(sw, expect):
    """For a node that should switch `expect` times and did more often: the pulses that are too many, taken
    to be the shortest ones [(from, to)]; a single edge left over is a point."""
    sw, out = list(sw), []
    while len(sw) > expect:
        if len(sw) == 1:
            out.append((sw[0], sw[0]))
            break
        i = min(range(len(sw) - 1), key=lambda i: sw[i + 1] - sw[i])
        out.append((sw[i], sw[i + 1]))
        del sw[i:i + 2]
    return sorted(out)


def flag(w, a, b, node, note, what=""):
    """From a to b ns of the run w (b None: the moment a) something is not as it should be: every view that
    plots from w shades it, if the view's verdict is not clean, and says of the signal that is `node` there:
    `note` ("WAIT: still low when ..."). what: the node's name for a view that does not plot it."""
    w.setdefault("#flags", []).append((a, a if b is None else b, node.lower(), note, what))


def timed(w, what, ok, a, b, node, note, bad="double"):
    """A check that is not a count of edges (a level at the moment something looks at it, a hold time): its
    watch() result, `bad` if not ok, and then flagged from a to b ns of w (flag)."""
    if not ok:
        flag(w, a, b, node, note, what)
    return {"what": what, "expect": 0, "switched_at": [], "min_V": 0.0, "max_V": 0.0, "verdict": "clean" if ok else bad}


def view(views, label, w, t0, t1, traces):
    """One selectable plot of the site's figure: {the name a signal is shown by (and drawn by in circuits.py):
    its node} of w from t0 to t1 ns. A second call with the same label adds another deck's traces to it."""
    v = views.setdefault(label, {"t0": t0, "traces": {}})
    src = v.setdefault("from", {}).setdefault(id(w), (w, t0, t1, {}))
    src[3].update({node.lower(): name for name, node in traces.items()})
    for name, node in traces.items():
        v["traces"][name] = bench.sample(w, [node], t0, t1, n=1500)[node]


def settle(views, verdict):
    """The views' marks, once every check of the scenario has run: what was flagged in the runs a view plots
    from, in the view's own ns, [[from, to, the signal it shows on (or the watched node's own name, if the view
    does not plot it), what is wrong with it there]]. A view whose verdict (its own, or the scenario's) is clean
    has none. Returns the labels of the views that are not clean and have none: what
    was found is then not in the stretch they show."""
    bare = []
    for label, v in (views or {}).items():
        marks = set()
        for w, t0, t1, names in v.pop("from", {}).values():
            for a, b, node, note, what in w.get("#flags", []):
                if b >= t0 and a <= t1:
                    marks.add((round(max(a, t0) - v["t0"], 2), round(min(b, t1) - v["t0"], 2), names.get(node) or what, note))
        if (v.get("verdict") or verdict) == "clean":
            continue
        if marks:
            v["marks"] = [list(m) for m in sorted(marks)]
        else:
            bare.append(label)
    return bare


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


# When an NMOS Z80A's strobes move after its clock edge, for the circuits that are a race against that edge:
# Zilog gives the latest only (MREQ 85 ns, WR 80 ns, M1 100 ns) and no earliest. Half the latest is taken, which
# is an assumption: parts were faster and slower than that. Its WAIT input is judged twice. As the datasheet
# asks: at a TTL level 70 ns before the falling clock edge (the setup time), which is what Zilog promises. And
# as a typical part is taken to behave: the input switches at 1.4 V (the threshold nmi_release_nmos takes too)
# and is read at the edge itself; a part needs some time before the edge, how much is not published.
NMOS_AFTER = {"MREQ": 42.0, "WR": 40.0, "M1": 50.0}
NMOS_WAIT_SETUP = 70.0
NMOS_VTH = 1.4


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
          0.8 - 2.0 V band. With the lead and the track in the way the 30 pF at their far end swing past
          where they settle: the line peaks at 0.9 V (typical) and 1.2 V (fast) and comes to rest 0.6 to
          1.0 V from its rail, inside the band at 30 pF as well; a bare pin then peaks at 1.5 to 2.4 V, past
          the band at the fast corner. Nothing reads the bus then.""",
          wired="runt")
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
            seen = watch(w, "pin", t1 - 2, t1 + 49, 0, f"data pin at {load} pF, held {'low' if up else 'high'}")
            judge(views, f"{load} pF", seen)                # each load's button says what that load shows;
            if load == 30:                                  # the verdict is the 30 pF of a bus with something on it
                watched.append(seen)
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


def die_rails(d, lead, cdie=200.0):
    """The die's ground and supply behind `lead` nH each (its leads, together), with cdie pF between them on the
    die; the core's supply and the pads' tie-offs ride on the die's ground. Returns the pads' rail= argument.
    The pads' own models need two things once their rails move (bench.py): the rail capacitors as plain ones,
    and the clamp from 30 mV outside each rail that the slow corner always has."""
    d.own_rails = d.clamp = True
    damp = bench.WIRING["damp"]
    d.add(f"L{d.uid()} gdie 0 {lead}n", f"R{d.uid()} gdie 0 {damp}", f"L{d.uid()} vdie dvdd {lead}n", f"R{d.uid()} vdie dvdd {damp}",
          f"C{d.uid()} vdie gdie {cdie}p", f"V_cvdd cvdd gdie {d.vdd}", "V_clo clo gdie 0", f"V_chi chi gdie {d.vdd}")
    return {"VDD": "cvdd", "DVDD": "vdie", "VSS": "gdie", "DVSS": "gdie", "lo": "clo", "hi": "chi"}


@scenario("chip_ground_bounce", "chip", "ground bounce: the address pads switching through the die's ground pads",
          """When the address bus changes, its pads discharge their tracks through the chip's ground at once,
          and the die's ground lifts against the board's for a few nanoseconds; a pad that is holding a line
          low lifts with it, and every input pad sees its pin through a ground that has moved. The die has
          three ground pads and three supply pads for its pad ring. Two ways of bringing them out: each on a
          lead of its own to a ground plane (15 nH each, 5 nH together), or joined on an adapter into the one
          ground pin and the one supply pin a 40-pin Z80 socket has (10 nH more: 15 nH). Eight pads and
          sixteen (the whole address bus) fall together into 50 pF and two TTL inputs each, and rise together
          60 ns later. Beside them: a pad holding low, a pad holding high, the CLK pad with its pin at the
          two levels Zilog allows a clock (0.45 V, and 0.6 V under the supply), and a plain input pad with
          its pin at a TTL low (0.4 V) and at a weak TTL high (2.4 V). Every signal pin is behind its own
          lead and 6 cm of track.""",
          "the chip (three DVSS and three DVDD pads, librelane/slots/slot_0p5x0p5.yaml); no board. The leads are "
          "estimates (bench.WIRING), and so are the 200 pF between the die's rails",
          expect="double", own=True,
          reading="""Each ground pad on its own lead (5 nH together): the die's ground moves 0.3 to 0.9 V against the
          board's with eight pads and 0.4 to 1.4 V with sixteen. A line the chip holds low lifts with it, to
          0.7 V at most with eight pads; with sixteen to 1.2 V at the fast corner, where an input resting at
          2.4 V is also read low for 1.5 ns. The clock is not touched. Joined into one socket pin (15 nH):
          0.5 to 1.5 V with eight pads (at the fast corner the input at 2.4 V is misread) and 0.8 to 2.3 V with
          sixteen. With sixteen the line held low lifts
          to 1.5 V (typical) and 2.5 V (fast) for a few nanoseconds, the input at 2.4 V is read low for 2 to
          3 ns at both, and at the fast corner, as the sixteen rise while the CLK pin is at 0.45 V, the
          die's ground dips 1.6 V and the core gets a clock pulse of 0.9 ns that was never on the pin. The
          slow corner is clean throughout. An input at 2.4 V is the worst a TTL output may give; on a
          pull-up it rests at the supply, where none of this reaches it. The address pads have paths from
          both clock edges (arrivals.json), so the clock may be low when they switch. Sixteen pads the same
          way at once is the worst an address bus does, and what moves the result most are the two
          estimates: the inductance of the ground's path and the capacitance between the die's rails.""")
def chip_ground_bounce(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t0 = 20.0
    for n in (8, 16):
        for lead in (5, 15):
            k = f"{n} pads, {lead} nH"
            d = Deck(ctx, corner, f"bounce_{n}_{lead}")
            d.wiring = dict(bench.WIRING)
            rail = die_rails(d, lead)
            d.core("a", 1, [(t0, 0), (t0 + 60, 1)], ref="gdie")
            for i in range(n):
                d.bi_t(f"b{i}", "a", "hi", rail=rail)
                d.c(f"b{i}", 50)
                d.ls_in(f"b{i}", 2)
            for node, lv in (("qlow", 0), ("qhigh", 1)):
                d.core(f"c{node}", lv, [], ref="gdie")
                d.bi_t(node, f"c{node}", "hi", rail=rail)
                d.c(node, 30)
                d.ls_in(node, 2)
            ins = []
            for cell, nm, levels in ((IN_S, "CLK pad", ((0.45, "its highest low, 0.45 V"), (d.vio - 0.6, "its lowest high, 0.6 V under the supply"))),
                                     (IN_C, "plain input pad", ((0.4, "a TTL low, 0.4 V"), (2.4, "a weak TTL high, 2.4 V")))):
                for v, lv in levels:
                    pin, y = f"i{len(ins)}", f"y{len(ins)}"
                    d.pwl(pin + "s", [(0, v)])
                    d.r(pin + "s", pin, 30)                    # the TTL output that holds it
                    d.c(pin, 15)
                    d.in_pad(cell, pin, y, rail=rail)
                    ins.append((f"v({y},gdie)", f"{nm}'s core side, pin at {lv}"))
            tend = t0 + 130
            w = d.run(["gdie", "vdie", "b0", "qlow", "qhigh"] + [x for x, _ in ins], tend)
            lo, hi = bench.extremes(w, "gdie", t0 - 5, tend)
            figs[f"die ground against the board's, lowest / highest, V ({k})"] = f"{lo:.2f} / {hi:.2f}"
            figs[f"the pad holding low, highest, V ({k})"] = bench.extremes(w, "qlow", t0 - 5, tend)[1]
            figs[f"the pad holding high, lowest, V ({k})"] = bench.extremes(w, "qhigh", t0 - 5, tend)[0]
            seen = [watch(w, "qlow", t0 - 5, tend, 0, f"a pad holding low ({k})"), watch(w, "qhigh", t0 - 5, tend, 0, f"a pad holding high ({k})")]
            half = d.vdd / 2
            seen += [watch(w, x[2:-1], t0 - 5, tend, 0, f"{what} ({k})", half - 0.5, half + 0.5) for x, what in ins]
            watched += seen
            view(views, k, w, t0 - 10, tend, {"a switching pin": "b0", "die ground": "gdie", "pad holding low": "qlow",
                                              "pad holding high": "qhigh", "core clock, pin low": ins[0][0][2:-1],
                                              "plain input, pin at 2.4 V": ins[3][0][2:-1]})
            judge(views, k, *seen)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "16 pads, 15 nH"}


@scenario("chip_neighbour_pins", "chip", "crosstalk: an input resting on a pull-up beside two outputs that fall together",
          """Three of the Z80's inputs sit between outputs on the package and often on the board: NMI between INT
          and HALT, WAIT between BUSAK and BUSRQ, CLK between A15 and D4. An input that rests on a pull-up is
          held only by that resistor, and a neighbour's falling edge pulls it down through the capacitance
          between the tracks and, at the chip's end, through their mutual inductance as well. Two outputs
          fall together, each behind 75 nH of lead and track into 30 pF and two TTL inputs; between them an
          input pad on 15 pF with a pull-up of 10 kohm (NMI on a Spectrum) or 1 kohm (the ZX80's WAIT).
          Coupling to each neighbour: 3 pF and a coupling factor of 0.3 (tracks side by side for 6 cm, and
          the package), or 8 pF and 0.4 (15 cm). Counted on the input pad's core side, which should not move.""",
          "the chip; no board. The couplings are estimates: 0.5 pF/cm between neighbouring tracks on a two-layer board",
          own=True)
def chip_neighbour_pins(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t0 = 30.0
    L = bench.WIRING["l_pkg"] + bench.WIRING["l_track"]
    for r, rn in ((10000, "10 kΩ"), (1000, "1 kΩ")):
        for cm, kk, cn in ((3, 0.3, "6 cm"), (8, 0.4, "15 cm")):
            k = f"{rn}, {cn}"
            d = Deck(ctx, corner, f"xtalk_{r}_{cm}")
            d.wiring = None                                     # the leads are this scenario's own, coupled
            d.core("a", 1, [(t0, 0)])
            d.add(f"L_v pv v {L}n", f"R{d.uid()} pv v {bench.WIRING['damp']}")
            for i in (0, 1):
                d.bi_t(f"pa{i}", "a", "hi")
                d.add(f"L_a{i} pa{i} ba{i} {L}n", f"R{d.uid()} pa{i} ba{i} {bench.WIRING['damp']}", f"K{d.uid()} L_a{i} L_v {kk}")
                d.c(f"ba{i}", 30)
                d.ls_in(f"ba{i}", 2)
                d.c(f"ba{i}", cm / 2, "v")                      # the tracks' capacitance, half at each end
                d.c(f"pa{i}", cm / 2, "pv")
            d.r("vcc", "v", r)
            d.c("v", 15)
            d.in_pad(IN_C, "pv", "y")
            w = d.run(["ba0", "pv", "v", "y"], t0 + 100)
            figs[f"the input's pin, lowest, V ({k})"] = bench.extremes(w, "pv", t0 - 5, t0 + 99)[0]
            figs[f"its line on the board, lowest, V ({k})"] = bench.extremes(w, "v", t0 - 5, t0 + 99)[0]
            half = d.vdd / 2
            watched.append(watch(w, "y", t0 - 5, t0 + 99, 0, f"the input pad's core side ({k})", half - 0.5, half + 0.5))
            view(views, k, w, t0 - 10, t0 + 80, {"a neighbour": "ba0", "input, at the pin": "pv", "input, on the board": "v", "input pad, core side": "y"})
            judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "10 kΩ, 15 cm"}


ZX80 = "ZX80"
ZX80_T = 1000 / 3.25


@scenario("zx80_clock", ZX80, "clock from two 74LS05 outputs on R20 330 ohm",
          """The ZX80 has no ULA and, unlike the ZX81, no transistor in its clock: IC18 halves 6.5 MHz, and two
          open-collector outputs of a 74LS05 wired together pull the CPU's clock low, 15 mA between them. R20
          330 ohm to +5 V makes the rising edge. Nothing else is on the net: the expansion connector gets
          the flip-flop's own output. Into the chip's CLK pad with 15 pF of track: the levels, the edges, and
          whether the core's clock switches once per edge.""",
          "Sinclair ZX80 circuit diagram (IC18 74LS74 pin 8, IC15 74LS05 pins 10 and 12, R20 330), checked against Grant "
          "Searle's redrawing. An open-collector output is a model: 35 ohm when on")
def zx80_clock(ctx, corner, arr):
    def build(d):
        d.oc_out("q", "clk", 17.5)
        d.r("vcc", "clk", 330)
    return stage_clock(ctx, corner, "zx80_clock", ZX80_T, [("as drawn", build)])


@scenario("zx80_reset", ZX80, "RESET on a bare 220 kohm and 1 uF",
          """R21 220 kohm to +5 V and C10 1 uF to ground, with nothing else on the pin but the expansion
          connector: no diode, no switch, no gate. The ramp, shortened to 20 us, with a 3.25 MHz sine of 0.3 V
          peak to peak between the board and the pad; the Schmitt pad's core side should rise once.""",
          "Sinclair ZX80 circuit diagram (R21 220K, C10 1 uF, CPU pin 26); the noise is an assumption")
def zx80_reset(ctx, corner, arr):
    return rc_reset(ctx, corner, "zx80_reset", ZX80_T)


@scenario("zx80_load_pulse", ZX80, "the video shift register's load pulse against MREQ as an opcode fetch ends",
          """The picture is clocked out by the CPU fetching it. IC18's Q-bar output is the CPU's clock, through the
          two 74LS05 outputs on R20; its Q output, through C11 47 pF onto R25 470 ohm, makes a pulse of some
          20 ns at every rising clock edge. IC16 lets that pulse load the video shift register IC9 when MREQ is
          high: true as T1 begins, when the pattern of the last character is waiting. As T3 begins the same
          pulse comes with MREQ still low, and MREQ rises from that very edge. The board counts on the CPU
          being slow: its clock is one flip-flop output, one inverter and the pull-up's rise behind the pulse,
          and the CPU's own delay comes on top. A CPU that raises MREQ before the pulse has died would load
          the shift register in the middle of a character, and set the latch for inverse video by the same
          pulse through IC11. MREQ's pad at its earliest; with typical parts (Q-bar falls 12 ns after Q rises,
          the inverter lets go in 8 ns) and fast ones (6 and 5 ns). Tried as fixes on MREQ: 150 ohm in series,
          a diode and 1 kohm, and both.""",
          "Sinclair ZX80 circuit diagram (IC18 pins 8 and 9, IC15 pins 10 to 13, R20, C11, R25, IC16 74LS10 pins 8 to 11, IC9 "
          "74LS165 pin 1), checked against Grant Searle's redrawing. The delays are assumptions: a 74LS74's outputs "
          "13 and 25 ns typical, a 74LS05 without its pull-up's rise",
          expect="runt",
          reading="""With typical parts the pulse is over 7 ns (typical corner) or 22 ns (slow) before MREQ passes 1.3 V; at
          the fast corner the two overlap by 2.5 ns and the gate does not answer. With a fast flip-flop and
          inverter they overlap by up to 12 ns, and at the fast corner the load line dips to 0.9 V. This chip
          raises MREQ 5 to 20 ns after it sees the clock edge; Zilog gives an NMOS Z80A up to 85 ns and no
          minimum, so the original has more room, though no more of a guarantee. The NMOS Z80 case takes half
          of that, 42 ns after the CLK pin is at half the supply, as an assumption: MREQ then passes 1.3 V 38 to
          66 ns after the pulse is over, with either set of parts. How long the pulse lasts
          follows from the flip-flop's high level and the gate's threshold, both of them models. The fixes
          tried hold MREQ back by 1 to 2 ns only. In that fast case it is enough for the load line to stay
          over 2.0 V (it dips to 2.3 V with 150 Ω in series, 3.7 V with a diode and 1 kΩ, 3.9 V with both),
          but 10 ns of overlap remain against a gate modelled at 10 ns: the model's margin, not the board's.
          A Schmitt pad is not among them: the one input in this circuit, CLK, already is one. What the
          board wants is MREQ 12 ns later.""")
def zx80_load_pulse(ctx, corner, arr):
    figs, watched, views, found = {}, [], {}, {}
    t0 = 40.0
    parts = (("typical parts", 12, 8), ("fast flip-flop and inverter", 6, 5))

    def stage(d, lag, tinv):
        d.drive("q", 0, [(t0, 1)])
        d.drive("nq", 1, [(t0 + lag, 0)])
        d.ls_out("q", "phi")
        d.oc_out(d.logic("1-v(nq)", tinv), "clk", 17.5)
        d.r("vcc", "clk", 330)
        d.c("clk", 15)

    def seen_at(part):                                          # when does the chip see this slow edge?
        k, lag, tinv = part
        d = Deck(ctx, corner, f"zx80_load_{lag}_c")
        stage(d, lag, tinv)
        d.in_pad(IN_S, "clk", "y")
        d.pwl("ref", [(0, 0), (t0, 0), (t0 + 1, d.vio)])          # against a sharp one, as its arrivals were timed
        d.in_pad(IN_S, "ref", "yr", wired=False)
        w = d.run(["clk", "y", "yr"], t0 + 120)
        half = d.vdd / 2
        return (bench.crossing(w, "y", half, True) - (bench.crossing(w, "yr", half, True) - (t0 + 0.5)),
                bench.crossing(w, "clk", d.vcc / 2, True))      # and an NMOS Z80: taken at half the supply

    edges = together(seen_at, parts)
    cases = [(part, edge, f) for part, (edge, _) in zip(parts, edges) for f in fix_sets("series", "diode")]
    cases += [(part, half + NMOS_AFTER["MREQ"], None) for part, (_, half) in zip(parts, edges)]

    def one(case):
        (k, lag, tinv), edge, fix = case
        d = Deck(ctx, corner, f"zx80_load_{lag}" + ("_nmos" if fix is None else "".join("_" + f for f in fix)), fix or ())
        stage(d, lag, tinv)
        d.c("phi", 47, "n")
        d.r("n", "0", 470)
        d.ls_in("n", 2)
        if fix is None:                                         # an NMOS Z80 in the chip's place
            d.drive("qm", 0, [(edge, 1)], tr=3)
            nmos_z80(d, "qm", "mreq")
        else:
            d.pin(arr, "MREQ", "mreq", 0, [(edge, "rise", 1)], when="early")
        d.ls_in("mreq", 3)
        d.c("mreq", 20)
        d.gate("load", "1-hi(v(n))*hi(v(mreq))", [], tpd=10)     # IC16; its third input is high for a character
        d.c("load", 15)
        return d.run(["phi", "n", "clk", "mreq", "load"], t0 + 130)

    for ((k, lag, tinv), edge, fix), w in zip(cases, together(one, cases)):
        label = f"{who('nmos' if fix is None else 'chip', fix or ())}, {k}"
        seen = watch(w, "load", t0 - 10, t0 + 129, 0, f"IC9's load line ({k})")
        view(views, label, w, t0 - 10, t0 + 100, {"Q": "phi", "pulse": "n", "CLK pin": "clk", "MREQ": "mreq", "load": "load"})
        judge(views, label, seen)
        gone = bench.crossing(w, "n", 1.3, False, t0 + 2)
        came = bench.crossing(w, "mreq", 1.3, True, t0)
        if fix is None:
            figs[f"MREQ passes 1.3 V after the pulse is over, ns ({k}, NMOS Z80)"] = round(came - gone, 1)
            continue
        found.setdefault(k, {})[fix] = seen["verdict"]
        if fix:
            figs[f"MREQ passes 1.3 V after the pulse is over, ns ({k}, {who('chip', fix)[12:]})"] = round(came - gone, 1)
            continue
        figs[f"the pulse is over (under 1.3 V) after Q rises, ns ({k})"] = round(gone - t0, 1)
        figs[f"the chip sees its clock edge after Q rises, ns ({k})"] = round(edge - t0, 1)
        figs[f"MREQ passes 1.3 V after the pulse is over, ns ({k})"] = round(came - gone, 1)
        figs[f"the pulse's peak, V ({k})"] = bench.extremes(w, "n", t0, t0 + 60)[1]
        watched.append(seen)
    for k, _, _ in parts:
        cured(figs, f" ({k})", found[k])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "this chip, fast flip-flop and inverter"}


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
        rows.append({"i": i, "sw": [round(x - te, 1) for x in sw], "again": len(sw) >= 2, "second": up is not None, "up": up,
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
    if rows[i]["second"]:                                    # the dip the chip takes for a second NMI
        flag(w, te + rows[i]["sw"][1], te + rows[i]["sw"][2], f"y{i}", "a dip after the chip has seen NMI high: a second NMI")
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
        if rows[i]["second"]:                                # the moment its latch takes the NMI again
            flag(w, rows[i]["up"], None, f"p{i}", "an NMI taken again")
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
        if low > VIL:
            flag(w, t1, t2, "ras", "not at a low level in the ULA's pulse")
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
        watched.append(timed(w, f"a {v} written: data held past the latch's clock for the {need} ns it needs", hold >= need,
                             up, moved, "dbus", "moves before the latch has had its hold time"))
        view(views, f"a {v} written", w, t0 - 5, tend, {"IORQ": "iorq", "WR": "wr", "latch clock": ck, "data pin": "dbus"})
        judge(views, f"a {v} written", watched[-1])
        if v:
            waves["the end of the write: strobes, latch clock, data pin"] = bench.sample(w, ["iorq", "wr", ck, "dbus"], t0 - 5, tend)
    return {"figures": figs, "watch": watched, "waves": waves, "views": views, "view": "a 1 written"}


OR2 = "1-(1-hi(v({0})))*(1-hi(v({1})))"


def strobe_write(ctx, corner, arr, tag, half_t, need, part):
    """write_latch for a part that takes the data bus on the rising edge of the CPU's own WR, with nothing between"""
    r = write_latch(ctx, corner, arr, tag, half_t, lambda d: "wr", need)
    r["figures"] = {k.replace("latch clock rises", "WR rises").replace("the latch's clock", "WR's rising edge"): v for k, v in r["figures"].items()}
    for w in r["watch"]:
        w["what"] = w["what"].replace("past the latch's clock", f"past WR's rising edge at the {part}")
    for v in r["views"].values():
        v["traces"].pop("latch clock")
    r["waves"] = {}
    return r


def rc_reset(ctx, corner, tag, T):
    """RESET on a bare resistor and capacitor: the ramp, shortened to 20 us, with the clock's frequency as 0.3 V
    of noise between the board and the pad. Counted on the Schmitt pad the chip has; a plain pad for comparison."""
    figs, counts = {}, {}
    for cell in (IN_S, IN_C):
        d = Deck(ctx, corner, f"{tag}_{cell[-1]}")
        t1, ramp = 500.0, 20000.0
        tend = t1 + ramp + 500
        d.pwl("rc", [(0, 0.2), (t1, 0.2), (t1 + ramp, d.vio - 0.2)])
        d.add(f"V_n reset rc SIN(0 0.15 {1000 / T:.4f}meg)")
        d.in_pad(cell, "reset", "y")
        w = d.run(["rc", "reset", "y"], tend, tmax=1.0)
        half = d.vdd / 2
        counts[cell] = len(bench.switches(w, "y", 0, tend, half - 0.5, half + 0.5))
        if cell == IN_S:
            seen = watch(w, "y", 0, tend, 1, "RESET pad's core side while the reset capacitor charges", half - 0.5, half + 0.5)
            up = bench.crossing(w, "y", half, True)
            figs["RESET level where the core side rises, V"] = bench.at(w, "rc", up)
            views = {}
            view(views, "the whole ramp", w, 0, tend - 1, {"RESET pin": "reset", "RESET pad, core side": "y"})
            view(views, "where it crosses", w, up - 600, up + 600, {"RESET pin": "reset", "RESET pad, core side": "y"})
            for k in views:
                judge(views, k, seen)
    figs["the core side switches, times"] = counts[IN_S]
    figs["with a plain input pad (in_c) in its place, times"] = counts[IN_C]
    return {"figures": figs, "watch": [seen], "waves": {}, "views": views, "view": "where it crosses"}


def stage_clock(ctx, corner, tag, T, cases, src="driver output", periods=3, settled=False):
    """A CPU clock from a driver with discrete parts after it. cases: [(label, build)], build(d) drives the node
    "clk" from the logic node "q" and returns the node to show as the driver's output (None: the pin itself).
    settled: the high level is the one the pin rests at, and the highest it reaches is a figure of its own."""
    figs, watched, views = {}, [], {}
    for k, build in cases:
        d = Deck(ctx, corner, f"{tag}_{len(views)}")
        n = periods + 2
        d.drive("q", 0, [(20 + i * T / 2, (i + 1) % 2) for i in range(2 * n)], tr=4)
        node = build(d)
        d.c("clk", 15)
        d.in_pad(IN_S, "clk", "y")
        tend = 20 + (n - 0.5) * T
        w = d.run(["clk", "y"] + ([node] if node else []), tend)
        t0 = 20 + 1.5 * T
        mn, mx = bench.extremes(w, "clk", t0, tend)
        if settled:
            top = mx
            mx = bench.at(w, "clk", bench.crossing(w, "clk", (mn + min(mx, d.vio)) / 2, True, t0) + 0.3 * T)
            figs[f"CLK pin, highest, V ({k})"] = round(top, 2)
        figs[f"CLK pin low / high, V ({k})"] = f"{mn:.2f} / {mx:.2f}"
        r0 = bench.crossing(w, "clk", mn + 0.1 * (mx - mn), True, t0)
        r1 = bench.crossing(w, "clk", mn + 0.9 * (mx - mn), True, r0)
        figs[f"CLK rise, 10-90 % of its swing, ns ({k})"] = round(r1 - r0, 1)
        half = d.vdd / 2
        sw = bench.switches(w, "y", t0, tend, half - 0.5, half + 0.5)
        if len(sw) >= 3:
            a, b = sw[1] - sw[0], sw[2] - sw[1]
            hi_first = bench.at(w, "y", (sw[0] + sw[1]) / 2) > half
            figs[f"core clock low / high, ns of {T:.0f} ({k})"] = f"{b:.0f} / {a:.0f}" if hi_first else f"{a:.0f} / {b:.0f}"
        watched.append(watch(w, "y", t0, tend, 2 * periods, f"core clock over {periods} periods ({k})", half - 0.5, half + 0.5))
        tr = {"CLK pin": "clk", "core clock": "y"}
        if node:
            tr = {src: node, **tr}
        view(views, k, w, t0, t0 + 2.2 * T, tr)
        judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": cases[-1][0]}


def dff_sr(d, dn, ck, set_="0", clr="0", tpd=15.0):
    """a D flip-flop, rising edge, logic nodes in and out, with a preset and a clear: expressions that are 1
    while they act (the clear wins)"""
    ckh, ckl, ps, cs, m, sl = d.uid("ckh"), d.uid("ckl"), d.uid("ps"), d.uid("cs"), d.uid("m"), d.uid("s")
    f = "(1-(1-lev(v({0})))*(1-v({1})))*(1-v({2}))"
    d.add(f"B{d.uid()} {ckh} 0 V = v({ck}) > 0.7 ? 1 : 0", f"B{d.uid()} {ckl} 0 V = v({ck}) < 0.3 ? 1 : 0",
          f"B{d.uid()} {ps} 0 V = {set_}", f"B{d.uid()} {cs} 0 V = {clr}",
          f"B{d.uid()} {m}f 0 V = v({ps})*(1-v({cs})) + v({cs})*0", f"B{d.uid()} {m}g 0 V = v({ps}) + v({cs}) > 0.5 ? 1 : 0",
          f"B{d.uid()} {m}i 0 V = " + f.format(dn, ps, cs), f"S{d.uid()} {m}i {m} {ckl} 0 sws", f"C{d.uid()} {m} 0 1p",
          f"S{d.uid()} {m}f {m} {m}g 0 sws",
          f"B{d.uid()} {sl}i 0 V = " + f.format(m, ps, cs), f"S{d.uid()} {sl}i {sl} {ckh} 0 sws", f"C{d.uid()} {sl} 0 1p",
          f"S{d.uid()} {m}f {sl} {m}g 0 sws", f"R{d.uid()} {sl} 0 1e10")        # (the leak: Q starts at 0, not where two open switches leave it)
    return d.logic(f"lev(v({sl}))", tpd)


def dff_pr(d, dn, ck, pr, tpd=15.0):
    """a D flip-flop with a preset: Q is 1 while the logic node pr is 0"""
    return dff_sr(d, dn, ck, set_=f"1-lev(v({pr}))", tpd=tpd)


def m1_wait(ctx, corner, arr, tag, T, pull, loads, buffered=False, nmos=False):
    """The MSX wait state as Yamaha draws it: two flip-flops on the CPU's clock. The first takes "M1 low" on a
    rising edge and pulls WAIT low; the second follows it one clock later and presets the first, which lets
    WAIT go onto its pull-up. The chip looks at WAIT on the falling edges in between. loads: [(label, pF)], or
    [(label, pF, ns)] where the flip-flops' clock is ns ahead of the CPU's. pull None: a totem-pole output.
    nmos: each load once more with an NMOS Z80 in the chip's place (NMOS_AFTER, NMOS_WAIT_SETUP), which is
    not watched; the plots' cases are then "this chip, <load>" and "NMOS Z80, <load>"."""
    figs, watched, views = {}, [], {}
    e = [40 + i * T / 2 for i in range(10)]         # e[0] T1 rises, e[2] T2 rises, e[3] T2 falls, e[4] Tw rises, e[5] Tw falls
    ns = arr.nmi_sample(corner)
    named = (lambda cpu, k: f"{who(cpu)}, {k.replace(', ', ': ')}") if nmos else (lambda cpu, k: k)
    for cpu, (k, cap, *lead) in [(c, x) for x in loads for c in (("chip", "nmos") if nmos else ("chip",))]:
        d = Deck(ctx, corner, f"{tag}_{len(views)}")
        if cpu == "chip":
            d.pin(arr, "M1", "m1", 1, [(e[0], "rise", 0), (e[6], "rise", 1)])
        else:
            d.drive("qm1", 1, [(e[0] + NMOS_AFTER["M1"], 0), (e[6] + NMOS_AFTER["M1"], 1)], tr=3)
            nmos_z80(d, "qm1", "m1")
        d.c("m1", 30)
        d.drive("ck", 0, [(t - (lead[0] if lead else 0), (i + 1) % 2) for i, t in enumerate(e)], tr=4)
        d.drive("cpuck", 0, [(t, (i + 1) % 2) for i, t in enumerate(e)], tr=4)
        d.add(f"B{d.uid()} clk 0 V = v(cpuck)*v(vcc)")           # the CPU's clock pin, for the plot
        dn = d.logic("hi(v(m1))", 6)
        q1 = dff_pr(d, dn, "ck", "pr1")
        hi1 = d.uid("one")
        d.add(f"B{d.uid()} {hi1} 0 V = 1")
        q2 = dff_pr(d, q1, "ck", hi1)
        d.add(f"B{d.uid()} pr1 0 V = v({q2})")
        if pull:
            d.oc_out(q1, "wait")
            d.r("vcc", "wait", pull)
        else:
            d.ls_out(q1, "wait")
        d.c("wait", cap)
        pad = "wait"
        if buffered:
            d.gate("wcpu", "hi(v(wait))", ["wait"], tpd=10)
            d.c("wcpu", 5)
            pad = "wcpu"
        label = named(cpu, k)
        if cpu == "nmos":
            # the NMOS part's WAIT input: 5 pF, read at the pin as its datasheet asks, a setup time before each falling edge
            d.c(pad, 5)
            w = d.run(["m1", "wait", "clk"] + (["wcpu"] if buffered else []), e[8], tmax=0.1)
            t2, tw = e[3] - NMOS_WAIT_SETUP, e[5] - NMOS_WAIT_SETUP
            low_t2 = bench.at(w, pad, t2) < VIL
            up = bench.crossing(w, pad, VIH, True, e[4] - 40)
            typ = bench.crossing(w, pad, NMOS_VTH, True, e[4] - 40)
            figs[f"WAIT pin is over 2.0 V before the next falling clock edge by, ns; an NMOS Z80A's datasheet asks for {NMOS_WAIT_SETUP:g} ({k}, NMOS Z80)"] = \
                round(e[5] - up, 1) if up else "never"
            figs[f"WAIT pin is over {NMOS_VTH:g} V, where an NMOS input switches, before that edge by, ns ({k}, NMOS Z80)"] = \
                round(e[5] - typ, 1) if typ else "never"
            what = f"one wait state and no more ({k}, NMOS Z80)"
            if not low_t2:
                once = timed(w, what, False, t2, None, pad,
                             f"not at a low level {NMOS_WAIT_SETUP:g} ns before T2's falling clock edge, as an NMOS Z80A's datasheet asks")
            elif not typ or typ >= e[5]:
                once = timed(w, what, False, e[5], typ, pad,
                             f"still under {NMOS_VTH:g} V, where an NMOS input switches, at the next falling clock edge: a second wait state")
            else:
                once = timed(w, what, up and up <= tw, tw, min(up or e[5], e[5]), pad,
                             f"not yet at 2.0 V {NMOS_WAIT_SETUP:g} ns before the next falling clock edge, which an NMOS Z80A's datasheet "
                             f"asks for: one wait state with a typical part (over {NMOS_VTH:g} V at the edge), not a promised one", bad="runt")
            view(views, label, w, 10, e[8] - 1, {"CLK": "clk", "M1": "m1", "WAIT": "wait"})
            judge(views, label, once)
            continue
        d.in_pad(IN_C, pad, "y")
        w = d.run(["m1", "wait", "y", "clk"] + (["wcpu"] if buffered else []), e[8], tmax=0.1)
        half = d.vdd / 2
        seen = watch(w, "y", 10, e[8] - 1, 2, f"WAIT pad's core side through one opcode fetch ({k})", half - 0.5, half + 0.5)
        up = bench.crossing(w, "y", half, True, e[4] - 40)
        low_t2 = bench.at(w, "y", e[3] + ns) < half
        margin = round(e[5] + ns - up, 1) if up else -1.0
        figs[f"WAIT is low at the pad's core side when T2's falling edge looks ({k})"] = "yes" if low_t2 else "no"
        figs[f"WAIT is high at the core side before the next falling edge looks, by ns ({k})"] = margin
        figs[f"WAIT pin rises from 0.8 to 2.0 V in, ns ({k})"] = round(bench.crossing(w, "wait", 2.0, True, e[4] - 40) - bench.crossing(w, "wait", 0.8, True, e[4] - 40), 1)
        # not low when T2's falling edge looks: that moment; still low when the next one looks: from then until it is high
        once = timed(w, f"one wait state and no more ({k})", low_t2 and margin > 0,
                     *((e[3] + ns, None, "y", "not low yet when the chip looks, after T2's falling clock edge: no wait state")
                       if not low_t2 else
                       (e[5] + ns, up, "y", "still low when the chip looks again, after the next falling clock edge: a second wait state")))
        watched += [seen, once]
        view(views, label, w, 10, e[8] - 1, {"CLK": "clk", "M1": "m1", "WAIT": "wait", "WAIT pad, core side": "y"})
        judge(views, label, seen, once)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": named("chip", loads[0][0])}


def chip_clock(ctx, corner, tag, T, name, board, edges=12):
    """A CPU clock that leaves a custom chip whose output is not published: a CMOS output of 100 or 25 ohm with
    4 ns edges is taken, as on the +2A. board(d) puts the board's parts between the nodes "src" and "clk"."""
    figs, watched, views = {}, [], {}
    for strong in (0, 1):
        d = Deck(ctx, corner, f"{tag}_{strong}")
        d.drive("q", 0, held_clock(T), tr=4)
        d.add(f"B{d.uid()} qv 0 V = v(q)*v(vcc)")
        d.r("qv", "src", 25 if strong else 100)
        d.c("src", 8)
        board(d)
        clock_run(d, f"strong {name}" if strong else f"weak {name}", T, figs, watched, views, "src", edges=edges)
    for v in views.values():
        v["traces"] = {(f"{name} output" if n == "ULA output" else n): p for n, p in v["traces"].items()}
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": f"strong {name}"}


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


# ====================================================== Sega Master System
SMS = "Sega Master System"
SMS_T = 15000 / 53.203424        # the PAL board: 53.2034 MHz by five and, in the video chip, by three


@scenario("sms_clock", SMS, "clock straight from the video chip into the CLK pad",
          """The 315-5124 video chip's clock output is wired to the CPU's pin with nothing between: no resistor,
          no pull-up, no buffer. The same net runs on to pin 47 of the cartridge and the expansion connector.
          At 3.55 MHz, with a hold, into the chip's CLK pad with 15 pF and 20 pF more for the two connectors.""",
          "Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 (IC5 315-5124 pin 34 to IC1 pin 6, CN3 and "
          "CN4 pin 47); the video chip's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is "
          "taken; the manual's test page shows a 5 V square wave there")
def sms_clock(ctx, corner, arr):
    def board(d):
        d.r("src", "clk", 0.5)
        d.c("clk", 20)
    return chip_clock(ctx, corner, "sms_clock", SMS_T, "video chip", board)


@scenario("sms_reset", SMS, "RESET on a bare 100 kohm and 10 uF",
          """The Master System has no reset gate: R130 100 kohm to +5 V with a diode across it and C131 10 uF to
          ground are the whole circuit, and the node goes to the CPU, the video chip, the I/O chip and both
          connectors. The CPU's pin sees a ramp with a time constant of a second, about 2.5 V a second where it
          crosses the threshold, while the clock is already running. The chip's RESET pad is a Schmitt trigger
          (in_s). A ramp from 0.2 V to 0.2 V under the supply, in 20 us so that it can be simulated, with a
          3.55 MHz sine of 0.3 V peak to peak between the board and the pad the whole time: the pad's core
          side should rise once. An input that switches back takes hysteresis smaller than the noise, however
          slow the ramp, so the short ramp asks the same question as the long one.""",
          "Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 and its parts list (R130 100k, C131 10 uF, "
          "D100 1SS133); the noise is an assumption")
def sms_reset(ctx, corner, arr):
    return rc_reset(ctx, corner, "sms_reset", SMS_T)


@scenario("sms_ram_refresh", SMS, "RFSH straight to the work RAM's refresh pin, against MREQ",
          """The work RAM IC3 is a uPD4168, a dynamic RAM that looks static: it refreshes itself when its RFSH pin
          is pulsed while it is not selected. That pin is the CPU's RFSH pin, direct (the parts list has C125
          180 pF on it, a note on the drawing says it is not fitted). The RAM's chip enable is MREQ decoded
          through two custom chips in a row, the video chip and the I/O chip. When an opcode read from RAM
          ends, MREQ rises and RFSH falls on one clock edge: the enable must be gone before the refresh pulse
          starts. One fetch at 3.55 MHz, with and without C125: RFSH at the RAM should switch once per edge,
          and the figure is how long after MREQ's rise at the CPU's pin the RAM sees RFSH low.""",
          "Sega Master System service manual, IC BOARD PB PAL VA1 171-5534 (IC3 uPD4168 pin 1 RFSH, pin 20 CE from "
          "IC4 315-5216 pin 2, CSRAM from IC5 315-5124 pin 15; C125). The two custom chips' delays are not published",
          reading="""The margin here is not the chip's to give. An NMOS Z80A promises MREQ high within 85 ns of the
          clock edge and RFSH low within 130 ns, with no minimum and no order; in practice its RFSH is the later
          of the two by some tens of nanoseconds, and that is the time the two custom chips have to take the
          RAM's enable away. This chip's RFSH is low at the RAM 2 ns after MREQ is high at its pin. If the
          enable takes longer than that through the video chip and the I/O chip, which is likely, RFSH falls
          while the RAM is still selected. Whether a uPD4168 then skips that refresh, or disturbs the read that is
          ending (the opcode is taken on that same clock edge, so the read is over), is for its datasheet and a
          board to say: it is the first thing to check on a Master System. C125 looks like Sega's own answer
          to the same question: with its 180 pF on the pin, this chip's RFSH is low at the RAM 25 to 57 ns
          after MREQ is high, and falls in 9 to 25 ns. A board without C125 can be given one.""")
def sms_ram_refresh(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    e = [20 + i * SMS_T / 2 for i in range(11)]
    for cap, k in ((0, "C125 not fitted"), (180, "C125 180 pF fitted")):
        d = Deck(ctx, corner, f"sms_rfsh_{cap}")
        d.pin(arr, "MREQ", "mreq", 1, [(e[1], "fall", 0), (e[4], "rise", 1), (e[5], "fall", 0), (e[7], "fall", 1), (e[9], "fall", 0)])
        d.pin(arr, "RFSH", "rfsh", 1, [(e[4], "rise", 0), (e[8], "rise", 1)])
        d.c("mreq", 45)                                 # two custom chips and three connectors
        d.c("rfsh", 30 + cap)                           # the RAM's pin and two connectors
        w = d.run(["mreq", "rfsh"], e[10] + 40, tmax=0.1)
        tend = e[10] + 39
        seen = watch(w, "rfsh", 10, tend, 2, f"RFSH at the RAM ({k})")
        watched.append(seen)
        mr, rf = bench.crossing(w, "mreq", 2.0, True, e[4]), bench.crossing(w, "rfsh", 0.8, False, e[4])
        figs[f"RFSH is low at the RAM after MREQ is high at the CPU's pin by, ns ({k})"] = round(rf - mr, 1)
        figs[f"RFSH's fall from 2.0 to 0.8 V, ns ({k})"] = round(rf - bench.crossing(w, "rfsh", 2.0, False, e[4]), 1)
        for part, (t0, t1) in (("the whole fetch", (10, tend)), ("the opcode read ends", (e[4] - 5, e[4] + 40))):
            view(views, f"{k}, {part}", w, t0, t1, {"MREQ": "mreq", "RFSH": "rfsh"})
            judge(views, f"{k}, {part}", seen)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "C125 not fitted, the opcode read ends"}


# ========================================================== Yamaha YIS-503
YIS = "MSX (Yamaha YIS-503)"
NTSC_T = 1000 / 3.579545


@scenario("yis503_clock", YIS, "clock from a 75451 with R31 82 ohm and R34 68 ohm into the CLK pad",
          """The 3.58 MHz from a crystal oscillator card is driven onto the board by half an SN75451, an
          open-collector driver made for relays and lamps: R31 82 ohm to +5 V makes the high level, and R34
          68 ohm follows in series to a net shared by the CPU's pin, the YM5214, the sound chip and pin 42 of
          three cartridge slots. Yamaha's Technical Summary also draws a filter (a capacitor to ground between
          two chokes) before R34, which the circuit diagram does not show; the parts list has one, a
          DS310-55B-271M. Without it and with 270 pF there, into the chip's CLK pad with 15 pF and 40 pF more
          for the rest of the net.""",
          "Yamaha CX5M / YIS-503F service manual, overall circuit diagram (9B SN75451 pin 3, R31 82R, R34 68R), and "
          "Technical Summary Fig. 2-2-1; the plain YIS-503's own manual was not found. The 75451's output is a model: "
          "5 ohm to ground after 15 ns of turn-off delay")
def yis503_clock(ctx, corner, arr):
    def stage(filt):
        def build(d):
            qd = d.logic("lev(v(q))", 15)
            d.oc_out(qd, "oc", sink=5.0)
            d.r("vcc", "oc", 82)
            if filt:
                d.c("oc", filt)
            d.r("oc", "clk", 68)
            d.c("clk", 40)
            return "oc"
        return build
    return stage_clock(ctx, corner, "yis503_clock", NTSC_T, [("no filter", stage(0)), ("270 pF filter", stage(270))], src="75451 output")


@scenario("yis503_m1_wait", YIS, "the wait state of every opcode fetch: WAIT on R71 680 ohm",
          """An MSX adds one wait state to every opcode fetch. On this board the YM5214 does it, and Yamaha draws
          what is inside: two flip-flops on the CPU's clock. The first takes "M1 low" on T2's rising edge and
          pulls WAIT low; the second follows a clock later and presets the first, so WAIT is let go after the
          wait state's rising edge onto R71 680 ohm, on a line it shares with three cartridge slots. M1 comes
          straight from the CPU's pin, and the CPU looks at WAIT on the falling edges between. With the slots
          empty (40 pF) and full (80 pF): WAIT must be low when T2's falling edge looks and high again when
          the next one does, and the pad's core side should fall once and rise once.""",
          "Yamaha CX5M / YIS-503 Technical Summary Fig. 2-4-13 and 2-4-14 (the YM5214's wait generator as an LS74 "
          "pair) and the service manual's circuit diagram (MMC pin 15, R71 680R, slot pin 7). The flip-flops are "
          "taken as 74LS74s, the output as open-collector; the chip looks at WAIT where it looks at NMI")
def yis503_m1_wait(ctx, corner, arr):
    return m1_wait(ctx, corner, arr, "yis503_wait", NTSC_T, 680, [("slots empty, 40 pF", 40), ("slots full, 80 pF", 80)])


@scenario("yis503_printer_latch", YIS, "printer latch 7A clocked by the end of an I/O write",
          """7A (74LS374) holds the printer's data. Its clock is WR after a 74LS367 section, then two 74LS32 gates
          (with the YM5214's printer select, and with A0), all at their slowest. The data comes straight from
          the CPU's pins. At 3.58 MHz: how long is the data still there when the latch's clock arrives?""",
          "Yamaha CX5M / YIS-503F service manual, overall circuit diagram (1A 74LS367, 5A 74LS32, 7A 74LS374); 5 ns "
          "is taken as the latch's need, more than a 74LS374 asks; bus capacitances are assumptions")
def yis503_printer_latch(ctx, corner, arr):
    def chain(d):
        d.gate("wrb", "hi(v(wr))", ["wr"], tpd=18)
        d.ls_in("iorq")
        d.gate("p1", "hi(v(wrb))", ["wrb"], tpd=22)
        d.gate("pck", "hi(v(p1))", ["p1"], tpd=22)
        d.ls_in("pck", 1)
        return "pck"
    return write_latch(ctx, corner, arr, "yis503_printer", NTSC_T / 2, chain, 5)


# ============================================================== Sam Coupe
SAM = "Sam Coupé"
SAM_T = 4000 / 24.0


@scenario("sam_clock", SAM, "6 MHz straight from the ASIC into the CLK pad",
          """The ASIC makes the CPU's clock from a 24 MHz crystal and wires it to the CPU's pin with nothing
          between; the same net runs to pin 15C of the expansion connector. At 6 MHz, the fastest clock of the
          set, with a hold, into the chip's CLK pad with 15 pF and 15 pF more for the connector.""",
          "MGT drawing 100889 rev. C, sheet 1 (Z7 pin 72 CPUCLK to Z6 pin 6, CON3 15C); the ASIC's output is not "
          "published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken")
def sam_clock(ctx, corner, arr):
    def board(d):
        d.r("src", "clk", 0.5)
        d.c("clk", 15)
    return chip_clock(ctx, corner, "sam_clock", SAM_T, "ASIC", board)


@scenario("sam_reset", SAM, "RESET on a bare 10 kohm and 47 uF",
          """R9 10 kohm to +5 V and C4 47 uF to ground are the reset circuit, with the reset button straight
          across the capacitor; the node goes to the CPU, the ASIC and the disk drives with no gate between.
          After power-on, or after the button is let go, the pin sees a ramp with a time constant of half a
          second while the clock runs. As on the Master System: the ramp, shortened to 20 us, with a 6 MHz
          sine of 0.3 V peak to peak between the board and the pad; the Schmitt pad's core side should rise
          once.""",
          "MGT drawing 100889 rev. C (R9 10K, C4 47 uF, SW2); the noise is an assumption")
def sam_reset(ctx, corner, arr):
    return rc_reset(ctx, corner, "sam_reset", SAM_T)


@scenario("sam_sound_write", SAM, "sound chip and disk drives written by the CPU's own WR",
          """Only the ASIC stands between the CPU and everything else on this board, and M1, RFSH, HALT and BUSAK
          go nowhere but the expansion connector. Two things take the CPU's WR straight from its pin: the
          SAA1099 sound chip and the disk drive connectors, with their selects from the ASIC and their data
          from the CPU's side of the eight 470 ohm resistors. They take the data bus as WR rises. At 6 MHz,
          with the bus on its 8.2 kohm pull-ups: how long is the data still there, against 20 ns?""",
          "MGT drawing 100889 rev. C (Z8 SAA1099 pin 1, CON12 and CON13 pin 1B, SIP3 8K2); 20 ns is taken as the "
          "most such a part asks; bus capacitances are assumptions")
def sam_sound_write(ctx, corner, arr):
    return strobe_write(ctx, corner, arr, "sam_wr", SAM_T / 2, 20, "sound chip")


# ========================================================== Panasonic FS-A1
FSA1 = "MSX2 (Panasonic FS-A1)"


@scenario("fsa1_clock", FSA1, "clock from a 74LS367 with R18 270 ohm and C61 100 pF into the CLK pad",
          """The V9938's CPU clock is buffered by two sections of IC9, a 74LS367: one drives the MSX-Engine, the
          slots and the video encoder, the other the CPU alone, with R18 270 ohm to +5 V and C61 100 pF to
          ground at the CPU's pin. At 3.58 MHz into the chip's CLK pad: the levels, the edges, and one core
          clock per edge?""",
          "FS-A1 schematic redrawn from a board by BABAX, rev. 01a, 2015 (IC9 74LS367 pin 11, R18 270R, C61 100 pF); "
          "no Matsushita drawing was found. The LS output is a model")
def fsa1_clock(ctx, corner, arr):
    def build(d):
        d.ls_out("q", "clk")
        d.r("vcc", "clk", 270)
        d.c("clk", 100)
    return stage_clock(ctx, corner, "fsa1_clock", NTSC_T, [("as drawn", build)])


@scenario("fsa1_wait", FSA1, "the wait state of every opcode fetch: WAIT on R29 1.5 kohm",
          """The S1985 MSX-Engine pulls WAIT low for one clock in every opcode fetch and lets it go onto R29
          1.5 kohm, on a line shared with two cartridge slots. What is inside the S1985 is not published: the
          two flip-flops Yamaha draws for its earlier YM5214 are taken, which let WAIT go after the wait
          state's rising edge. The chip then has half a clock, 140 ns, to see it high. Slots empty (30 pF) and
          full (60 pF).""",
          "FS-A1 schematic redrawn from a board by BABAX, rev. 01a, 2015 (S1985 pin 38, R29 1.5k, slot pin 7); the wait "
          "generator is the YM5214's from Yamaha's Technical Summary, an assumption for the S1985")
def fsa1_wait(ctx, corner, arr):
    return m1_wait(ctx, corner, arr, "fsa1_wait", NTSC_T, 1500, [("slots empty, 30 pF", 30), ("slots full, 60 pF", 60)])


# ============================================================= Sony HB-F1XD
HBF = "MSX2 (Sony HB-F1XD)"


def vdp_clock(d, pull, cap):
    """the CPU clock output of a TMS9918-family or V9938 video chip, NMOS: a model (60 ohm low, a follower high)"""
    d.nmos_out("q", "clk", ron=60.0, isat=0.012, rup=600.0)
    d.r("vcc", "clk", pull)
    d.c("clk", cap)


@scenario("hbf1xd_clock", HBF, "clock straight from the V9938 on R59 680 ohm into the CLK pad",
          """Sony wires the V9938's CPU clock output to the CPU's pin with no buffer: R59 680 ohm to +5 V lifts
          its high level, and the same net feeds the S1985, the speed-control gate array, the video hybrid and
          a 74LS08 input with C36 56 pF (the slots' clock is made there). An NMOS output pulls down hard and
          up weakly: the rising edge ends on the resistor. Sony's sheet prints 4.1 V peak to peak at the test
          point. At 3.58 MHz into the chip's CLK pad with 15 pF and 80 pF more for the rest of the net.""",
          "Sony HB-F1XD service manual, main schematic (IC22 V9938 pin 8, R59 680R, C36 56 pF, IC23 pin 6); the V9938's "
          "output is a model")
def hbf1xd_clock(ctx, corner, arr):
    return stage_clock(ctx, corner, "hbf1xd_clock", NTSC_T, [("as drawn", lambda d: vdp_clock(d, 680, 80))])


@scenario("hbf1xd_wait", HBF, "the wait state of every opcode fetch: WAIT on 4.7 kohm",
          """As on the FS-A1, the S1985 pulls WAIT low for one clock in every opcode fetch, but here the line
          rests on one 4.7 kohm of the resistor network RB3 and is shared with two cartridge slots. With the
          YM5214's two flip-flops taken for the S1985, WAIT is let go after the wait state's rising edge and
          has half a clock, 140 ns, to rise through the pad's threshold on 4.7 kohm. Slots empty (30 pF) and
          full (60 pF).""",
          "Sony HB-F1XD service manual, main schematic (IC28 S1985 pin 38, RB3 4.7k, slot pin 7); the wait generator "
          "is the YM5214's from Yamaha's Technical Summary, an assumption for the S1985",
          expect="clean", wired="double", says={"double": "extra wait state", "runt": "tight timing"},
          reading="""With both slots full the line is through the pad's threshold 1.5 ns (slow corner) to 14 ns (fast)
          before the next falling clock edge looks. The 2 pF of the chip's lead on a 4.7 kohm pull-up, and
          its inductance, cost 3 ns of that: with parasitics 4 ns are left at the typical corner, and at
          the slow corner WAIT is 1.9 ns late, which is a second wait state in every opcode fetch. A
          program then runs slower, not wrongly; this close to the edge a board would take one wait state in
          some fetches and two in others. With the slots empty 49 to 59 ns are left either way. The 60 pF
          are a guess. The race is the board's, and an NMOS Z80 runs it no better. Its datasheet asks for
          WAIT at 2.0 V 70 ns before the falling edge, and this line is there 25 ns before it at best (30 pF,
          fast corner) and 38 to 82 ns after it at 60 pF: no board of this kind gives an NMOS part a promised
          single wait state. Taken as a typical part, an input that switches at 1.4 V and is read at the
          edge, it has 39 to 54 ns at 30 pF; at 60 pF 2 ns (typical) and 14 ns (fast), and at the slow
          corner's 4.5 V it is 12 ns late: a second wait state there as well. Its M1 falls 50 ns after
          the clock edge, half of what the datasheet allows; both are assumptions.""")
def hbf1xd_wait(ctx, corner, arr):
    return m1_wait(ctx, corner, arr, "hbf1xd_wait", NTSC_T, 4700, [("slots empty, 30 pF", 30), ("slots full, 60 pF", 60)], nmos=True)


# ============================================================== Casio MX-10
MX10 = "MSX (Casio MX-10)"


@scenario("mx10_clock", MX10, "clock straight from the video chip on 100 kohm into the CLK pad",
          """The TMS9118's CPU clock output goes to the CPU's pin by a wire across the board, with a 100 kohm
          resistor to +5 V that lifts nothing; the gate array and a 74LS08 input (which makes the slot's
          clock) are on the same net. The high level is what the NMOS output gives. At 3.58 MHz into the
          chip's CLK pad with 15 pF and 25 pF more.""",
          "MX-10 schematic redrawn from a board by Daniel Padilla, 2020 (VDP pin 38, RCLK 100K, CPU pin 6, U1 pin 31, "
          "U4B pin 4); no Casio drawing was found. The video chip's output is a model")
def mx10_clock(ctx, corner, arr):
    return stage_clock(ctx, corner, "mx10_clock", NTSC_T, [("as drawn", lambda d: vdp_clock(d, 100e3, 25))])


@scenario("mx10_wait", MX10, "the wait state of every opcode fetch: WAIT on 2 kohm, through a 74LS08",
          """The gate array's WAIT pin and the slot's share a line on a 2 kohm pull-up; a 74LS08 section with
          both inputs on that line drives the CPU's pin, so the pad sees a gate's edge and not the pull-up's.
          With the YM5214's two flip-flops taken for the gate array. Slot empty (25 pF) and full (45 pF).""",
          "MX-10 schematic redrawn from a board by Daniel Padilla, 2020 (U1 HG61H06 pin 7, R_LS8 2K, U4D 74LS08); the "
          "wait generator is the YM5214's from Yamaha's Technical Summary, an assumption for the gate array")
def mx10_wait(ctx, corner, arr):
    return m1_wait(ctx, corner, arr, "mx10_wait", NTSC_T, 2000, [("slot empty, 25 pF", 25), ("slot full, 45 pF", 45)], buffered=True)


# ============================================================ Sharp MZ-80K
MZ = "Sharp MZ-80K"
MZ_T = 500.0


@scenario("mz80k_clock", MZ, "clock from a 74LS244 with R43 330 ohm into the CLK pad",
          """The 8 MHz crystal is divided by four in a 74LS93 and buffered by a section of IC35, the 74LS244 that
          also buffers every control output of the CPU; R43 330 ohm to +5 V lifts the high level, and the
          same net clocks the RAM's multiplexer flip-flop. At 2 MHz into the chip's CLK pad with 15 pF and
          10 pF more.""",
          "Sharp MZ-80K service manual, circuit diagrams (1) and (5) of the CPU board (IC35 74LS244 pin 9, R43 330R, "
          "IC55 pin 11); the LS output is a model")
def mz80k_clock(ctx, corner, arr):
    def build(d):
        d.ls_out("q", "clk")
        d.r("vcc", "clk", 330)
        d.c("clk", 10)
    return stage_clock(ctx, corner, "mz80k_clock", MZ_T, [("as drawn", build)])


@scenario("mz80k_ram_strobes", MZ, "RAS of three RAM banks, the multiplexer flip-flop and CAS through an opcode fetch",
          """Every control output of the CPU passes IC35 (74LS244) first. RAS of each bank of eight 4116s is a
          74LS02: low when its bank is addressed (MREQ enables a 74154, a 74LS20 gathers the bank's blocks) or
          when IC52 says refresh, which is another 74LS02 of RFSH and MREQ. The address multiplexers' select
          and, through them and two inverters, the one CAS of all 24 chips come from IC55 (74LS74): it takes
          MREQ on the CPU clock's rising edge and is cleared by RFSH. When an opcode read ends MREQ rises and
          RFSH falls on one clock edge, both through IC35: if RFSH got to IC52 first, all three banks would
          see a RAS pulse. One fetch from the first bank at 2 MHz, with IC35's sections alike (12 ns) and with
          MREQ's slow and RFSH's fast (18 and 8 ns). RAS of the addressed bank should switch with MREQ's
          edges, RAS of another bank once down and up for the refresh, CAS once down and up.""",
          "Sharp MZ-80K service manual, circuit diagrams (1) to (4) of the CPU board (IC35 74LS244, IC47 74154, 74LS20s, "
          "IC52 74LS02, IC54 74LS04, IC55 74LS74, IC53 and IC56 74S157; 4116 x 24). Gate delays are datasheet "
          "typicals; the address decode is taken as settled before MREQ")
def mz80k_ram_strobes(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    e = [20 + i * MZ_T / 2 for i in range(11)]
    sig = {"MREQ": "mreq", "RFSH": "rfsh", "RAS, addressed bank": "ras1", "RAS, another bank": "ras2", "select": "s1", "CAS": "cas"}
    for tm, tr, k in ((12, 12, "IC35's sections alike"), (18, 8, "MREQ's section slow, RFSH's fast")):
        d = Deck(ctx, corner, f"mz80k_ram_{tm}")
        d.pin(arr, "MREQ", "mreq", 1, [(e[1], "fall", 0), (e[4], "rise", 1), (e[5], "fall", 0), (e[7], "fall", 1), (e[9], "fall", 0)])
        d.pin(arr, "RFSH", "rfsh", 1, [(e[4], "rise", 0), (e[8], "rise", 1)])
        d.c("mreq", 10)
        d.c("rfsh", 10)
        d.gate("mreqb", "hi(v(mreq))", ["mreq"], tpd=tm)                               # IC35
        d.gate("rfshb", "hi(v(rfsh))", ["rfsh"], tpd=tr)
        d.gate("rf", "(1-hi(v(rfshb)))*(1-hi(v(mreqb)))", ["rfshb", "mreqb"], tpd=10)   # IC52: a refresh
        d.gate("cs", "hi(v(mreqb))", ["mreqb"], tpd=20)                                # IC47 74154: the block's select
        d.gate("sel", "1-hi(v(cs))", ["cs"], tpd=10)                                   # 74LS20: the bank
        d.gate("ras1", "(1-hi(v(rf)))*(1-hi(v(sel)))", ["rf", "sel"], tpd=10)
        d.gate("ras2", "1-hi(v(rf))", ["rf"], tpd=10)
        d.c("ras1", 60)
        d.c("ras2", 60)
        d.drive("ck", 0, [(t, (i + 1) % 2) for i, t in enumerate(e)], tr=4)
        dn = d.logic("1-hi(v(mreqb))", 10)                                             # IC54
        q = dff_sr(d, dn, "ck", clr="1-hi(v(rfshb))")                                  # IC55
        d.ls_out(q, "s1")
        d.ls_in("s1", 2)
        d.gate("cas", "1-hi(v(s1))", ["s1"], tpd=25)                                   # a 74S157 section and two 74LS04
        d.c("cas", 250)                                                                # 24 chips and the 100 pF drawn on the line
        tend = e[10] - 5
        w = d.run(list(sig.values()) + ["mreqb", "rfshb"], tend, tmax=0.1)
        seen = [watch(w, "ras1", 10, tend, 5, f"RAS of the addressed bank ({k})"), watch(w, "ras2", 10, tend, 2, f"RAS of another bank ({k})"),
                watch(w, "cas", 10, tend, 2, f"CAS ({k})")]
        watched += seen
        for part, (t0, t1) in (("the whole fetch", (10, tend)), ("the opcode read ends", (e[4] - 5, e[4] + 90))):
            view(views, f"{k}, {part}", w, t0, t1, sig)
            judge(views, f"{k}, {part}", *seen)
        a, b = bench.crossing(w, "mreqb", 1.3, True, e[4]), bench.crossing(w, "rfshb", 1.3, False, e[4])
        figs[f"RFSH reaches the refresh gate after MREQ has left it by, ns; negative: both are there ({k})"] = round(b - a, 1)
        figs[f"RAS of another bank as the opcode read ends, lowest, V ({k})"] = bench.extremes(w, "ras2", e[4] - 5, e[5] - 5)[0]
        rf, sf, cf = (bench.crossing(w, n, 1.3, x, e[1]) for n, x in (("ras1", False), ("s1", True), ("cas", False)))
        figs[f"row address held after RAS for, ns ({k})"] = round(sf - rf, 1)
        figs[f"CAS falls after the address select, ns ({k})"] = round(cf - sf, 1)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "MREQ's section slow, RFSH's fast, the opcode read ends"}


@scenario("mz80k_vram_write", MZ, "the end of a write to the video RAM: write enable against the address switch",
          """The video RAM (two 2114s) is always selected. Its address comes through three 74LS157s whose select
          is the D000 block's chip select itself, from the 74154 that MREQ enables: while the CPU addresses the
          block they pass its address, otherwise the display counters. The write enable is that select or WR,
          a 74LS02 and a 74LS04. When a write ends WR and MREQ rise on one clock edge, both through IC35: the
          write enable must be gone before the multiplexers turn the address back to the display, or the byte
          also lands where the beam is. With the pins as timed, and with MREQ at its earliest and WR at its
          latest: the 2114 wants its address held until the write enable is high.""",
          "Sharp MZ-80K service manual, circuit diagrams (4) and (6) of the CPU board (IC47 74154 output 13, IC23 "
          "74LS02, IC21 74LS04, IC38 to IC40 74LS157, IC41 and IC42 2114). Gate delays are datasheet typicals",
          reading="""Sharp left this to the gates: two after WR against the 74154 and a multiplexer after MREQ. With
          typical parts the write enable, which carries the board's heaviest load, is high 3 to 8 ns before the
          address moves; a slow 74LS02 and a fast 74154 would use that up, whatever the CPU. An NMOS Z80A
          promises WR high within 80 ns of the clock edge and MREQ within 85 ns, with no order between them. The
          chip's two pins leave within a nanosecond of each other, and its worst order takes 1 ns of the margin
          away.""")
def mz80k_vram_write(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t0 = 60.0
    for wm, ww, k in (("mid", "mid", "pins as timed"), ("early", "late", "MREQ earliest, WR latest")):
        d = Deck(ctx, corner, f"mz80k_vram_{wm}")
        d.pin(arr, "MREQ", "mreq", 0, [(t0, "fall", 1)], when=wm)
        d.pin(arr, "WR", "wr", 0, [(t0, "fall", 1)], when=ww)
        d.c("mreq", 10)
        d.c("wr", 10)
        d.gate("mreqb", "hi(v(mreq))", ["mreq"], tpd=12)                               # IC35
        d.gate("wrb", "hi(v(wr))", ["wr"], tpd=12)
        d.c("wrb", 150)                                                                # WE of 24 RAMs, the 8255, the 8253, the bus
        d.gate("csd", "hi(v(mreqb))", ["mreqb"], tpd=20)                               # IC47 74154
        d.gate("nwe", "(1-hi(v(csd)))*(1-hi(v(wrb)))", ["csd", "wrb"], tpd=10)         # IC23
        d.gate("we", "1-hi(v(nwe))", ["nwe"], tpd=10)                                  # IC21
        d.c("we", 15)
        d.gate("ad", "1-hi(v(csd))", ["csd"], tpd=15)                                  # IC38 to IC40: a line that is 1 from the CPU, 0 from the display
        d.c("ad", 15)
        tend = t0 + 120
        w = d.run(["mreq", "wr", "csd", "we", "ad"], tend, tmax=0.1)
        up, mv = bench.crossing(w, "we", 2.0, True, t0), bench.crossing(w, "ad", 2.0, False, t0)
        figs[f"write enable high after the CLK pin's falling edge, ns ({k})"] = round(up - t0, 1)
        figs[f"address still the CPU's after the write enable is high for, ns ({k})"] = round(mv - up, 1)
        seen = watch(w, "we", t0 - 5, tend, 1, f"write enable ({k})")
        held = timed(w, f"address held until the write enable is high ({k})", mv - up >= 0, mv, up, "ad",
                     "changes before the write enable is high")
        watched += [seen, held]
        view(views, k, w, t0 - 5, tend, {"MREQ": "mreq", "WR": "wr", "write enable": "we", "address at the RAM": "ad"})
        judge(views, k, seen, held)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "MREQ earliest, WR latest"}


# ============================================================ Santaka-002
SANTAKA = "Santaka-002 (ZX Spectrum clone)"
SP_T = 1000 / 3.5


@scenario("santaka_clock", SANTAKA, "clock from a PLA's open-collector output on its pull-up into the CLK pad",
          """This clone makes its video timing, and the CPU's clock with it, in three programmed logic arrays.
          The CPU's pin is wired straight to output Y8 of one of them, D14, an open-collector output with
          pull-up R18; the same node goes back into the PLA as an input, to the edge connector and to a test
          point. The rising edge is the resistor's. The factory drawing prints no values: 330 ohm and 1 kohm
          are tried. At 3.5 MHz into the chip's CLK pad with 15 pF and 30 pF more.""",
          "Santaka-002 factory drawing ЦЮ5.195.048, sheet 31 (D14 pin 10, R18, D19 pin 6, X1.8 Б28); no resistor value "
          "and no part type is printed on it. The PLA's output is a model of a bipolar open collector: 25 ohm")
def santaka_clock(ctx, corner, arr):
    def stage(r):
        def build(d):
            d.oc_out("q", "clk", sink=25.0)
            d.r("vcc", "clk", r)
            d.c("clk", 30)
        return build
    return stage_clock(ctx, corner, "santaka_clock", SP_T, [("R18 330 Ω", stage(330)), ("R18 1 kΩ", stage(1000))])


@scenario("santaka_reset", SANTAKA, "RESET on a bare resistor and capacitor",
          """R26 to +5 V, the electrolytic C3 to ground and the reset button across it: the node goes to the CPU's
          pin and the edge connector with no gate. As on the Master System: the ramp after power-on or after
          the button is let go, shortened to 20 us, with a 3.5 MHz sine of 0.3 V peak to peak between the
          board and the pad; the Schmitt pad's core side should rise once.""",
          "Santaka-002 factory drawing ЦЮ5.195.048, sheet 31 (R26, C3, S1; values not printed); the noise is an assumption")
def santaka_reset(ctx, corner, arr):
    return rc_reset(ctx, corner, "santaka_reset", SP_T)


@scenario("santaka_port_fe", SANTAKA, "border and sound latch D66 clocked by the end of a write to port FE",
          """Port FE is A0 low with IORQ; nothing else is decoded. The latch D66 that holds the border colour and
          the sound bits is clocked by WR or the inverted port select: WR through two OR gates (one used as a
          buffer), the select through a buffer, a NOR and an inverter, all at their slowest. At 3.5 MHz: how
          long is the data still there when the latch's clock arrives, against 5 ns?""",
          "Santaka-002 factory drawing ЦЮ5.195.048, sheets 31 and 32 (D24, D27.2, D11.6, D26.4, D66); part types are "
          "not printed: by their pinouts D24 and D26 are 74LS32s, D27 a 74LS02, D11 a 74LS04, D66 a 74LS174")
def santaka_port_fe(ctx, corner, arr):
    def chain(d):
        d.gate("wr1", "hi(v(wr))", ["wr"], tpd=22)
        d.gate("io1", "hi(v(iorq))", ["iorq"], tpd=22)
        d.gate("fe", "1-hi(v(io1))", ["io1"], tpd=15)              # the port's select: A0 is low
        d.gate("nfe", "1-hi(v(fe))", ["fe"], tpd=15)
        d.gate("ck66", OR2.format("wr1", "nfe"), ["wr1", "nfe"], tpd=22)
        d.ls_in("ck66", 1)
        return "ck66"
    return write_latch(ctx, corner, arr, "santaka_fe", SP_T / 2, chain, 5)


# ========================================================= Philips NMS 8245
NMS = "MSX2 (Philips NMS 8245)"
MSX_T = 6000 / 21.477272         # the video chip's crystal by six: 3.58 MHz


@scenario("nms8245_clock", NMS, "clock from the S-3527 through R82 and R2 into the CLK pad",
          """The V9938's CPU clock (21.328 MHz by six) goes into the S-3527 MSX-Engine, whose clock buffer drives
          the CPU's pin through R82 and R2, 47 ohm each, with no pull-up and nothing else on the net; the
          cartridge slots get their own copy through two 74LS04s. At 3.55 MHz, with a hold, into the chip's CLK
          pad and 15 pF.""",
          "Philips NMS 8245 service manual, sheets CS 11 836 to 838 (U11 S-3527 pin 29, R82 47R, R2 47R); the "
          "S-3527's output is not published: a CMOS output of 100 or 25 ohm with 4 ns edges is taken")
def nms8245_clock(ctx, corner, arr):
    return chip_clock(ctx, corner, "nms8245_clock", 6000 / 21.328125, "S-3527", lambda d: d.r("src", "clk", 94))


@scenario("nms8245_fdc_write", NMS, "floppy controller U8 written by the CPU's own WR",
          """No gate, decoder or latch outside the two custom chips sees a CPU strobe on this board. The parts that
          take data on the CPU's own WR are the WD2793 floppy controller and the RP5C01 clock chip: RD and WR
          go to them straight from the CPU's pins, with chip selects from the gate array. The 2793 takes the
          data bus on WR's rising edge and wants it held the longest. At 3.55 MHz, with the data bus on its
          eight 4.7 kohm pull-ups: how long is the data still there after WR has risen, against 70 ns?""",
          "Philips NMS 8245 service manual, sheet CS 11 837 (U8 2793 pins 2 and 4, R85 to R92 4k7); 70 ns is the "
          "FD179X-02 datasheet's data hold after WE, taken for the 2793; bus capacitances are assumptions")
def nms8245_fdc_write(ctx, corner, arr):
    return strobe_write(ctx, corner, arr, "nms8245_fdc", 6000 / 21.328125 / 2, 70, "2793")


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


# ----------------------------------------------- shapes that several boards share
PNP = (".model q2n3906 pnp(is=1.41f xti=3 eg=1.11 vaf=18.7 bf=180.7 ne=1.5 ikf=80m xtb=1.5 br=4.977 nc=2 rc=2.5 cjc=9.728p "
       "mjc=.5776 vjc=.75 fc=.5 cje=8.063p mje=.3677 vje=.75 tr=33.42n tf=179.3p itf=.4 vtf=4 xtf=6 rb=10)")


def ttl_out(d, q, node, sink, up):
    """a totem-pole output of `sink` ohm to ground and `up` ohm to two diode drops under the supply (bench.ls_out is 35 and 120)"""
    d.add(f"B{d.uid()} {node} 0 I = (1-v({q}))*v({node})/{sink}", f"B{d.uid()} vcc {node} I = v({q})*pos(v(vcc)-1.4-v({node}))/{up}",
          f"C{d.uid()} {node} 0 4p", f"R{d.uid()} {node} 0 10Meg")


def q_and_nq(d, c, rise=13, fall=25):
    """a flip-flop's two outputs after the logic node c: each rises `rise` ns and falls `fall` ns after it"""
    a, b = d.logic(f"lev(v({c}))", rise), d.logic(f"lev(v({c}))", fall)
    return d.logic(f"1-(1-v({a}))*(1-v({b}))", 1), d.logic(f"1-v({a})*v({b})", 1)


def named_strobe(r, name):
    """write_latch's result with the latch clock called what it is on this board"""
    r["figures"] = {k.replace("latch clock rises", f"{name} rises").replace("the latch's clock", name): v for k, v in r["figures"].items()}
    for w in r["watch"]:
        w["what"] = w["what"].replace("the latch's clock", name)
    for v in r["views"].values():
        v["traces"] = {(name if n == "latch clock" else n): x for n, x in v["traces"].items()}
    r["waves"] = {}
    return r


def fetch_end(ctx, corner, arr, tag, apin, build, out, rest, what, cases):
    """The end of an opcode fetch: M1 and MREQ rise and the address becomes the refresh address after one rising
    clock edge. build(d, fast) makes the board's gates from the nodes m1, mreq and addr and returns the traces to
    show; `out` rests at `rest` and should not move. cases: [(label, when of the address, when of M1 and MREQ, fast)]"""
    figs, watched, views = {}, [], {}
    t1 = 30.0
    for k, wa, wm, fast in cases:
        d = Deck(ctx, corner, f"{tag}_{len(views)}")
        d.pin(arr, "M1", "m1", 0, [(t1, "rise", 1)], when=wm)
        d.pin(arr, "MREQ", "mreq", 0, [(t1, "rise", 1)], when=wm)
        d.pin(arr, apin, "addr", 0, [(t1, "rise", 1)], when=wa)
        tr = build(d, fast)
        w = d.run(sorted(set(tr.values())), t1 + 100)
        a, m = bench.crossing(w, "addr", 1.3, True, t1), bench.crossing(w, "m1", 1.3, True, t1)
        figs[f"{apin} is high after M1 is, by ns; negative: before ({k})"] = round(a - m, 1)
        mn, mx = bench.extremes(w, out, t1 - 5, t1 + 99)
        figs[f"{what}, {'lowest' if rest else 'highest'}, V ({k})"] = mn if rest else mx
        watched.append(watch(w, out, t1 - 5, t1 + 99, 0, f"{what} ({k})"))
        view(views, k, w, t1, t1 + 70, tr)
        judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": cases[-1][0]}


# ===================================================== Spectravideo SV-328
SVI = "Spectravideo SV-328"


@scenario("sv328_clock", SVI, "clock from a 7406 with R1 220 ohm into the CLK pad",
          """The video chip's 3.58 MHz passes a 74LS04 and then a 7406, an open-collector inverter, to the CPU's
          pin; R1 220 ohm to +5 V is the only thing that lifts it, and nothing else is on the net. The board's
          own flip-flops are clocked from the 74LS04 side, a 7406 ahead of the CPU. Into the chip's CLK pad
          with 15 pF and 5 pF more.""",
          "Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, March 1984, sheet 1 (IC23 74LS04 pins 3-4, IC29 "
          "7406 pins 3-4, R1 220R). The 7406's output is a model: 12 ohm to ground after 15 ns")
def sv328_clock(ctx, corner, arr):
    def build(d):
        qd = d.logic("lev(v(q))", 15)
        d.oc_out(qd, "clk", sink=12.0)
        d.r("vcc", "clk", 220)
        d.c("clk", 5)
    return stage_clock(ctx, corner, "sv328_clock", NTSC_T, [("as drawn", build)])


@scenario("sv328_m1_wait", SVI, "the wait state of every opcode fetch: IC19 straight onto WAIT",
          """Spectravideo builds in a 74LS74 what Yamaha later put inside the MSX's chips: the first flip-flop
          takes M1, straight from the CPU's pin, on a rising clock edge and its output is the CPU's WAIT pin,
          with no pull-up; the second follows a clock later and presets the first. Both are clocked by the
          74LS04's output, which is ahead of the CPU's own clock by the 7406 and the rise on R1: the flip-flop
          looks at M1 before the CPU's edge that changes it. With that lead at 15 ns and at 35 ns: WAIT must
          be low when T2's falling edge looks and high again when the next one does.""",
          "Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, sheet 1 (IC19 74LS74, IC23 pin 6, CPU pins 24 "
          "and 27; the external WAIT line with R4 3.3k is taken as idle); the chip looks at WAIT where it looks at NMI")
def sv328_m1_wait(ctx, corner, arr):
    return m1_wait(ctx, corner, arr, "sv328_wait", NTSC_T, None, [("clock 15 ns ahead", 15, 15), ("clock 35 ns ahead", 15, 35)])


@scenario("sv328_vdp_write", SVI, "the video chip's write strobe: made from IORQ alone, four gates late",
          """The I/O decoder IC21 (74LS138) is enabled by IORQ (inverted, then gated with M1) and the address;
          neither RD nor WR goes into it. The video chip's CSW is its output through one more gate, so a write
          ends when IORQ has passed a 74LS04, a 74LS00, the 74LS138 and a 74LS08, all at their slowest (15, 15,
          26 and 15 ns), and the TMS9918A takes the bus on that edge. The sound chip's BDIR and the 8255's WR
          are made the same way. At 3.58 MHz: how long is the data still there after CSW has risen, against
          30 ns?""",
          "Spectravideo SVI 318/328 circuit diagrams STM-001-A, v. 1.5, sheet 2 (IC23, IC24, IC21 74LS138, IC30 74LS08, "
          "VDP pin 14); on the drawing the gate of M1 and IORQ is lettered twice and one input is unclear. 30 ns is "
          "taken as the video chip's data hold; bus capacitances are assumptions")
def sv328_vdp_write(ctx, corner, arr):
    def chain(d):
        d.ls_in("wr")
        d.gate("io1", "1-hi(v(iorq))", ["iorq"], tpd=15)
        d.gate("io2", "1-hi(v(io1))", ["io1"], tpd=15)            # NAND with M1, which is high: low through an I/O cycle
        d.gate("y0", "hi(v(io2))", ["io2"], tpd=26)               # IC21: its output is low while its enable is
        d.gate("csw", "hi(v(y0))", ["y0"], tpd=15)
        d.c("csw", 10)
        return "csw"
    return named_strobe(write_latch(ctx, corner, arr, "sv328_csw", NTSC_T / 2, chain, 30), "CSW")


# =========================================================== ColecoVision
COL = "ColecoVision"


@scenario("coleco_clock", COL, "clock from a 74LS74 with a PNP pull-up and R60 47 ohm into the CLK pad",
          """7.16 MHz is halved in U8, a 74LS74. Its Q output alone would stop near 3.5 V, so Coleco adds Q2, a PNP
          transistor from +5 V to the same node, switched on by the flip-flop's other output through R13
          1.1 kohm and C4 68 pF with R11 180 ohm from base to emitter: the capacitor kicks the transistor on at
          each rising edge. R60 47 ohm follows to the CPU's pin. The node also feeds the video chip's clock
          tripler (R62 270 ohm, C90 120 pF) and the sound chip's clock (1 kohm and 1 kohm to ground). At
          3.58 MHz into the chip's CLK pad and 15 pF: the levels, and one core clock per edge?""",
          "ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021), values checked against Coleco's "
          "Technical Manual parts list; Coleco's own schematic sheet is missing from every scan found. Q2 is taken as "
          "a 2N3906; the 74LS74's outputs are models")
def coleco_clock(ctx, corner, arr):
    def build(d):
        d.add(PNP)
        q, nq = q_and_nq(d, "q")
        d.ls_out(q, "x")
        d.ls_out(nq, "nq")
        d.ls_in("nq", 2)
        d.r("nq", "qb", 1100)
        d.c("nq", 68, "qb")
        d.r("vcc", "em", 1)                                     # (the supply's track: the model needs something there)
        d.r("em", "qb", 180)
        d.c("qb", 3)
        d.npn("x", "qb", "em", model="q2n3906")
        d.c("x", 5)
        d.r("x", "clk", 47)
        d.r("x", "trp", 270)
        d.c("trp", 120, "trq")
        d.ls_in("trq")
        d.c("trq", 20)
        d.r("x", "pclk", 1000)
        d.r("pclk", "0", 1000)
        d.c("pclk", 15)
        return "x"
    return stage_clock(ctx, corner, "coleco_clock", NTSC_T, [("as drawn", build)], src="74LS74 and Q2", settled=True)


@scenario("coleco_wait", COL, "the wait state of every opcode fetch: a flip-flop that toggles on the edge the CPU looks on",
          """The other half of U8 makes the wait state. While M1 is low it toggles on every falling edge of the
          CPU's clock (it is clocked by the divider's other output, ahead of the CPU's pin), and when its Q is
          high a 74LS05 pulls WAIT low on R15 2.7 kohm. So WAIT goes low in T1, is let go on T2's falling edge,
          which is the edge the CPU looks on and must still see it low, and is pulled low again on the wait
          state's falling edge, where the CPU must still see it high: the board counts on the CPU having
          looked before the flip-flop and the 74LS05 have answered. The CPU's pin is taken 12 ns behind the
          flip-flop's clock (the divider's two outputs). With typical parts (13 and 15 ns), and with a fast
          74LS05 (8 ns): the chip looks at WAIT 8 to 12 ns after the clock pin's falling edge.""",
          "ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021) and Coleco's Technical Manual "
          "(U8 74LS74 pins 1-6, U22 74LS04, U7 74LS05 pins 3-4, R15 2.7k; its scope pictures of U1 pin 24). Delays "
          "are the datasheets' typicals; the chip looks at WAIT where it looks at NMI",
          expect="clean")
def coleco_wait(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T = NTSC_T
    e = [40 + i * T / 2 for i in range(10)]
    ns = arr.nmi_sample(corner)
    for k, lead, tff, toc in (("typical parts", 12, 13, 15), ("fast 74LS05", 12, 13, 8)):
        d = Deck(ctx, corner, f"coleco_wait_{toc}")
        d.pin(arr, "M1", "m1", 1, [(e[0], "rise", 0), (e[6], "rise", 1)])
        d.c("m1", 20)
        m1d = d.logic("hi(v(m1))", 10)                                             # U22: the flip-flop is cleared while M1 is high
        d.drive("ck", 1, [(t - lead, i % 2) for i, t in enumerate(e)], tr=4)       # the divider's /Q: rises as the CPU's clock falls
        q = dff_sr(d, "tgl", "ck", clr=f"v({m1d})", tpd=tff)
        d.add(f"B{d.uid()} tgl 0 V = 1-v({q})")
        wq = d.logic(f"1-v({q})", toc)
        d.oc_out(wq, "wait")
        d.r("vcc", "wait", 2700)
        d.c("wait", 30)
        d.in_pad(IN_C, "wait", "y")
        tend = e[8] - 1
        w = d.run(["m1", "wait", "y"], tend, tmax=0.1)
        half = d.vdd / 2
        seen = watch(w, "y", 10, tend, 4, f"WAIT pad's core side through one opcode fetch ({k})", half - 0.5, half + 0.5)
        low_t2 = bench.at(w, "y", e[3] + ns) < half
        dn = bench.crossing(w, "y", half, False, e[5] - 30)
        figs[f"WAIT is low at the pad's core side when T2's falling edge looks ({k})"] = "yes" if low_t2 else "no"
        figs[f"WAIT falls at the pad's core side after the wait state's falling edge, ns ({k})"] = round(dn - e[5], 1)
        figs[f"the chip has looked before that by, ns ({k})"] = round(dn - e[5] - ns, 1)
        once = timed(w, f"one wait state and no more ({k})", low_t2 and dn - e[5] - ns > 0,
                     *((e[3] + ns, None, "y", "not low yet when the chip looks, after T2's falling clock edge: no wait state")
                       if not low_t2 else
                       (dn, e[5] + ns, "y", "low again when the chip looks, after the next falling clock edge: a second wait state")))
        watched += [seen, once]
        view(views, k, w, 10, tend, {"M1": "m1", "WAIT": "wait", "WAIT pad, core side": "y"})
        judge(views, k, seen, once)
    figs["the chip looks at WAIT after the clock pin's falling edge, ns"] = round(ns, 1)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "fast 74LS05"}


@scenario("coleco_io_decoder", COL, "the I/O decoder with WR on a select input: a read strobe inside every write",
          """U6 (74LS138) decodes the ports: IORQ enables it, A7 to A5 pick the group, and WR is its lowest select
          input, so each group has a write output and a read output and nothing else tells them apart (RD is
          not connected, nor is M1). IORQ and WR fall on one clock edge and rise on another. Whenever IORQ is
          low and WR high, even for a moment, the read output of the group is selected: during a write to the
          video chip that is its CSR, which a real read uses to step the chip's address or clear its interrupt
          flag. As a write begins, with IORQ's pad at its earliest and WR's at its latest; as it ends, with
          WR's at its earliest and IORQ's at its latest; the 74LS138 typical (20 ns) and fast (12 ns). CSR
          should not move.""",
          "ColecoVision console schematic redrawn from a rev. J board (ChildOfCV, 2021) (U6 74LS138: pin 1 WR, pin 4 "
          "IORQ, pin 12 to U9 pin 15, pin 13 to U9 pin 14)")
def coleco_io_decoder(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1 = 30.0
    for begins in (1, 0):
        for tpd in (20, 12):
            k = f"a write {'begins' if begins else 'ends'}, 74LS138 {tpd} ns"
            d = Deck(ctx, corner, f"coleco_io_{begins}_{tpd}")
            lv = 0 if begins else 1
            d.pin(arr, "IORQ", "iorq", 1 - lv, [(t1, "rise" if begins else "fall", lv)], when="early" if begins else "late")
            d.pin(arr, "WR", "wr", 1 - lv, [(t1, "rise" if begins else "fall", lv)], when="late" if begins else "early")
            d.c("iorq", 20)
            d.c("wr", 25)
            d.gate("csr", "1-(1-hi(v(iorq)))*hi(v(wr))", ["iorq", "wr"], tpd=tpd)
            d.c("csr", 10)
            w = d.run(["iorq", "wr", "csr"], t1 + 90)
            a, b = bench.crossing(w, "iorq", 1.3, not begins, t1), bench.crossing(w, "wr", 1.3, not begins, t1)
            figs[f"IORQ low and WR high for, ns ({k})"] = round(b - a if begins else a - b, 1)
            figs[f"CSR, lowest, V ({k})"] = bench.extremes(w, "csr", t1, t1 + 89)[0]
            watched.append(watch(w, "csr", t1 - 5, t1 + 89, 0, f"the video chip's CSR ({k})"))
            view(views, k, w, t1, t1 + 60, {"IORQ": "iorq", "WR": "wr", "CSR": "csr"})
            judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "a write ends, 74LS138 12 ns"}


# ============================== BBC Micro: Acorn's Z80 Second Processor
BBC = "BBC Micro (Acorn Z80 Second Processor)"
BBC_T = 1000 / 6.0


@scenario("bbcz80_clock", BBC, "6 MHz from a 74S04 with a PNP pull-up straight into the CLK pad",
          """12 MHz is halved in a 74S74 and inverted by a 74S04 onto the CPU's pin, with nothing in series. A
          2N3906 from +5 V (through R8 22 ohm) to the pin lifts the high level: its base is driven from the
          flip-flop's output through R5 1.2 kohm and C7 33 pF, with R6 220 ohm from base to emitter. Six TTL
          clock inputs share the net. At 6 MHz into the chip's CLK pad and 15 pF.""",
          "Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC17 74S74, IC24 74S04 pins "
          "3-4, Q1 2N3906, R5, R6, R8, C7). The 74S outputs are models")
def bbcz80_clock(ctx, corner, arr):
    def build(d):
        d.add(PNP)
        ttl_out(d, "q", "pb", 12, 60)                           # IC17's Q: the clock inverted
        d.ls_in("pb", 3)
        nq = d.logic("1-hi(v(pb))", 3)
        ttl_out(d, nq, "clk", 12, 60)                           # IC24
        d.r("vcc", "em", 22)
        d.r("pb", "qb", 1200)
        d.c("pb", 33, "qb")
        d.r("em", "qb", 220)
        d.npn("clk", "qb", "em", model="q2n3906")
        d.ls_in("clk", 6)
    return stage_clock(ctx, corner, "bbcz80_clock", BBC_T, [("as drawn", build)], settled=True)


@scenario("bbcz80_rom_wait", BBC, "the wait state of every read from the boot ROM: four parts in half a clock",
          """The boot ROM, which also runs every data transfer over the Tube, is too slow for 6 MHz, so each read
          from it gets one wait state. A 74LS74 takes the ROM's output enable (MREQ and RD through two 74LS32)
          on T2's rising edge, and its answer passes a 74LS00 and two 74LS132 gates to the CPU's WAIT pin, which
          the CPU looks at on T2's falling edge: 83 ns later. A second flip-flop ends the wait a clock on, by
          the same path. With typical parts the path takes 53 ns to pull WAIT low and 65 ns to let it go, and
          with slow 74LS132 gates (22 ns each for 15) 67 and 79 ns. With every part at its datasheet's slowest
          it would take 84 ns, more than the half clock there is: that is the board's own limit with any Z80,
          and is not counted here. WAIT must be low when T2's falling edge looks; if it is not high again when
          the next one looks, the read takes two wait states.""",
          "Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC22 74LS32, IC16 74LS74, IC21 "
          "74LS00, IC19 74LS132, CPU pin 24); the chip looks at WAIT where it looks at NMI")
def bbcz80_rom_wait(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    T = BBC_T
    e = [40 + i * T / 2 for i in range(12)]
    ns = arr.nmi_sample(corner)
    for k, t32, ta, tb, t00, t132 in (("typical parts", 14, 13, 25, 10, 15), ("slow 74LS132", 14, 13, 25, 10, 22)):
        d = Deck(ctx, corner, f"bbcz80_wait_{t132}")
        d.pin(arr, "MREQ", "mreq", 1, [(e[1], "fall", 0), (e[6], "rise", 1)])
        d.pin(arr, "RD", "rd", 1, [(e[1], "fall", 0), (e[6], "rise", 1)])
        d.c("mreq", 20)
        d.c("rd", 20)
        oe = d.logic(OR2.format("mreq", "rd"), 2 * t32)                            # IC22: the ROM's output enable
        d.drive("ck", 0, [(t, (i + 1) % 2) for i, t in enumerate(e)], tr=3)
        qa = dff_sr(d, oe, "ck", tpd=1)
        one = d.uid("one")
        d.add(f"B{d.uid()} {one} 0 V = 1")
        qb = dff_sr(d, qa, "ck", set_=f"1-v({one})", tpd=1)
        nqa, qbd = d.logic(f"1-v({qa})", ta), d.logic(f"lev(v({qb}))", tb)
        g = d.logic(f"1-v({nqa})*v({qbd})", t00)                                   # IC21: low = wait
        g2 = d.logic(f"1-v({g})", t132)                                            # IC19, twice
        d.gate("wait", f"1-v({g2})", [], tpd=t132, load=False)
        d.c("wait", 10)
        d.in_pad(IN_C, "wait", "y")
        tend = e[10] - 1
        w = d.run(["mreq", "rd", "wait", "y"], tend, tmax=0.1)
        half = d.vdd / 2
        dn, up = bench.crossing(w, "y", half, False, e[2]), bench.crossing(w, "y", half, True, e[4])
        waits = 1 if up and up < e[5] + ns else 2
        figs[f"WAIT is low at the pad's core side before T2's falling edge looks, by ns ({k})"] = round(e[3] + ns - dn, 1) if dn else "never low"
        figs[f"WAIT is high again before the next falling edge looks, by ns; negative: a second wait state ({k})"] = round(e[5] + ns - up, 1)
        figs[f"wait states in the read ({k})"] = waits
        seen = watch(w, "y", 10, tend, 2, f"WAIT pad's core side through one opcode fetch ({k})", half - 0.5, half + 0.5)
        once = timed(w, f"WAIT is low when T2's falling edge looks ({k})", dn and dn < e[3] + ns, e[3] + ns, dn, "y",
                     "not low yet when the chip looks, after T2's falling clock edge: no wait state")
        watched += [seen, once]
        view(views, k, w, 10, tend, {"MREQ": "mreq", "RD": "rd", "WAIT": "wait", "WAIT pad, core side": "y"})
        judge(views, k, seen, once)
    figs["the chip looks at WAIT after the clock pin's falling edge, ns"] = round(ns, 1)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "typical parts"}


@scenario("bbcz80_rom_latch", BBC, "the boot ROM's paging latch: cleared by M1, MREQ and A15 as a fetch ends",
          """The latch that keeps the boot ROM in the memory map (IC15, a 74S74) is cleared, with no clock, whenever
          M1, MREQ and A15 are all active: the first opcode fetched from 8000h or above pages the ROM out. The
          three meet in a 74LS11: M1 through a 74S04, MREQ through a 74LS04, A15 direct, and a 74S04 after it
          drives the clear. When an opcode fetch from the ROM ends, M1 and MREQ rise and the address becomes
          the refresh address, all from one clock edge. If the I register holds 80h or more, A15 rises just
          as the other two leave: an overlap is a pulse on the latch's clear, and the ROM is gone in the middle
          of its own code. With the pins as timed, and with A15 at its earliest, the others at their latest and
          a fast 74LS11 (6 ns for 9).""",
          "Acorn circuit diagram for the Z80 2nd Processor, drawing A1/0109,000/C issue 3 (IC24 74S04, IC25 74LS04, IC20 "
          "74LS11 pins 3-6, IC15 74S74 pin 1). That the boot ROM runs with A15 set in the I register is not checked")
def bbcz80_rom_latch(ctx, corner, arr):
    def build(d, fast):
        d.c("m1", 20)
        d.ls_in("m1", 4)
        d.c("mreq", 15)
        d.c("addr", 25)
        d.gate("m1t", "1-hi(v(m1))", ["m1"], tpd=3)
        d.gate("mrt", "1-hi(v(mreq))", ["mreq"], tpd=6 if fast else 10)
        d.gate("and3", "hi(v(m1t))*hi(v(mrt))*hi(v(addr))", ["m1t", "mrt", "addr"], tpd=6 if fast else 9)
        d.gate("clr", "1-hi(v(and3))", ["and3"], tpd=3)
        return {"M1": "m1", "MREQ": "mreq", "A15": "addr", "latch clear": "clr"}
    return fetch_end(ctx, corner, arr, "bbcz80_latch", "A15", build, "clr", 1, "the latch's clear",
                     [("pins as timed", "mid", "mid", False), ("A15 earliest, M1 and MREQ latest, fast 74LS11", "early", "late", True)])


# ========================================================== Pentagon 128K
PENT = "Pentagon 128K"


@scenario("pentagon_clock", PENT, "clock from a 74ALS04 with only 10 kohm to +5 V into the CLK pad",
          """14 MHz is divided by four and an inverter of the oscillator's own package, a 74ALS04, drives the CPU's
          pin: no series resistor, no transistor, and a pull-up of 10 kohm that lifts little. The same net is
          the data input of the register that times the RAM. This board never stops or stretches the clock.
          A TTL output's high level rests two diode drops under the supply. At 3.5 MHz into the chip's CLK pad
          with 15 pF and 15 pF more: is that level enough for the pad?""",
          "\"Pentagon-128\" schematic album, S. V. Gushchin, SKS, Moscow 1994, part 2 (DD2, DD1 pin 8, one of R18-R22 "
          "10k); a publisher's drawing, no factory one exists. The ALS output is a model")
def pentagon_clock(ctx, corner, arr):
    def build(d):
        d.ls_out("q", "clk")
        d.r("vcc", "clk", 10e3)
        d.c("clk", 15)
    return stage_clock(ctx, corner, "pentagon_clock", SP_T, [("as drawn", build)])


@scenario("pentagon_reset", PENT, "RESET on a bare 10 kohm and 10 uF",
          """A 10 kohm pull-up and C8 10 uF to ground, with the reset button across the capacitor through the
          edge connector: the node goes to the CPU's pin, the paging latch and the disk interface with no gate
          and no diode. As on the Master System: the ramp after power-on or after the button is let go,
          shortened to 20 us, with a 3.5 MHz sine of 0.3 V peak to peak between the board and the pad; the
          Schmitt pad's core side should rise once.""",
          "\"Pentagon-128\" schematic album, SKS 1994, part 1 (C8 10 uF, pull-up 10k, DD62 pin 1); the noise is an assumption")
def pentagon_reset(ctx, corner, arr):
    return rc_reset(ctx, corner, "pentagon_reset", SP_T)


@scenario("pentagon_dos_latch", PENT, "the TR-DOS latch: set by M1, MREQ and the address as a fetch ends",
          """A latch (DD76.2, a 74ALS74 used for its preset and clear alone) pages the disk system's ROM in when an
          opcode is fetched from 3Dxxh, and out again when one is fetched from RAM: its preset is M1 or MREQ,
          ORed with "the address is under 4000h", three 74ALS gates deep, with C20 270 pF on the last. When a
          fetch from the ROM ends, M1 and MREQ rise and the address becomes the refresh address from one clock
          edge; with 40h or more in the I register (any program with an interrupt table) A14 or A15 rises
          just then. If the address won, the preset would dip and the disk ROM would be paged out under its own
          code. The address has one gate more to pass than M1. With the pins as timed, and with the address at
          its earliest, the others at their latest and fast gates (3 ns for 5).""",
          "\"Pentagon-128\" schematic album, SKS 1994, part 7 (DD77 1533ЛЛ1, DD84.5, DD82.2, DD76.2 pin 10, C20 270 pF); "
          "74ALS delays are typicals")
def pentagon_dos_latch(ctx, corner, arr):
    def build(d, fast):
        t = 3 if fast else 5
        for n in ("m1", "mreq", "addr"):
            d.c(n, 15)
        d.gate("mm", OR2.format("m1", "mreq"), ["m1", "mreq"], tpd=t)
        d.gate("aa", "hi(v(addr))", ["addr"], tpd=t)                     # A14 or A15
        d.gate("na", "1-hi(v(aa))", ["aa"], tpd=t)
        d.gate("s1", OR2.format("mm", "na"), ["mm", "na"], tpd=t)
        d.gate("pre", "hi(v(s1))", ["s1"], tpd=t)                        # the AND with RESET
        d.c("pre", 270)
        return {"M1": "m1", "MREQ": "mreq", "A14": "addr", "latch preset": "pre"}
    return fetch_end(ctx, corner, arr, "pentagon_dos", "A14", build, "pre", 1, "the latch's preset",
                     [("pins as timed", "mid", "mid", False), ("A14 earliest, M1 and MREQ latest, fast gates", "early", "late", True)])


@scenario("pentagon_ay_strobes", PENT, "the sound chip's BDIR and BC1: plain gates on IORQ, WR and M1",
          """On Sinclair's 128K RD reaches the sound chip's BDIR through a resistor, and a pulse comes out after
          every register read. The Pentagon's sound chip, an addition in the same album, is decoded by gates
          alone: IORQ with A15, A13 and A1 makes a select two 74ALS gates deep, BDIR is that select NORed with
          WR, BC1 the same select NORed with A14 and M1, and RD is not used at all. IORQ and WR fall from one
          clock edge and rise from another. BDIR and BC1 should each rise once as a write to port FFFDh begins
          and fall once as it ends; and BC1 high without BDIR, which the chip reads as "put a register on the
          bus", should stay far shorter than the chip can answer. With IORQ's pad at its earliest and WR's at
          its latest as the write begins, the other way round as it ends; gates of 5 ns (typical) and 3 ns.""",
          "\"Pentagon-128\" schematic album, SKS 1994, addition 1 (DD104 1533ЛА3, DD105 1533ЛЕ1, AY-3-8910 pins 27 and "
          "29); 74ALS delays are typicals")
def pentagon_ay_strobes(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1 = 30.0
    for begins in (1, 0):
        for tpd in (5, 3):
            k = f"a write {'begins' if begins else 'ends'}, gates {tpd} ns"
            d = Deck(ctx, corner, f"pentagon_ay_{begins}_{tpd}")
            lv = 0 if begins else 1
            d.pin(arr, "IORQ", "iorq", 1 - lv, [(t1, "rise" if begins else "fall", lv)], when="early" if begins else "late")
            d.pin(arr, "WR", "wr", 1 - lv, [(t1, "rise" if begins else "fall", lv)], when="late" if begins else "early")
            d.c("iorq", 20)
            d.c("wr", 20)
            d.gate("s1", "1-hi(v(iorq))", ["iorq"], tpd=tpd)                               # DD105.3: NOR with A1
            d.gate("nsel", "1-hi(v(s1))", ["s1"], tpd=tpd)                                 # DD104.3: NAND with A15 and A13
            d.gate("bdir", "(1-hi(v(nsel)))*(1-hi(v(wr)))", ["nsel", "wr"], tpd=tpd)       # DD105.2
            d.gate("bc1", "1-hi(v(nsel))", ["nsel"], tpd=tpd)                              # DD105.1: NOR with NAND(A14, M1)
            d.c("bdir", 15)
            d.c("bc1", 15)
            w = d.run(["iorq", "wr", "bdir", "bc1"], t1 + 90)
            a, b = bench.crossing(w, "bc1", 1.3, bool(begins), t1), bench.crossing(w, "bdir", 1.3, bool(begins), t1)
            figs[f"BC1 is high without BDIR for, ns ({k})"] = round(b - a if begins else a - b, 1)
            seen = [watch(w, n, t1 - 5, t1 + 89, 1, f"{nm} ({k})") for n, nm in (("bdir", "BDIR"), ("bc1", "BC1"))]
            watched += seen
            view(views, k, w, t1, t1 + 60, {"IORQ": "iorq", "WR": "wr", "BDIR": "bdir", "BC1": "bc1"})
            judge(views, k, *seen)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "a write ends, gates 5 ns"}


# =========================================================== Heathkit H89
H89 = "Heathkit H89"
H89_T = 1000 / 2.048


@scenario("h89_clock", H89, "clock from a 7492 with R503 330 ohm into the CLK pad",
          """12.288 MHz is divided by six in U502, a 7492, whose last output is the CPU's clock with R503 330 ohm to
          +5 V and nothing in series. The same net goes back into the counter's other input, clocks four
          flip-flops on the board and leaves it on pin 13 of the three I/O card connectors. At 2.048 MHz into
          the chip's CLK pad with 15 pF and 30 pF more.""",
          "Zenith Data Systems Z-89/90 schematic, part 3 of 3 (595-2600-03), 1981: CPU logic board (U502 443-34 pin 8, "
          "R503 330). A standard TTL output is a model: 20 ohm low, 120 ohm from a diode drop under the supply high")
def h89_clock(ctx, corner, arr):
    def build(d):
        d.ls_out("q", "clk", sink=20.0)
        d.r("vcc", "clk", 330)
        d.ls_in("clk", 5)
        d.c("clk", 30)
    return stage_clock(ctx, corner, "h89_clock", H89_T, [("as drawn", build)])


@scenario("h89_nmi_decoder", H89, "NMI from the I/O decoder PROM as an interrupt acknowledge ends",
          """The H89 traps the ports of the older H8 by pulling NMI: an output of the I/O decoder PROM U550, on a
          1 kohm pull-up, goes straight to the CPU's NMI pin. The PROM is enabled by IORQ low and M1 high, with
          no RD or WR and no flip-flop. In an interrupt acknowledge IORQ is low with M1 low, and both rise
          from one clock edge. If M1 were seen high while IORQ is still seen low the PROM would answer for a
          moment, with the address latches still holding the program counter, and NMI takes an edge. The board
          has M1 pass one gate more than IORQ on the way (U562D, a 74LS132). M1's pad at its earliest, IORQ's
          at its latest; with typical parts (the buffer 12 ns, the 74LS132 15 ns, the PROM 20 ns) and with a
          fast 74LS132 and PROM (8 and 10 ns).""",
          "Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 443-824 74LS241, U562D, U550 444-61 pins 15, 16 and 7, RP513 "
          "1k, CPU pin 17). The PROM's contents are not on the drawing: it is taken to answer; its type and the gates "
          "without a part number are read from their symbols")
def h89_nmi_decoder(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1 = 30.0
    for k, t132, tp in (("typical parts", 15, 20), ("fast 74LS132 and PROM", 8, 10)):
        d = Deck(ctx, corner, f"h89_nmi_{t132}")
        d.pin(arr, "IORQ", "iorq", 0, [(t1, "rise", 1)], when="late")
        d.pin(arr, "M1", "m1", 0, [(t1, "rise", 1)], when="early")
        d.c("iorq", 15)
        d.c("m1", 15)
        d.gate("bm1", "hi(v(m1))", ["m1"], tpd=12)                                # U509
        d.gate("bio", "hi(v(iorq))", ["iorq"], tpd=12)
        d.ls_in("bm1", 3)
        d.ls_in("bio", 2)
        d.c("bm1", 20)
        d.c("bio", 20)
        d.gate("m1h", "1-hi(v(bm1))", ["bm1", "bm1"], tpd=t132)                   # U562D: BM1 H
        q = d.logic("1-(1-hi(v(bio)))*(1-hi(v(m1h)))", tp)                        # U550: enabled by both low
        d.oc_out(q, "nmi")
        d.r("vcc", "nmi", 1000)
        d.c("nmi", 15)
        d.in_pad(IN_C, "nmi", "y")
        tend = t1 + 120
        w = d.run(["iorq", "m1", "m1h", "bio", "nmi", "y"], tend)
        a, b = bench.crossing(w, "m1h", 1.3, False, t1), bench.crossing(w, "bio", 1.3, True, t1)
        figs[f"IORQ has left the PROM before M1 arrives there, by ns ({k})"] = round(a - b, 1)
        figs[f"NMI pin, lowest, V ({k})"] = bench.extremes(w, "nmi", t1 - 5, tend - 1)[0]
        half = d.vdd / 2
        watched.append(watch(w, "y", t1 - 5, tend - 1, 0, f"NMI pad's core side ({k})", half - 0.5, half + 0.5))
        view(views, k, w, t1, t1 + 80, {"IORQ": "iorq", "M1": "m1", "M1 inverted": "m1h", "NMI": "nmi"})
        judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "fast 74LS132 and PROM"}


@scenario("h89_write_enable", H89, "the RAM's write enable from a PROM that sees RD but not WR",
          """The memory decoder PROM U517 makes the RAM's RAS and its write enable, and WR is not among its
          inputs: it sees RD and RFSH, and is enabled by MREQ. Whenever it is enabled and RD is not low it
          calls the cycle a write. So RD must be at the PROM before MREQ enables it and must still be there
          when MREQ shuts it. For the first the board delays MREQ's falling edge with R513 150 ohm and C554
          270 pF between two 74LS132 gates. For the second nothing is added: RD's rising edge reaches the PROM
          through one buffer (12 ns) while MREQ's passes the two gates (30 ns), and the board leans on the PROM
          answering an address more slowly than it lets go (45 against 20 ns, taken from a 74S471's typical
          figures). As a read begins, with RD's pad at its latest and MREQ's at its earliest; as it ends, the
          other way round. The write enable, on 1 kohm and the 24 RAM chips, should not move.""",
          "Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 74LS241, U562A and B, R513 150, C554 270 pF, U517 444-66 "
          "pins 5, 15 and 14, RP507 1k). The PROM's contents are not on the drawing: that it answers \"write\" for RD "
          "high follows from WR not being wired; its type and delays are assumptions; the Schmitt gates have one threshold here")
def h89_write_enable(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t0 = 30.0
    for k, lv, wrd, wmq in (("a read begins", 1, "late", "early"), ("a read ends", 0, "early", "late")):
        d = Deck(ctx, corner, f"h89_wel_{lv}")
        d.pin(arr, "MREQ", "mreq", lv, [(t0, "fall", 1 - lv)], when=wmq)
        d.pin(arr, "RD", "rd", lv, [(t0, "fall", 1 - lv)], when=wrd)
        d.c("mreq", 15)
        d.c("rd", 15)
        d.gate("brd", "hi(v(rd))", ["rd"], tpd=12)                                # U509
        d.ls_in("brd", 4)
        d.c("brd", 25)
        d.gate("mq", "1-hi(v(mreq))", ["mreq", "mreq"], tpd=15)                   # U562A
        d.r("mq", "mqd", 150)
        d.c("mqd", 270)
        d.gate("dm", "1-hi(v(mq))*hi(v(mqd))", ["mq", "mqd"], tpd=15)             # U562B: DMERQ L
        d.c("dm", 15)
        word = d.logic("1-hi(v(brd))", 45)                                        # U517's word: 1 = a read, write enable high
        en = d.logic("1-hi(v(dm))", 20)
        d.ls_out(word, "wel", en=en)
        d.r("vcc", "wel", 1000)
        d.c("wel", 170)
        tend = t0 + 220
        w = d.run(["mreq", "rd", "brd", "dm", "wel"], tend)
        a, b = bench.crossing(w, "brd", 1.3, not lv, t0), bench.crossing(w, "dm", 1.3, not lv, t0)
        figs[f"RD at the pin after MREQ, ns; negative: before ({k})"] = round(bench.crossing(w, "rd", 1.3, not lv, t0) - bench.crossing(w, "mreq", 1.3, not lv, t0), 1)
        figs[f"RD's edge is at the PROM before MREQ's, by ns ({k})"] = round(b - a, 1)
        figs[f"write enable, lowest, V ({k})"] = bench.extremes(w, "wel", t0 - 5, tend - 1)[0]
        watched.append(watch(w, "wel", t0 - 5, tend - 1, 0, f"the RAM's write enable ({k})"))
        view(views, k, w, t0, t0 + 150, {"MREQ": "mreq", "RD": "rd", "PROM enable": "dm", "WE": "wel"})
        judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "a read ends"}


@scenario("h89_gp_latch", H89, "the general purpose port's latch clocked by the end of an OUT",
          """U552 (74LS273) at port F2h holds the ROM disable, the single step enable and the 2 ms interrupt
          enable. Its clock is WR, through the control buffer and a 74LS32 with the PROM's select, and it takes
          the data bus, straight from the CPU's pins, on the rising edge: both gates at their slowest (18 and
          22 ns). At 2.048 MHz: how long is the data still there?""",
          "Zenith Z-89/90 schematic, part 3 of 3, 1981 (U509 74LS241, U553B, U552 443-805 74LS273 pin 11); 5 ns is "
          "taken as the latch's need; bus capacitances are assumptions")
def h89_gp_latch(ctx, corner, arr):
    def chain(d):
        d.ls_in("iorq")
        d.gate("bwr", "hi(v(wr))", ["wr"], tpd=18)
        d.gate("gck", "hi(v(bwr))", ["bwr"], tpd=22)
        d.ls_in("gck", 2)
        return "gck"
    return write_latch(ctx, corner, arr, "h89_gp", H89_T / 2, chain, 5)


# ============================================== Pac-Man and Galaxian (arcade)
PAC = "Pac-Man (arcade)"
GAL = "Galaxian (arcade)"
ARC_T = 6000 / 18.432           # 18.432 MHz by three and by two: 3.072 MHz


@scenario("arcade_clock", (PAC, GAL), "clock from a 3-state buffer with a 220 ohm pull-up into the CLK pad",
          """Both Midway boards divide 18.432 MHz by three and by two and drive the CPU's pin from one section of
          a 3-state buffer that is always enabled, with 220 ohm to +5 V at the pin and nothing in series:
          a 74LS368 on Pac-Man (R20), a 74367 on Galaxian (R55). The flip-flop that makes the clock also clocks
          the video counters, so the CPU's clock is one buffer behind the board's own. At 3.072 MHz into the
          chip's CLK pad with 15 pF and 10 pF more.""",
          "Midway Pac-Man manual, Dec. 1980, logic board sheet (8B 74LS368 pin 5, R20 220R); Midway Galaxian manual, "
          "Feb. 1980, logic board sheet (8D pin 13, R55 220R). The buffer's output is a model")
def arcade_clock(ctx, corner, arr):
    def build(d):
        d.ls_out("q", "clk")
        d.r("vcc", "clk", 220)
        d.c("clk", 10)
    return stage_clock(ctx, corner, "arcade_clock", ARC_T, [("as drawn", build)])


@scenario("pacman_int_ack", PAC, "the vector latch's clock at the end of an interrupt acknowledge",
          """Pac-Man keeps its interrupt vector in a latch that the program loads with an OUT. In the custom bus
          controller 6D, as Midway's own TTL substitute for it shows, half a '139 decodes IORQ and M1: both low
          puts the latch on the bus (the acknowledge), IORQ low with M1 high clocks it (any I/O cycle, with no
          RD, WR or address). When an acknowledge ends both rise from one clock edge. If M1 is high while IORQ
          is still low the decoder says "I/O cycle" for a moment and its return clocks the latch, with the bus
          just let go. M1's pad at its earliest with a light load, IORQ's at its latest with a heavier one; the
          '139 typical (20 ns) and fast (8 ns).""",
          "Midway Pac-Man manual, Dec. 1980: \"Z80 sync bus controller (285)\" board M051-00932-B030 (U0 '139 pins "
          "1-3 and 6, U7 '374 pin 11). The custom chip is taken to do what its substitute does; the '139 as a 74LS139")
def pacman_int_ack(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t1 = 30.0
    for tpd in (20, 8):
        k = f"'139 {tpd} ns"
        d = Deck(ctx, corner, f"pacman_inta_{tpd}")
        d.pin(arr, "IORQ", "iorq", 0, [(t1, "rise", 1)], when="late")
        d.pin(arr, "M1", "m1", 0, [(t1, "rise", 1)], when="early")
        d.c("iorq", 25)
        d.c("m1", 10)
        d.gate("ck", "1-(1-hi(v(iorq)))*hi(v(m1))", ["iorq", "m1"], tpd=tpd)
        d.c("ck", 10)
        w = d.run(["iorq", "m1", "ck"], t1 + 90)
        a, b = bench.crossing(w, "m1", 1.3, True, t1), bench.crossing(w, "iorq", 1.3, True, t1)
        figs[f"M1 is high before IORQ by, ns ({k})"] = round(b - a, 1)
        figs[f"the latch's clock, lowest, V ({k})"] = bench.extremes(w, "ck", t1, t1 + 89)[0]
        watched.append(watch(w, "ck", t1 - 5, t1 + 89, 0, f"vector latch's clock ({k})"))
        view(views, k, w, t1, t1 + 60, {"IORQ": "iorq", "M1": "m1", "vector latch clock": "ck"})
        judge(views, k, watched[-1])
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "'139 8 ns"}


@scenario("pacman_vector_latch", PAC, "the interrupt vector latch clocked by the end of an OUT",
          """The same latch from the other side: an OUT loads it on the rising edge of the decoder's output, one
          '139 (24 ns at its slowest) after IORQ rises, with the data straight from the CPU's pins. At
          3.072 MHz: how long is the data still there when the latch's clock arrives?""",
          "Midway Pac-Man manual, Dec. 1980: board M051-00932-B030 (U0 '139, U7 '374); 5 ns is taken as the latch's "
          "need; bus capacitances are assumptions")
def pacman_vector_latch(ctx, corner, arr):
    def chain(d):
        d.ls_in("wr")
        d.gate("vck", "hi(v(iorq))", ["iorq"], tpd=24)
        d.ls_in("vck", 1)
        return "vck"
    return write_latch(ctx, corner, arr, "pacman_vector", ARC_T / 2, chain, 5)


@scenario("galaxian_write_enable", GAL, "a video RAM write that must wait: the write enable against WR",
          """Galaxian's CPU may write its video RAM only in the blanking. A flip-flop on the board's clock pulls
          WAIT low on T2's rising edge when the RAM is addressed during the picture; a second one, half a
          clock later, takes that to WEN, which shuts the write decoder 8M until the wait is over. That half
          clock later is T2's falling edge: the same edge on which the CPU drops WR. WEN goes low one 7474
          after the board's clock; WR reaches the decoder one buffer after the CPU's pin, and the CPU's own
          clock is that same buffer behind the board's. If WR gets there first the decoder opens until WEN
          arrives, and the byte is written while the picture is using the RAM. WR's pad at its earliest; with
          typical parts (7474 20 ns, 74367 10 ns, 74138 20 ns) and with the 7474 at its slowest and the
          others fast (40, 6 and 12 ns): the write strobe should not move.""",
          "Midway Galaxian manual, Feb. 1980, logic board sheet M051-00866-A015 (6C and 6S 7474, 8D 74367, 8M 74138 "
          "pins 4-6 and 13). Delays are the datasheets' typical and extreme figures",
          expect="double",
          reading="""With typical parts WEN is at the decoder 12 to 26 ns before WR and the strobe does not move. With a
          7474 as slow as its datasheet allows (40 ns) and the buffer and decoder fast, WR is first by 1 to 15 ns
          and at the fast corner the decoder lets a full pulse through. An NMOS Z80A drops WR later after the
          clock edge than this chip does (14 to 28 ns here; the datasheet gives the NMOS part up to 80 ns and no
          minimum), so the original has more room, though no more of a guarantee. The NMOS Z80 case takes half
          of that, 40 ns, as an assumption: WR is then at the pin 47 ns after the clock edge, and WEN is ahead by
          45 ns with typical parts and by 18 ns with the slowest 7474.""")
def galaxian_write_enable(ctx, corner, arr):
    figs, watched, views = {}, [], {}
    t0 = 60.0
    for cpu, tff, tb, tdec, k in ((c, *x) for x in ((20, 10, 20, "typical parts"), (40, 6, 12, "slowest 7474, fast buffer and decoder"))
                                  for c in ("chip", "nmos")):
        d = Deck(ctx, corner, f"galaxian_wen_{tff}" + ("_nmos" if cpu == "nmos" else ""))
        if cpu == "chip":
            d.pin(arr, "WR", "wr", 1, [(t0, "fall", 0)], when="early")
        else:
            d.drive("qw", 1, [(t0 + NMOS_AFTER["WR"], 0)], tr=3)
            nmos_z80(d, "qw", "wr")
        d.c("wr", 10)
        d.gate("wrb", "hi(v(wr))", ["wr"], tpd=tb)                               # 8D
        d.drive("h1", 0, [(t0 - tb, 1)], tr=3)                                    # /1H rises one buffer before the CPU's clock falls
        wq = d.logic("1-lev(v(h1))", tff)                                         # 6S: WEN
        d.ls_out(wq, "wen")
        d.c("wen", 8)
        d.gate("vwr", "1-hi(v(wen))*(1-hi(v(wrb)))", ["wen", "wrb"], tpd=tdec)    # 8M
        d.c("vwr", 15)
        tend = t0 + 140
        w = d.run(["wr", "wrb", "wen", "vwr"], tend)
        a, b = bench.crossing(w, "wen", 1.3, False, t0 - tb - 5), bench.crossing(w, "wrb", 1.3, False, t0 - 5)
        kf = k if cpu == "chip" else f"{k}, NMOS Z80"
        figs[f"WR falls at the pin after the CLK pin's falling edge, ns ({kf})"] = round(bench.crossing(w, "wr", 1.3, False, t0 - 5) - t0, 1)
        figs[f"WEN is low at the decoder before WR is, by ns; negative: WR is first ({kf})"] = round(b - a, 1)
        figs[f"the write strobe, lowest, V ({kf})"] = bench.extremes(w, "vwr", t0 - 20, tend - 1)[0]
        seen = watch(w, "vwr", t0 - 20, tend - 1, 0, f"video RAM write strobe ({kf})")
        label = f"{who(cpu)}, {k.replace(', ', ' and a ')}"
        view(views, label, w, t0 - 20, t0 + 100, {"WR": "wr", "WR buffered": "wrb", "WEN": "wen", "write strobe": "vwr"})
        judge(views, label, seen)
        if cpu == "chip":
            watched.append(seen)
    return {"figures": figs, "watch": watched, "waves": {}, "views": views, "view": "this chip, slowest 7474 and a fast buffer and decoder"}


@scenario("galaxian_latch_write", GAL, "control latch 9N closed by the end of a write",
          """9N (74259) holds the interrupt enable, the star field and the flip bits. It is open while a decode of
          MREQ, the address and WR is low, and keeps what is on its data input when that rises: WR through the
          74367 buffer and the 74138 at their slowest (16 and 27 ns), with the data through the bus
          transceiver. At 3.072 MHz: how long is the data still there when the latch closes?""",
          "Midway Galaxian manual, Feb. 1980, logic board sheet (8D 74367, 8M 74138 pin 9, 9N 74259 pins 13 and 14, "
          "9B 74LS245); 5 ns is taken as the latch's need; bus capacitances are assumptions")
def galaxian_latch_write(ctx, corner, arr):
    def chain(d):
        d.ls_in("iorq")
        d.gate("wrb", "hi(v(wr))", ["wr"], tpd=16)
        d.gate("g9n", "hi(v(wrb))", ["wrb"], tpd=27)
        d.ls_in("g9n", 1)
        return "g9n"
    return write_latch(ctx, corner, arr, "galaxian_latch", ARC_T / 2, chain, 5)


# ============================================== for the results page and site
# Where each machine's circuit was read (circuits/README.md says how far each
# drawing could be trusted).
SCHEMATICS = {
    "ZX80": [("Sinclair circuit diagram", "https://k1.spdns.de/Vintage/Sinclair/80/Sinclair%20ZX80/Tech%20specs/ZX80%20Schematics.gif"),
             ("redrawn by Grant Searle", "http://searle.x10host.com/zx80/zx80.pdf")],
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
    "Sega Master System": [("Sega Master System service manual, PAL board 171-5534", "http://www.smspower.org/uploads/Development/SegaMasterSystemServiceManual.pdf")],
    "MSX2 (Philips NMS 8245)": [("Philips NMS 8245 service manual", "http://www.msxarchive.nl/pub/msx/mirrors/hanso/service_manuals/philipsnms8245sm.pdf")],
    "MSX (Yamaha YIS-503)": [("Yamaha CX5M / YIS-503F service manual", "https://archive.org/details/yamahacx5myis503sm"),
                             ("Technical Summary (the wait generator)", "https://archive.org/details/yamahacx5myis503ts")],
    "Sam Coupé": [("MGT drawing 100889 rev. C, at World of Sam", "https://www.worldofsam.org/products/internal-pcb")],
    "MSX2 (Panasonic FS-A1)": [("schematic redrawn from a board by BABAX, 2015; not Matsushita's",
                                "https://web.archive.org/web/2020/http://niga2.sytes.net/msx/FS-A1_PWB-REV02_schematic_REV01a.pdf")],
    "MSX2 (Sony HB-F1XD)": [("Sony HB-F1XD service manual", "https://archive.org/details/sonyhbf1xdsm")],
    "MSX (Casio MX-10)": [("schematic redrawn from a board by Daniel Padilla, 2020; not Casio's", "https://github.com/dproldan/Casio-MX-10-MSX")],
    "Sharp MZ-80K": [("Sharp MZ-80K service manual", "https://archive.org/details/mz-80k-service-manual-eu")],
    "Santaka-002 (ZX Spectrum clone)": [("factory drawing ЦЮ5.195.048, sheets 31 and 32", "https://github.com/0ddjob/Santaka002_PLA")],
    "Spectravideo SV-328": [("Spectravideo SVI 318/328 circuit diagrams, v. 1.5 (the Mk I board)", "https://archive.org/details/STMASVI318328")],
    "ColecoVision": [("console schematic redrawn from a rev. J board by ChildOfCV, 2021; not Coleco's",
                      "https://colecovisionadam.com/Coleco/adam/Documents/Manual/Console-Schematic.pdf"),
                     ("Coleco's Technical Manual (parts list and scope pictures; its schematic sheet is missing)",
                      "https://cvaddict.com/manuals/Colecovision_Technical_Manual.pdf")],
    "BBC Micro (Acorn Z80 Second Processor)": [
        ("Acorn Z80 Second Processor service manual", "https://acorn.huininga.nl/pub/docs/manuals/Acorn/Z80%20Second%20Processor/Z80%20Second%20Processor%20Service%20Manual.pdf"),
        ("Acorn Information vol. 1 (the drawing on one page)", "https://4corn.co.uk/archive/docs/Acorn%20Information%20-%20Volume%201-opt.pdf")],
    "Pentagon 128K": [("schematic album, S. V. Gushchin, SKS, Moscow 1994",
                       "https://web.archive.org/web/20060507221614id_/http://www.zxspectrum.it/doc/Pentagon.pdf")],
    "Pac-Man (arcade)": [("Midway Pac-Man parts and operating manual, Dec. 1980",
                          "https://arcarc.xmission.com/PDF_Arcade_Bally_Midway/Pac-Man_Parts_and_Operating_Manual_(Dec_1980).pdf")],
    "Galaxian (arcade)": [("Midway Galaxian parts and operating manual, Feb. 1980",
                           "https://arcarc.xmission.com/PDF_Arcade_Bally_Midway/Galaxian_Parts_and_Operating_Manual_(Feb_1980).pdf")],
    "Heathkit H89": [("Zenith Data Systems Z-89/90 schematic, part 3 of 3 (CPU logic board), 1981", "https://archive.org/details/z8990schematics")],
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
        "risen. No logic level is reached. With the lead's and the track's inductance the line swings further, to a peak of 0.9 to 1.2 V at the typical and fast corners: into the band between the TTL levels, while nothing reads the bus."),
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
    "chip_ground_bounce": (
        "Ground bounce",
        "The address pads switch together and the die's ground moves against the board's. Does an input, or the clock, see an edge that was never on its pin?",
        "With the three ground pads joined into one socket pin (15 nH) and all sixteen switching: yes. The die's ground moves 0.8 to 2.3 V, an input resting at 2.4 V is read low for 2 to 3 ns, a line held low lifts to 1.5 to 2.5 V, and at the fast corner the core gets an extra clock pulse of 0.9 ns while CLK is low. With each ground pad on its own lead (5 nH): 0.4 to 1.4 V, the clock is not touched, and only the input at 2.4 V is misread, at the fast corner. The leads and the die's 200 pF are estimates. Fix: every ground pad on its own short path to a ground plane."),
    "chip_neighbour_pins": (
        "Crosstalk",
        "An input rests on a pull-up between two outputs that fall together. Do their edges pull it through the pad's threshold?",
        "No. On 10 kΩ it dips to 3.4 V at the lowest with 6 cm of track side by side and to 2.4 V with 15 cm; on 1 kΩ to 3.0 V. The pad's core side does not move. The couplings are estimates: 0.5 pF/cm and a factor of 0.3 to 0.4."),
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
    "yis503_clock": (
        "Clock",
        "An open-collector relay driver with 82 Ω up and 68 Ω in series: one core clock per edge, with and without the filter capacitor?",
        "Yes. 0.3 V to the supply; 20 ns rise without the filter, 60 ns with its 270 pF, which takes 7 to 8 ns off the high half."),
    "yis503_m1_wait": (
        "Wait state",
        "WAIT is let go onto 680 Ω after the wait state's rising edge: is it high again when the next falling edge looks?",
        "Yes: one wait state, with 96 to 105 ns to spare. The pin rises from 0.8 to 2.0 V in 9 to 23 ns."),
    "yis503_printer_latch": (
        "Printer latch",
        "The printer latch is clocked through a buffer and two gates after WR rises: is the data still there?",
        "Yes: for 61 to 65 ns after the latch's clock; 5 ns is taken as its need."),
    "sam_clock": (
        "Clock",
        "One core clock per edge at 6 MHz, straight from the ASIC?",
        "Yes: rail to rail, 4 to 10 ns rise; the low half is 79 to 82 ns of 167."),
    "sam_reset": (
        "Reset",
        "RESET is a bare 10 kΩ and 47 µF, a ramp of half a second with the clock running: does the pad's core side rise once?",
        "Yes, once, when the pin passes 1.5 to 1.7 V. A plain input pad in its place would switch 13 to 17 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated."),
    "sam_sound_write": (
        "Sound chip write",
        "The sound chip takes the bus as the CPU's own WR rises, at 6 MHz: is the data still there for 20 ns?",
        "Yes: for 71 to 74 ns after WR has risen."),
    "fsa1_clock": (
        "Clock",
        "A 74LS367 with 270 Ω up and 100 pF down at the pin: one core clock per edge?",
        "Yes: 0.5 to 0.6 V low, within 0.1 V of the supply high. The resistor and the 100 pF make the rising edge, and the two halves stay within 7 ns of each other."),
    "fsa1_wait": (
        "Wait state",
        "WAIT is let go onto 1.5 kΩ after the wait state's rising edge: is it high again when the next falling edge looks?",
        "Yes: one wait state, with 80 to 96 ns to spare. What the S1985 does inside is taken from Yamaha's earlier chip."),
    "hbf1xd_clock": (
        "Clock",
        "The V9938's NMOS output with 680 Ω up and no buffer: one core clock per edge?",
        "Yes, lopsided: 0.4 to 0.5 V low, 0.4 V under the supply high (4.1 V peak to peak, as Sony's sheet prints), and a rising edge that is the resistor's. The core's low half is 104 to 122 ns of 279, its high half 158 to 176."),
    "hbf1xd_wait": (
        "Wait state",
        "Here WAIT rises on 4.7 kΩ: is it through the pad's threshold in the half clock it has?",
        "Yes with the slots empty (30 pF): 49 to 59 ns to spare. With 60 pF on the line 1 to 14 ns are left as drawn; the chip's lead and the track cost 3 ns, and at the slow corner WAIT is then 2 ns late: a fetch takes one more clock, which is slower and not wrong. The race is the board's: an NMOS Z80 taken to switch at 1.4 V has 2 to 14 ns at 60 pF and is 12 ns late at the slow corner's 4.5 V, and the line is never at 2.0 V the 70 ns ahead of the edge that its datasheet asks for. The S1985's inside is taken from Yamaha's earlier chip, and the capacitances are guesses."),
    "mx10_clock": (
        "Clock",
        "The video chip's NMOS output with nothing to lift it: is its high level enough for the pad?",
        "Yes: the pin swings from 0 V to 1.2 V under the supply (3.3 to 4.3 V) and the Schmitt pad gives one core clock per edge, its high half 126 to 135 ns of 279. The output's high level is the model's."),
    "mx10_wait": (
        "Wait state",
        "WAIT reaches the CPU through a 74LS08 after the 2 kΩ line: one wait state?",
        "Yes: one wait state, with 75 to 88 ns to spare. The pad sees the gate's edge, not the pull-up's."),
    "mz80k_clock": (
        "Clock",
        "A 74LS244 with a 330 Ω pull-up at 2 MHz: one core clock per edge?",
        "Yes: 0.4 to 0.5 V to the supply, equal halves."),
    "mz80k_ram_strobes": (
        "RAM strobes",
        "MREQ rises and RFSH falls on one clock edge, both through one buffer chip: a RAS pulse on all three RAM banks after an opcode read?",
        "No. With the buffer's sections alike RFSH reaches the refresh gate 1 to 2 ns after MREQ has left it; with MREQ's "
        "section slow and RFSH's fast the two overlap by 8 to 9 ns, less than the gate's own delay, and nothing comes "
        "out. RAS, the select and CAS switch as often as they should; the row address is held 180 to 198 ns."),
    "mz80k_vram_write": (
        "Video RAM write",
        "WR and MREQ rise on one clock edge; one ends the write, the other turns the video RAM's address back to the display: which wins?",
        "The write enable, by 3 to 8 ns: it is high 54 to 71 ns after the clock edge and the address moves after that. The margin is the board's own, two gates against three; the chip's worst pin order takes 1 ns of it."),
    "santaka_clock": (
        "Clock",
        "A PLA's open-collector output on a pull-up whose value the drawing does not give: one core clock per edge?",
        "Yes with 330 Ω and with 1 kΩ. The rising edge is the resistor's: with 1 kΩ the core's high half shrinks to 119 to 124 ns of 286."),
    "santaka_reset": (
        "Reset",
        "RESET is a bare resistor and capacitor: does the pad's core side rise once?",
        "Yes, once, when the pin passes 1.5 to 1.6 V. A plain input pad in its place would switch 9 to 11 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated."),
    "santaka_port_fe": (
        "Port FE latch",
        "The border and sound latch is clocked by WR after two gates as the write ends: is the data still there?",
        "Yes: for 83 to 87 ns after the latch's clock; 5 ns is taken as its need."),
    "sms_clock": (
        "Clock",
        "One core clock per edge from the video chip, wired straight to the pin?",
        "Yes: rail to rail, 4 to 11 ns rise, whether the video chip's output is taken weak or strong."),
    "sms_reset": (
        "Reset",
        "RESET is a bare 100 kΩ and 10 µF, a ramp of a second with the clock running: does the pad's core side rise once?",
        "Yes, once, when the pin passes 1.5 to 1.7 V. A plain input pad in its place would switch 9 times on the same ramp: this board needs the Schmitt pad the chip has. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated."),
    "sms_ram_refresh": (
        "RAM refresh",
        "The work RAM refreshes itself on the CPU's RFSH, and must not be selected then: how soon after MREQ does RFSH come?",
        "Sooner than from an NMOS Z80: RFSH is low at the RAM 2 ns after MREQ is high at the pin, and 25 to 57 ns after it with C125 (180 pF) fitted. Each edge is clean. Whether the RAM's enable is gone by then is up to two custom chips whose delays are not published: the first thing to check on a board."),
    "nms8245_clock": (
        "Clock",
        "One core clock per edge from the S-3527 through 94 Ω, with no pull-up?",
        "Yes: rail to rail, 6 to 9 ns rise."),
    "nms8245_fdc_write": (
        "Floppy controller write",
        "The floppy controller takes the bus as the CPU's WR rises: is the data still there for the 70 ns it asks?",
        "Yes: for 128 to 131 ns after WR has risen."),
    "arcade_clock": (
        "Clock",
        "A 3-state buffer with only 220 Ω to +5 V drives the pin on both Midway boards: one core clock per edge?",
        "Yes: 0.6 to 0.8 V to the supply, 13 to 14 ns rise, equal halves."),
    "pacman_int_ack": (
        "Interrupt acknowledge",
        "IORQ and M1 rise together as an interrupt acknowledge ends, and the decoder takes IORQ low with M1 high for an I/O cycle that clocks the vector latch: does it?",
        "No. M1 is high 1.5 to 4 ns before IORQ, far less than the '139 needs to answer, even a fast one: the latch's clock does not move."),
    "pacman_vector_latch": (
        "Vector latch",
        "The vector latch is clocked when IORQ rises, one '139 later: is the data still there?",
        "Yes: for 125 to 128 ns after the latch's clock; 5 ns is taken as its need."),
    "galaxian_write_enable": (
        "Write enable",
        "A write to the video RAM during the picture must wait: WEN shuts the write decoder on the clock edge on which the CPU drops WR. Which is there first?",
        "WEN, by 12 to 26 ns with typical parts. With the slowest 7474 its datasheet allows (40 ns) and a fast buffer and decoder, WR is first by 1 to 15 ns, and at the fast corner a full write pulse gets out while the picture is using the RAM. This chip drops WR 14 to 28 ns after the clock edge. An NMOS Z80A taken to drop it after 40 ns, half of what its datasheet allows, leaves WEN 18 ns ahead even with those parts: the board counts on a CPU that slow."),
    "galaxian_latch_write": (
        "Control latch",
        "Control latch 9N closes when WR, through a buffer and a decoder, rises: is the data still there?",
        "Yes: for 104 to 108 ns after the latch closes; 5 ns is taken as its need."),
    "sv328_clock": (
        "Clock",
        "An open-collector 7406 and 220 Ω make the clock: one core clock per edge?",
        "Yes: 0.2 to 0.3 V to the supply, 13 ns rise; the high half is 135 to 136 ns of 279."),
    "sv328_m1_wait": (
        "Wait state",
        "The wait flip-flops are clocked ahead of the CPU and look at M1 straight from its pin: one wait state in every opcode fetch?",
        "Yes: one wait state, with 127 to 150 ns to spare, whether the flip-flops' clock leads the CPU's by 15 or by 35 ns. WAIT comes from a totem-pole output: the pin rises from 0.8 to 2.0 V in 2 ns."),
    "sv328_vdp_write": (
        "Video chip write",
        "The video chip's write strobe is IORQ through four gates, with no WR in it: is the data still on the bus when CSW rises?",
        "Yes: for 52 to 56 ns after CSW with every gate at its slowest, against the 30 ns taken as the video chip's need."),
    "coleco_clock": (
        "Clock",
        "A 74LS74 output helped up by a PNP transistor, then 47 Ω: one core clock per edge?",
        "Yes: 0 V to the supply, 13 ns rise; the core's low half is 129 to 132 ns of 279. At 5 V and above the transistor model saturates, and as it is switched off its stored charge lifts the pin to 0.8 V over the supply for a few ns before the falling edge; at 4.5 V it does not. Q2's type is a guess and the kick is the model's: one to look at with a scope."),
    "coleco_wait": (
        "Wait state",
        "The wait flip-flop toggles on the very clock edge on which the CPU looks at WAIT: has the chip looked before WAIT changes?",
        "Yes, by 9 to 13 ns with typical parts and by 2.5 to 6 ns if the 74LS05 is a fast one (8 ns): WAIT changes at the pad's core side 14 to 22 ns after the edge, and the chip looks 8 to 12 ns after it. An NMOS Z80 asks for no hold time here. It is the thinnest margin on this board and the first thing to check on a real one."),
    "coleco_io_decoder": (
        "I/O decoder",
        "WR is a select input of the I/O decoder: is the video chip's read strobe pulsed as a write to it begins or ends?",
        "No. IORQ is low with WR high for 0.2 to 2.2 ns at either end, which a 74LS138 does not answer, typical or fast: CSR does not move."),
    "bbcz80_clock": (
        "Clock",
        "6 MHz from a 74S04 with a 2N3906 pulling the high level up and nothing in series: one core clock per edge?",
        "Yes: 0 V to within 0.1 V of the supply, 6 ns rise, halves of 81 and 85 ns. As on the ColecoVision the transistor model, saturated at 5 V and above, kicks the pin to 0.8 V over the supply for a few ns before each falling edge; the core's clock does not notice."),
    "bbcz80_rom_wait": (
        "ROM wait state",
        "The boot ROM's wait state reaches the WAIT pin through a flip-flop and four gates in half a 6 MHz clock: in time for the chip?",
        "Yes: WAIT is low at the pad's core side 22 to 26 ns before the chip looks with typical parts, 8 to 12 ns before with slow 74LS132 gates, and each read gets one wait state. The chip looks 8 to 12 ns after the clock edge, later than an NMOS Z80B's datasheet asks for WAIT, so it is the easier customer here; with every part at its slowest the path is longer than the half clock for any Z80."),
    "bbcz80_rom_latch": (
        "ROM paging latch",
        "The latch that pages the boot ROM out is cleared by M1, MREQ and A15 together; as a fetch ends the refresh address may raise A15 while the others leave. A pulse?",
        "No. A15 is high within 2 ns of M1, about when M1's inverter lets go: whatever overlap there is is far shorter than the 74LS11 needs, and the latch's clear does not move."),
    "pentagon_clock": (
        "Clock",
        "A 74ALS04 with only 10 kΩ to +5 V: its high level stays a volt under the supply. Enough for the pad?",
        "Yes: the pin swings from 0 V to 1.0 V under the supply (3.5 to 4.5 V) and the Schmitt pad gives one core clock per edge, the halves within 6 ns of each other. The output's high level is the model's."),
    "pentagon_reset": (
        "Reset",
        "RESET sits on a bare 10 kΩ and 10 µF: does the core see one edge as the capacitor charges?",
        "Yes, once, when the pin passes 1.5 to 1.6 V. A plain input pad in its place would switch 9 to 11 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated."),
    "pentagon_dos_latch": (
        "TR-DOS latch",
        "The TR-DOS latch is preset by M1, MREQ and the address; as a fetch from the disk ROM ends the refresh address may raise A14 while the others leave. A dip?",
        "No. A14 is high 0.5 to 2.2 ns after M1 and has one gate more to pass: the preset, with 270 pF on it, does not move."),
    "zx80_clock": (
        "Clock",
        "No transistor here: two open-collector 74LS05 outputs pull the clock low and 330 Ω pulls it up. One core clock per edge?",
        "Yes. The pin swings from 0.25 V to the supply, rising in 15 ns, and the core's halves are 158 and 150 ns of 308."),
    "zx80_reset": (
        "Reset",
        "RESET sits on a bare 220 kΩ and 1 µF: does the core see one edge as the capacitor charges?",
        "Yes, once, when the pin passes 1.6 V. A plain input pad in its place would switch 7 to 9 times. The wave on the pin is 0.3 V of clock noise, an assumption, and the ramp is shortened to 20 µs so that it can be simulated."),
    "zx80_load_pulse": (
        "Video load pulse",
        "A pulse of 23 to 33 ns at every rising clock edge loads the video shift register unless MREQ is low. As T3 begins MREQ is still low, but rises from that very edge. Is the pulse over before it does?",
        "With typical parts, just: by 7 ns at the typical corner and 22 ns at the slow one; at the fast corner the two overlap by 2.5 ns, which the gate swallows. With a fast flip-flop and inverter they overlap by up to 12 ns and the load line dips to 0.9 V: on such a board the shift register may be loaded in the middle of every character. The board counts on a CPU slow to raise MREQ, and this chip does it 5 to 20 ns after its clock edge. An NMOS Z80A taken to do it after 42 ns, half of what its datasheet allows, is 38 to 66 ns clear of the pulse. Fix: none to count on. 150 Ω in series with MREQ or a diode and 1 kΩ hold it back by 1 to 2 ns, which keeps the load line over 2.0 V here with 10 ns of overlap left."),
    "pentagon_ay_strobes": (
        "Sound chip strobes",
        "Sinclair's 128K lets RD onto the sound chip's BDIR and gets a pulse after every read. Does the Pentagon's decoder, plain gates on IORQ, WR and M1, do anything like it?",
        "No. RD is not in it. BDIR and BC1 each rise once as a write begins and fall once as it ends. As it ends BC1 outlasts BDIR by 7 to 12 ns, two gates' worth and the board's own: far less than the chip takes to answer a read."),
    "h89_clock": (
        "Clock",
        "A 7492 with 330 Ω to +5 V drives the CPU, four flip-flops and three card connectors: one core clock per edge?",
        "Yes: 0.3 V to the supply, 34 to 36 ns rise with 45 pF on the net, the halves within 5 ns of each other."),
    "h89_nmi_decoder": (
        "NMI decoder",
        "The PROM that pulls NMI is enabled by IORQ low and M1 high, and both rise together as an interrupt acknowledge ends: does NMI see an edge?",
        "No. M1 passes one gate more on the way: IORQ has left the PROM 13 to 15 ns before M1 arrives with typical parts, 6 to 8 ns before with a fast 74LS132. The NMI pin stays on its pull-up."),
    "h89_write_enable": (
        "RAM write enable",
        "The RAM's write enable comes from a PROM that takes any cycle without RD for a write: does it move as a read begins or ends?",
        "No. As a read begins RD is at the PROM 44 to 56 ns before the delayed MREQ. As it ends RD's edge is there 19 ns before MREQ's, inside the 25 ns the PROM is taken to forgive, and the write enable dips 0.1 V. That margin is the board's own and rests on an assumed PROM; the chip's pins take 1 to 2 ns of it, RD rising that much before MREQ at worst."),
    "h89_gp_latch": (
        "Port latch",
        "The port latch is clocked by WR through a buffer and a 74LS32 as an OUT ends: is the data still there?",
        "Yes: for 189 to 192 ns after the latch's clock; 5 ns is taken as its need."),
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
    "ZX80": "Read from Sinclair's own drawing, checked against Grant Searle's redrawing and a photograph of a board. There is no "
            "ULA: 21 TTL chips, and the picture is made by the CPU fetching it, so the CPU's strobes are in the video path. "
            "NMI, WAIT and BUSRQ rest on 1 kΩ with nothing else on them, and INT is address line A6. The forced NOPs (eight "
            "open-collector outputs against 1 kΩ in each data line) let go three gates after M1 rises, and the character "
            "latch is shut by the clock divider before the CPU sees the edge: neither depends on how fast the CPU's pads "
            "are, and they are not simulated.",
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
ABOUT[SMS] = ("Every CPU strobe goes only into the video chip, the I/O chip, the RAM, the ROM and the connectors: the board "
              "has no gate, decoder or latch of its own on them. NMI and INT come from the video chip, with no pull-up drawn; "
              "WAIT and BUSRQ rest on 4.7 kΩ.")
ABOUT[NMS] = ("Every CPU strobe goes only into the S-3527, the M60003A gate array and the cartridge slots: the wait state, the "
              "memory mapper and the RAM's strobes are made inside them and are not simulated. NMI and BUSRQ are tied to +5 V.")
ABOUT[YIS] = ("Read from the service manual of the CX5M / YIS-503F, the same computer with the sound-module connector; the "
              "plain YIS-503's own manual was not found. The slot selects and the RAM's strobes are made inside the YM5214 "
              "and are not simulated. NMI and BUSRQ rest together on 1 kΩ.")
ABOUT[SAM] = ("Only the ASIC stands between the CPU and the rest: paging, the RAM's strobes, WAIT (through 330 Ω) and INT "
              "(through 330 Ω, no pull-up) are made inside it and are not simulated. NMI is a bare button to ground on 4.7 kΩ.")
ABOUT[FSA1] = ("Read from a schematic that a hobbyist redrew from a board; no Matsushita drawing was found. The address and "
               "data lines carry 100 to 240 pF to ground each, which slows the pads' edges and is not simulated; the "
               "mapper and the RAM's strobes are inside the S1985 and a gate array.")
ABOUT[HBF] = ("The mapper, the RAM's strobes and the wait state are inside the S1985 and a gate array: what the wait "
              "generator does there is an assumption. INT and BUSRQ rest on 4.7 kΩ.")
ABOUT[MX10] = ("Read from a schematic that a hobbyist redrew from a board; no Casio drawing was found. MREQ, RD and WR go "
               "straight to the two RAM chips' RAS, output enable and write enable, with CAS from the gate array: not "
               "simulated. NMI and BUSRQ are tied to +5 V. The Casio PV-7 is a different board, and no schematic of it was "
               "found.")
ABOUT[MZ] = ("Every control output of the CPU passes one 74LS244 before it meets the board. NMI, BUSRQ and WAIT are tied "
             "together on 1 kΩ; INT comes from a 7406 on 3.3 kΩ. The RAM's write enable, the 8255 and the 8253 are not "
             "simulated.")
ABOUT[SANTAKA] = ("A Lithuanian clone with its video timing in three programmed logic arrays. The factory drawing prints "
                  "neither resistor values nor part types: types are told from pinouts, and two values are tried for the "
                  "clock's pull-up. The upper RAM's strobes pass two RC delays of unknown value and are not simulated. NMI rests on "
                  "a bare pull-up as on Sinclair's boards: what the Spectrum's NMI tab shows applies here as far as the tracks "
                  "run alike, and was not tried on this board. RFSH goes to the connector only, and there is no sound chip.")
ABOUT[SVI] = ("The Mk I board of discrete TTL, drawn in its 16K form; the Mk II with a gate array was not read. The RAM's "
              "strobes come from three flip-flops on the two clock phases, and its write enable from RD alone (WR goes only "
              "to the expansion connector): not simulated. NMI comes from a 74LS32, INT from a 74LS08 on 3.3 kΩ.")
ABOUT[COL] = ("Read from a schematic that a hobbyist traced from a board, checked against a second trace and against the "
              "parts list and scope pictures of Coleco's own Technical Manual, whose schematic sheet is missing from every "
              "scan found. RD goes nowhere on the board; the video chip's interrupt is wired straight to NMI with no pull-up.")
ABOUT[BBC] = ("The BBC Micro itself has a 6502: this is Acorn's Z80 Second Processor, which it runs CP/M on over the Tube. The "
              "RAM's strobes are made from M1, MREQ and the clock by gate delays alone, and the Tube chip takes RD and WR "
              "straight from the pins: not simulated. NMI and INT come from the Tube chip with no pull-up. No schematic of "
              "Torch's Z80 card was found.")
ABOUT[PENT] = ("Read from a publisher's album of 1994: no factory drawing exists for this board, and its logic is Soviet 74ALS. "
               "The RAM runs one cycle in every clock period, gated by a flip-flop that looks at RFSH and MREQ just before "
               "each rising clock edge: not simulated. NMI is driven by a one-shot (its trigger is the MAGIC button on the M1 pin "
               "itself), so it is not left to rise on a pull-up as on Sinclair's boards; RFSH does not touch RAS. "
               "WAIT and BUSRQ rest on 10 kΩ, and the clock is never stopped.")
ABOUT[PAC] = ("The custom bus controller 6D is taken to do what Midway's own TTL substitute board for it does. WR is not "
              "connected to anything: a write is \"selected and not reading\", timed by the video clock, and that path is not "
              "simulated. WAIT is a plain decode of the select, RD and the video phase; INT comes straight from a flip-flop "
              "that the program clears.")
ABOUT[GAL] = ("NMI comes straight from a flip-flop set by the vertical blanking and cleared by the program; IORQ and M1 are "
              "not connected to anything. RESET is a 10 kΩ and 10 µF ramp through a plain 7404 and a 7402.")
ABOUT[H89] = ("Read from Zenith's own drawing of the 1981 CPU logic board, the one with PROM decoders; the terminal board, "
              "which has a Z80 of its own, was not read. Every address passes two transparent latches that IORQ or a delayed "
              "MREQ closes. The PROMs' contents are not on the drawing. CAS comes from a flip-flop on the CPU's clock: not "
              "simulated. RESET comes from a gate, timed to M1; INT straight from a 74LS148; WAIT and BUSRQ rest on 1 kΩ; "
              "HALT and BUSAK are not connected.")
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
