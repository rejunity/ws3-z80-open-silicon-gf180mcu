#!/usr/bin/env python3
"""bench.py - the chip's pads and a board around them, in one ngspice deck.

The pads are the PDK's own transistor netlists (gf180mcu_fd_io bi_t, in_c,
in_s), tied as chip_top ties them (4 mA, slow slew, CMOS inputs), at the
corners of spice/pads.py (tt 25 C 5 V, ss 125 C 4.5 V, ff -40 C 5.5 V; the
board's supply is the chip's). Their data and enable pins are driven at the
times OpenSTA gives for this layout (arrivals.json: ns after the CLK pin's
edge), so a pin moves when the chip would move it.

The board's parts are macromodels, good for levels, loading and delays and
no more than that:

  LS-TTL    input: a Schottky diode to an 18 kohm pull-up (0.24 mA at 0.4 V)
            with a clamp to ground and 3 pF; switches at 1.3 V. A gate is a
            function of its inputs' levels, an RC of its propagation delay
            (so a pulse much shorter than the delay does not pass, as in the
            part) and a totem-pole output: 35 ohm to ground, 120 ohm and two
            diode drops to the supply (3.5 V unloaded, 30 mA short-circuit).
  NMOS LSI  an output that pulls down as a saturating resistor and up as a
            source follower: ROMs, RAMs, ULAs, peripheral chips, and the
            NMOS Z80 itself as the reference a scenario compares with.
  wiring    capacitors, lossless lines (T), diodes and NPN transistors with
            generic switching models.

What a scenario watches is counted at TTL levels: a node is low under 0.8 V
and high over 2.0 V, and switches when it goes from one to the other.
"""
import bisect, json, os, re, shutil, subprocess, sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "spice"))
import pads  # noqa: E402

VIL, VIH = 0.8, 2.0
BI, IN_C, IN_S = "gf180mcu_fd_io__bi_t", "gf180mcu_fd_io__in_c", "gf180mcu_fd_io__in_s"
PDK = pads.PDKS["gf180mcu"]

# generic parts: LS-TTL levels, small-signal diodes, a fast switching NPN
# (ZTX313 / 2N2369 class: 500 MHz, 13 ns storage). The board stays at 25 C
# at every corner (temp=25 on its diodes and transistors): the corner is the
# chip's.
PARTS = r"""
.func hi(x) {0.5*(1+tanh((x-1.3)/0.08))}
.func lev(x) {0.5*(1+tanh((x-0.5)/0.03))}
.func pos(x) {0.5*(x+sqrt(x*x+1e-4))}
.model dsch d(is=2e-8 n=1.05 rs=30 cjo=1p)
.model dclamp d(is=1e-8 n=1.1 rs=8 cjo=1p)
.model dsi d(is=1e-14 n=1.0 rs=2)
.model dbat85 d(is=2.1e-7 n=1.02 rs=2.6 cjo=11p vj=0.2 m=0.39 bv=33)
.model d1n4148 d(is=2.52n rs=0.568 n=1.752 cjo=4p m=0.4 tt=6n bv=75)
.model npnsw npn(is=1e-14 bf=80 br=2 rb=30 rc=2 re=0.3 cje=4p cjc=3p tf=0.3n tr=12n vaf=60)
.model sws sw(vt=0.5 vh=0 ron=100 roff=1e12)
.func rail(x) {(x+sqrt(x*x+1e-6))}
"""


def context(pdk_dir, build, ngspice=None):
    """The simulation context of spice/pads.py for one build directory"""
    ctx = {"pdk": PDK, "pdk_name": "gf180mcu", "root": pdk_dir, "build": os.path.abspath(build),
           "ngspice": pads.tool("ngspice", ngspice, who="circuits")}
    pads.setup("gf180mcu", pdk_dir, ctx["build"], None)
    for k in PDK["corners"]:
        os.makedirs(os.path.join(ctx["build"], k), exist_ok=True)
        shutil.copy(os.path.join(ctx["build"], ".spiceinit"), os.path.join(ctx["build"], k, ".spiceinit"))
    return ctx


def find_pdk(root=None):
    """gf180mcuD of the PDK the Makefile fetched (any version: the pads'
    netlists and their ngspice models are the same in those the chip used)"""
    import glob
    roots = [root] if root else [os.path.join(HERE, "..", "gf180mcu", "ciel"),
                                 os.path.join(os.environ.get("PDK_ROOT", ""), "ciel"),
                                 os.path.join(os.environ.get("CIEL_HOME", os.path.expanduser("~/.ciel")), "ciel")]
    for r in roots:
        for d in sorted(glob.glob(os.path.join(r, "gf180mcu", "versions", "*", "gf180mcuD"))):
            if os.path.isfile(os.path.join(d, PDK["netlist"])):
                return os.path.abspath(d)
    sys.exit("circuits: no gf180mcuD found (make clone-pdk, or --pdk-root DIR with gf180mcu/versions/*/gf180mcuD)")


class Arrivals:
    """arrivals.json: when a pad's A / OE moves after a CLK pin edge"""

    def __init__(self, path=os.path.join(HERE, "arrivals.json")):
        self.doc = json.load(open(path))["corners"]

    def at(self, corner, pad, pin, edge, trans, which="nom"):
        """ns after the CLK pin's `edge` (rise / fall) at which `pin` of
        `pad` goes `trans` (r / f): the middle of the nominal window"""
        lo, hi = self.doc[self._c(corner, which)]["arrivals"][pad][pin][edge][trans]
        return (lo + hi) / 2

    def skew(self, corner, pad, kind):
        """the worst wrong-drive time of a pad over the corner's min / nom /
        max wiring: (ns, pad); kind on / off (arrivals.py)"""
        v = [(self.doc[k]["skews"][p][kind][1], p) for k in self.doc if k.endswith(self._c(corner, "")[1:])
             for p in ([pad] if isinstance(pad, str) else pad)]
        return max(v)

    def span(self, corner, pad, pin, edge, trans):
        """(earliest, latest) ns over the corner's min / nom / max wiring"""
        v = [self.doc[self._c(corner, w)]["arrivals"][pad][pin][edge][trans] for w in ("min", "nom", "max")]
        return min(x[0] for x in v), max(x[1] for x in v)

    def nmi_sample(self, corner):
        """ns after the CLK pin's falling edge by which the NMI pad's core
        side must have risen for the falling-edge sampler to see it high"""
        return self.doc[self._c(corner, "nom")]["nmi_sample"]["y_rising"]

    @staticmethod
    def _c(corner, which):
        lib = PDK["corners"][corner][0]
        return f"{which}_{lib}"


# ngspice runs at a time, whatever the number of threads that want one: scenarios run their cases side by side
DAMPED = ["option itl4=200", "option xmu=0.49"]
SLOTS = [threading.BoundedSemaphore(os.cpu_count() or 2)]
RUNS = [0]                             # ngspice runs finished, for run.py's progress lines
COUNT = threading.Lock()
CLAMPED = []                           # the decks that ran only with the rail clamp, at a corner that has none


def slots(n):
    SLOTS[0] = threading.BoundedSemaphore(max(1, n))


# What stands between the die's pad and the node a scenario calls the pin, in the decks run "with parasitics"
# (a context with "wiring": WIRING). Estimates, not measurements:
#   l_pkg    nH  a bond wire (2), the trace of an adapter to the DIP-40 footprint (8), a pin in its socket (5).
#                A moulded DIP-40's own leads are 4 nH in the middle of a side to 18 nH at its ends.
#   c_pkg    pF  at the pin: adapter pad, pin and socket contact
#   l_track  nH  6 cm of track on a two-layer board with no ground plane, 10 nH/cm
#   damp     ohm across each inductance: the losses (skin effect, the laminate, radiation) that give a
#                board's ringing a Q of 10 to 30 at 100 MHz
WIRING = {"l_pkg": 15.0, "c_pkg": 2.0, "l_track": 60.0, "damp": 1000.0}


def moscaps(mc):
    """The PDK's MOS capacitors as plain ones, for a deck whose chip rails are not ideal sources. The PDK's are
    C(V) = C0 (a + b tanh(...)) behavioural capacitors, which ngspice cannot start a transient on once the
    voltage across them is free to move; in the pads they sit between the rails (and in the ESD clamp's
    trigger), biased far into inversion, where C(V) is flat at C0 (a + b)."""
    k = {"ff": 0.9, "ss": 1.1}.get(mc, 1.0)
    L = []
    for name, a, b in (("cap_nmos_03v3", 0.002003, 0.00198), ("cap_pmos_03v3", 0.001998, 0.00196),
                       ("cap_nmos_06v0", 0.001107, 0.00107), ("cap_pmos_06v0", 0.001107, 0.00107),
                       ("cap_nmos_03v3_b", 0.002458, 0.001533), ("cap_pmos_03v3_b", 0.002435, 0.00154),
                       ("cap_nmos_06v0_b", 0.001293, 0.000863), ("cap_pmos_06v0_b", 0.001325, 0.000865)):
        L += [f".subckt {name} 1 2 c_length=1u c_width=1u dtemp=0", f"c_moscap 1 2 c='{k * (a + b)}*c_length*c_width'", f".ends {name}"]
    return L


class Deck:
    """One ngspice run: pads and parts on named nodes"""

    def __init__(self, ctx, corner, name, fix=()):
        self.ctx, self.corner, self.name, self.fix = ctx, corner, name, set(fix)
        _, self.mc, self.temp, self.vdd, self.vio = PDK["corners"][corner]
        self.vcc = self.vio                                    # the board's supply
        self.L, self.k = [], 0
        self.own_rails = False                                 # the chip's rails are nodes of the deck
        self.wiring = ctx.get("wiring")
        # With the slow corner's models ngspice stops ("timestep too small")
        # as soon as a pad's pin is taken about 90 mV outside its supply
        # rails, at any temperature and with either integration method; the
        # typical and fast corners follow it. So at ss every pin carries an
        # ideal clamp that conducts from 30 mV outside each rail (0.5 ohm): levels
        # between the rails, which is where switching is counted, are the
        # pads' own. At the other corners a deck gets the clamp only when
        # ngspice cannot finish it without (run(), CLAMPED): with a lead's
        # inductance at a pin, some ring far enough outside the rails.
        self.clamp = corner == "ss"
        self.clamps = []
        self.rail = {"VDD": "vdd", "DVDD": "dvdd", "VSS": "0", "DVSS": "0"}
        self.add(f"V_vdd vdd 0 {self.vdd}", f"V_dvdd dvdd 0 {self.vio}", f"V_vcc vcc 0 {self.vcc}",
                 f"V_hi hi 0 {self.vdd}", "V_lo lo 0 0")

    def add(self, *lines):
        self.L += lines

    def uid(self, p="n"):
        self.k += 1
        return f"{p}_{self.k}"            # (the underscore keeps these apart from a scenario's own node names)

    # ---- the chip's pads
    def lead(self, node):
        """the die's pad for a pin on the board's node: itself, or with parasitics (WIRING) a node behind the
        package's lead and the board's track"""
        w = self.wiring
        if not w:
            return node
        die, pin = self.uid("die"), self.uid("pin")
        self.add(f"L{self.uid()} {die} {pin} {w['l_pkg']}n", f"R{self.uid()} {die} {pin} {w['damp']}",
                 f"C{self.uid()} {pin} 0 {w['c_pkg']}p",
                 f"L{self.uid()} {pin} {node} {w['l_track']}n", f"R{self.uid()} {pin} {node} {w['damp']}")
        return die

    def bi_t(self, pad, a, oe, ie="lo", y=None, rail=None):
        """a bus pad: data a, enable oe (core-side nodes), the pin `pad`"""
        r = rail or self.rail
        pad = self.lead(pad)
        lo, hi = r.get("lo", "lo"), r.get("hi", "hi")
        n = dict(A=a, CS=lo, DVDD=r["DVDD"], DVSS=r["DVSS"], IE=r.get(ie, ie), OE=r.get(oe, oe), PAD=pad, PD=lo, PDRV0=lo,
                 PDRV1=lo, PU=lo, SL=hi, VDD=r["VDD"], VSS=r["VSS"], Y=y or self.uid("y"))
        self.add(f"X{self.uid('pad')} " + " ".join(n[p] for p in PDK["cells"][BI]["ports"].split()) + f" {BI}",
                 f"C{self.uid('cy')} {n['Y']} 0 20f")
        self._clamp(pad, r)

    def _clamp(self, pad, r):
        self.clamps += [f"B{self.uid()} {r['DVSS']} {pad} I = rail(v({r['DVSS']})-0.03-v({pad}))",
                        f"B{self.uid()} {pad} {r['DVDD']} I = rail(v({pad})-v({r['DVDD']})-0.03)"]

    def in_pad(self, cell, pad, y, rail=None, wired=True):
        """an input pad (IN_C, IN_S): the pin `pad`, the core side `y`; wired=False: a pad to measure against,
        never behind a lead"""
        r = rail or self.rail
        lo = r.get("lo", "lo")
        if wired:
            pad = self.lead(pad)
        if "schmitt" in self.fix and cell == IN_C:             # the fix to try that is a change to the chip
            cell = IN_S
        n = dict(DVDD=r["DVDD"], DVSS=r["DVSS"], PAD=pad, PD=lo, PU=lo, VDD=r["VDD"], VSS=r["VSS"], Y=y)
        self.add(f"X{self.uid('pad')} " + " ".join(n[p] for p in PDK["cells"][cell]["ports"].split()) + f" {cell}",
                 f"C{self.uid('cy')} {y} 0 20f")
        self._clamp(pad, r)

    def core(self, node, level0, events, slew=0.4, ref=None):
        """a core-side signal (0 / 1 of the core supply): events [(ns, level)];
        ref: the ground node of a chip that is not on the deck's own"""
        pts, lv = [(0.0, level0)], level0
        for t, v in sorted(events):
            pts += [(t, lv), (t + slew / 0.8, v)]
            lv = v
        if ref:
            self.add(f"V_{node} {node} {ref} PWL(" + " ".join(f"{t:.4f}n {v * self.vdd:.4f}" for t, v in pts) + ")")
        else:
            self.pwl(node, [(t, v * self.vdd) for t, v in pts])

    def pin(self, arr, pad, node, level0, events, when="mid", oe="hi"):
        """the chip's output pad `pad` on `node`, always driving: events
        [(ns of the CLK pin's edge, "rise" / "fall", level)] become the pad's
        A input at its arrival (arrivals.json): the middle of the nominal
        window, or the earliest / latest over min, nom and max wiring"""
        ev = []
        for t, edge, v in events:
            lo, hi = arr.span(self.corner, pad, "A", edge, "r" if v else "f")
            ev.append((t + {"early": lo, "late": hi, "mid": arr.at(self.corner, pad, "A", edge, "r" if v else "f")}[when], v))
        a = self.uid("a")
        self.core(a, level0, ev)
        self.bi_t(self.adapter(node), a, oe)

    def adapter(self, node):
        """Fixes to try between an output pin and the board (`fix`), as an adapter under the chip would carry them:
        "series", 150 ohm in the line: both edges slower, and what the pin can sink or source bounded;
        "diode", 1 kohm with a BAT85 across it, cathode to the pin: the pin still pulls low through the diode
        (0.3 V up), but pulls high through the 1 kohm only, as weakly as an NMOS Z80's pin does.
        Both: the 150 ohm at the pin. Returns the node the pad itself is on (2 pF of adapter there)."""
        if not self.fix & {"series", "diode"}:
            return node
        pin = at = self.uid("pin")
        self.c(pin, 2)
        if "series" in self.fix:
            at = self.uid("ad") if "diode" in self.fix else node
            self.r(pin, at, 150)
        if "diode" in self.fix:
            self.r(at, node, 1000)
            self.diode(node, at, "dbat85")
        return pin

    def pwl(self, node, pts):
        """a voltage source: [(ns, V)]"""
        self.add(f"V_{node} {node} 0 PWL(" + " ".join(f"{t:.4f}n {v:.4f}" for t, v in pts) + ")")

    # ---- wiring
    def r(self, a, b, ohm):
        self.add(f"R{self.uid()} {a} {b} {ohm}")

    def c(self, a, pf, b="0"):
        self.add(f"C{self.uid()} {a} {b} {pf}p")

    def l(self, a, b, nh):
        self.add(f"L{self.uid()} {a} {b} {nh}n")

    def diode(self, anode, cathode, model="d1n4148"):
        self.add(f"D{self.uid()} {anode} {cathode} {model} temp=25")

    def npn(self, c, b, e, model="npnsw"):
        self.add(f"Q{self.uid()} {c} {b} {e} {model} temp=25")

    def line(self, a, b, z0, td):
        """a lossless line, a to b: z0 ohm, td ns one way"""
        self.add(f"T{self.uid()} {a} 0 {b} 0 z0={z0} td={td}n")

    # ---- LS-TTL
    def ls_in(self, node, n=1, cpf=3.0):
        """n LS-TTL inputs on a node"""
        b = self.uid("b")
        self.add(f"R{self.uid()} vcc {b} {18000.0 / n}", f"D{self.uid()} {b} {node} dsch temp=25",
                 f"D{self.uid()} 0 {node} dclamp temp=25", f"C{self.uid()} {node} 0 {cpf * n}p")

    def logic(self, expr, tpd):
        """a logic node (0 .. 1 V): `expr` of its inputs' levels -- hi(v(x))
        products and sums -- after tpd ns; returns the node"""
        a, d, q = self.uid("la"), self.uid("ld"), self.uid("lq")
        self.add(f"B{self.uid()} {a} 0 V = {expr}", f"R{self.uid()} {a} {d} 1k", f"C{self.uid()} {d} 0 {tpd / 0.693:.4f}p",
                 f"B{self.uid()} {q} 0 V = lev(v({d}))")
        return q

    def ls_out(self, q, node, en=None, sink=35.0):
        """a totem-pole output on `node` from logic node q; en: a logic node
        that turns both halves off when 0 (3-state)"""
        g = f"v({en})*" if en else ""
        self.add(f"B{self.uid()} {node} 0 I = {g}(1-v({q}))*v({node})/{sink}",
                 f"B{self.uid()} vcc {node} I = {g}v({q})*pos(v(vcc)-1.4-v({node}))/120",
                 f"C{self.uid()} {node} 0 4p", f"R{self.uid()} {node} 0 10Meg")

    def oc_out(self, q, node, sink=35.0):
        """an open-collector output"""
        self.add(f"B{self.uid()} {node} 0 I = (1-v({q}))*pos(v({node}))/{sink}", f"C{self.uid()} {node} 0 4p",
                 f"R{self.uid()} {node} 0 10Meg")

    def gate(self, out, expr, ins, tpd=10.0, en=None, load=True):
        """an LS gate: its inputs `ins` load their nodes, `out` is driven"""
        if load:
            for i in ins:
                self.ls_in(i)
        q = self.logic(expr, tpd)
        self.ls_out(q, out, en)
        return q

    def dff(self, d, clk, tpd=15.0, rising=True):
        """an edge-triggered D flip-flop (logic nodes in, logic node out):
        a master that follows d while the clock is at its idle level and a
        slave that takes it over on the edge"""
        ck, cn, m, s = self.uid("ck"), self.uid("cn"), self.uid("m"), self.uid("s")
        e = f"v({clk})" if rising else f"(1-v({clk}))"
        self.add(f"B{self.uid()} {ck} 0 V = {e} > 0.7 ? 1 : 0", f"B{self.uid()} {cn} 0 V = {e} < 0.3 ? 1 : 0",
                 f"B{self.uid()} {m}i 0 V = lev(v({d}))", f"S{self.uid()} {m}i {m} {cn} 0 sws", f"C{self.uid()} {m} 0 1p",
                 f"B{self.uid()} {s}i 0 V = lev(v({m}))", f"S{self.uid()} {s}i {s} {ck} 0 sws", f"C{self.uid()} {s} 0 1p")
        return self.logic(f"lev(v({s}))", tpd)

    # ---- NMOS LSI
    def nmos_out(self, q, node, ron=100.0, isat=0.02, voh=None, rup=1000.0, en=None, kup=None):
        """an NMOS output: pulls down as ron (saturating at isat A); pulls up
        as a source follower toward voh (the supply less 1.2 V), through rup
        or, with kup (A/V2), with the square law of the follower"""
        g = f"v({en})*" if en else ""
        voh = f"{voh}" if voh is not None else "(v(vcc)-1.2)"
        up = f"{kup}*pos({voh}-v({node}))**2" if kup else f"pos({voh}-v({node}))/{rup}"
        self.add(f"B{self.uid()} {node} 0 I = {g}(1-v({q}))*{isat}*tanh(v({node})/{isat * ron})",
                 f"B{self.uid()} vcc {node} I = {g}v({q})*{up}", f"C{self.uid()} {node} 0 5p",
                 f"R{self.uid()} {node} 0 10Meg")      # (a leak: a node of sources and capacitors alone stalls ngspice)

    def drive(self, node, level0, events, tr=2.0):
        """a logic node (0 .. 1 V) from a list of events [(ns, level)]"""
        pts, lv = [(0.0, level0)], level0
        for t, v in sorted(events):
            pts += [(t, lv), (t + tr, v)]
            lv = v
        self.pwl(node, pts)
        return node

    # ---- run
    def run(self, vectors, tstop, tmax=0.05):
        """Simulate to tstop ns; returns {node: [V], "t": [ns]}. ngspice's
        timestep now and then collapses on the pads' models (spice/pads.py
        meets the same at the slow corner): a deck that stops is run again
        with the trapezoidal method, then with a third of the step, then with
        the trapezoidal method damped (xmu) and more iterations a point, which
        is what gets past an input pad that flips back on a slow line. A deck
        without the rail clamp that still stops is then run with it, and named
        in CLAMPED."""
        c = self.ctx
        d = os.path.join(c["build"], self.corner)
        sp, dat = os.path.join(d, self.name + ".sp"), os.path.join(d, self.name + ".dat")
        why = ""
        ladder = [(self.clamp, "gear", tmax, []), (self.clamp, "trap", tmax, []), (self.clamp, "gear", tmax / 3, []),
                  (self.clamp, "trap", tmax / 3, []), (self.clamp, "trap", tmax, DAMPED),
                  (self.clamp, "trap", tmax / 3, DAMPED), (self.clamp, "gear", tmax, DAMPED[:1])]
        if not self.clamp:
            ladder += [(True, "gear", tmax, []), (True, "trap", tmax, []), (True, "trap", tmax, DAMPED)]
        for clamp, method, step, more in ladder:
            L = [f"* {self.name} at {self.corner}"] + pads.models("gf180mcu", c["root"], c["build"], self.mc)
            if self.own_rails:
                L = [ln for ln in L if "moscap" not in ln] + moscaps(self.mc)
            L += [f".include {c['root']}/{PDK['netlist']}", f".temp {self.temp}", PARTS] + self.L + (self.clamps if clamp else [])
            # one thread a run: ngspice's OpenMP threads spin while they wait, so runs side by side (SLOTS) cost each
            # other many times what they gain; the waveforms are the same to the last digit
            L += [".control", "set num_threads=1", "set wr_singlescale", "set wr_vecnames", "option numdgt=9",
                  f"option method={method}", *more,
                  f"tran {step / 2:.5f}n {tstop:.3f}n 0 {step:.5f}n",
                  f"wrdata {self.name}.dat " + " ".join(f"v({v})" if "(" not in v else v for v in vectors),
                  "quit", ".endc", ".end"]
            open(sp, "w").write("\n".join(L) + "\n")
            if os.path.exists(dat):
                os.remove(dat)
            with SLOTS[0]:
                p = subprocess.run([c["ngspice"], "-b", sp], cwd=d, capture_output=True, text=True)
            with COUNT:
                RUNS[0] += 1
            log = "\n".join(ln for ln in (p.stdout + p.stderr).splitlines() if "Reference value" not in ln)
            open(os.path.join(d, self.name + ".log"), "w").write(log)
            if p.returncode == 0 and os.path.exists(dat) and "simulation(s) aborted" not in log:
                rows = [ln.split() for ln in open(dat) if ln.strip()]
                head, rows = rows[0], [[float(x) for x in r] for r in rows[1:]]
                w = {re.sub(r"^v\((.*)\)$", r"\1", h.lower()): [r[i] for r in rows] for i, h in enumerate(head)}
                w["t"] = [x * 1e9 for x in w.pop("time")]
                if w["t"][-1] >= tstop - 0.5:
                    if clamp and not self.clamp:
                        with COUNT:
                            CLAMPED.append(f"{self.name} {self.corner}" + (" with parasitics" if self.wiring else ""))
                    return w
            why = log[-600:]
        raise RuntimeError(f"ngspice failed: {sp}\n{why}")


# ---- measurements
def window(w, node, t0, t1):
    t = w["t"]
    a, b = bisect.bisect_left(t, t0), bisect.bisect_right(t, t1)
    return t[a:b], w[node.lower()][a:b]


def switches(w, node, t0, t1, lo=VIL, hi=VIH):
    """How often `node` switches between t0 and t1 (ns): from under `lo` to
    over `hi` or back; and the times it did"""
    t, v = window(w, node, t0, t1)
    state, out = None, []
    for x, y in zip(t, v):
        s = 1 if y > hi else 0 if y < lo else state
        if state is not None and s != state:
            out.append(round(x, 2))
        state = s
    return out


def extremes(w, node, t0, t1):
    _, v = window(w, node, t0, t1)
    return round(min(v), 3), round(max(v), 3)


def at(w, node, x):
    return round(pads.value_at(w["t"], w[node.lower()], x), 3)


def crossing(w, node, level, rising, after=0.0):
    x = pads.cross(w["t"], w[node.lower()], level, rising, after)
    return None if x is None else round(x, 2)


def sample(w, nodes, t0, t1, n=400):
    """the waveforms of `nodes` from t0 to t1 for a plot: {node: [(ns, V)]}"""
    out = {}
    for node in nodes:
        t, v = window(w, node, t0, t1)
        step = max(1, len(t) // n)
        out[node] = [(round(a, 3), round(b, 3)) for a, b in list(zip(t, v))[::step]]
    return out
