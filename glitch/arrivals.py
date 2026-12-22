#!/usr/bin/env python3
"""arrivals.py - when each pad's data and output enable arrive at the pad.

OpenSTA reads a LibreLane chip run at every corner (as timing/pin_timing.py
does: its netlist, parasitics and libraries) and reports, for each bus pad
(bidir[i].pad), the arrival window of its A (data), OE (output enable) and
IE (input enable) pins after the CLK pin's rising and falling edge, rising
and falling, earliest and latest.

A pad whose data and enable change on the same clock edge (census.py finds
which do) drives a wrong level for as long as one arrives before the other:
the address pads when they turn on with a new address (clean if A is there
first), the data pads when they turn off as the data image goes back to 00
(clean if OE falls first). The skew of each, OE - A, per pad and corner, is
what run.py then simulates at transistor level (chip_data_release,
chip_address_takeup).

It also reports when NMI is sampled: the chip keeps NMI in a flip-flop
clocked by the pad itself (z80_top's nmi_hold) and samples that at both
clock edges. `nmi_sample` is the instant, after the CLK pin's falling edge,
at which the falling-edge sampler takes the NMI pad's core side (its clock's
arrival less the wire from the pad): a second edge on NMI counts only if the
pad was seen high first (run.py, spectrum_nmi_release).

usage: arrivals.py RUN [--out FILE] [--sta PATH] [--edge NS] [--check FILE]
exit: 0, or 1 when --check's skews or NMI sample differ from this run's by over 0.05 ns
"""
import argparse, json, os, re, shlex, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "timing"))
import pin_timing as pt  # noqa: E402

# chip_top's bus pads (src/chip_core.sv): bidir 0..7 D0..D7, 8..23 A0..A15,
# 24..31 M1 MREQ IORQ RD WR RFSH HALT BUSAK
NAMES = [f"D{i}" for i in range(8)] + [f"A{i}" for i in range(16)] + \
        ["M1", "MREQ", "IORQ", "RD", "WR", "RFSH", "HALT", "BUSAK"]
GROUPS = {"data": range(0, 8), "addr": range(8, 24), "ctl": range(25, 29)}
EDGE = 15.0         # ns, the CLK pin's edge (10-90 %), as pin_timing's
# NMI: chip_core's input_in[2] (WAIT INT NMI BUSRQ), its pad, and z80_top's falling-edge sample of it
NMI_PORT, NMI_PAD, NMI_NEG = "input_PAD[2]", "inputs[2].pad", "i_chip_core.u_z80.nmi_n_neg"


def script(cfg, run, libs, spef, edge):
    L = [f"read_liberty {f}" for f in libs]
    L += [f"read_verilog {os.path.join(run, 'final', 'nl', cfg['DESIGN_NAME'] + '.nl.v')}",
          f"link_design {cfg['DESIGN_NAME']}"]
    if spef:
        L.append(f"read_spef {spef}")
    # the period only places the falling edge: arrivals are taken from each edge
    L += ["set_cmd_units -time ns -capacitance pF",
          f"create_clock -name CLK -period 1000 -waveform {{0 500}} [get_ports {pt.CLK_PORT}]",
          "set_propagated_clock [get_clocks CLK]",
          f"set_input_transition {edge} [get_ports {pt.CLK_PORT}]",
          "set_load 100 [get_ports bidir_PAD*]"]
    for i in range(32):
        for pin in ("A", "OE", "IE"):
            L += [f"puts {{## {i} {pin}}}", f"report_arrival [get_pins {{bidir[{i}].pad/{pin}}}]"]
    # NMI's falling-edge sampler: the flip-flop whose output is nmi_n_neg
    L += [f"set_input_delay 0 -clock CLK [get_ports {{{NMI_PORT}}}]",
          f"set ff [file dirname [get_full_name [get_pins -of_objects [get_nets {NMI_NEG}] -filter {{direction == output}}]]]",
          "puts {#N CK}", "report_arrival [get_pins $ff/CLKN]",
          "puts {#N D}", "report_arrival [get_pins $ff/D]",
          "puts {#N Y}", f"report_arrival [get_pins {{{NMI_PAD}/Y}}]"]
    return "\n".join(L) + "\n"


def parse(text):
    """{pad: {pin: {clock edge: {r|f: [min, max]}}}}, ns after that edge"""
    out, cur = {}, None
    for line in text.splitlines():
        if line.startswith("#N"):
            cur = None
            continue
        m = re.match(r"## (\d+) (\w+)", line)
        if m:
            cur = out.setdefault(NAMES[int(m.group(1))], {}).setdefault(m.group(2), {})
            continue
        m = re.match(r"\(CLK ([\^v])\) r ([-\d.]+):([-\d.]+) f ([-\d.]+):([-\d.]+)", line)
        if m and cur is not None:
            e, off = ("rise", 0.0) if m.group(1) == "^" else ("fall", 500.0)
            v = [float(x) - off for x in m.groups()[1:]]
            cur[e] = {"r": [round(v[0], 3), round(v[1], 3)], "f": [round(v[2], 3), round(v[3], 3)]}
    return out


def parse_nmi(text):
    """When the falling-edge sampler takes the NMI pad's core side (Y): ns
    after the CLK pin's falling edge, for Y rising and for Y falling"""
    v, cur = {}, None
    for line in text.splitlines():
        if line.startswith("#N "):
            cur = line[3:].strip()
            continue
        if cur == "CK":
            m = re.match(r"\(CLK v\) r \S+ f ([-\d.]+):([-\d.]+)", line)
            if m:
                v["CK"] = float(m.group(2)) - 500.0
        elif cur in ("D", "Y"):
            m = re.match(r"\(CLK \^\) r ([-\d.]+):([-\d.]+) f ([-\d.]+):([-\d.]+)", line)
            if m:
                v[cur] = (float(m.group(2)), float(m.group(4)))
    if set(v) != {"CK", "D", "Y"}:
        sys.exit("arrivals: NMI's sampler not found in the OpenSTA report")
    return {"clock": round(v["CK"], 3), "y_rising": round(v["CK"] - (v["D"][0] - v["Y"][0]), 3),
            "y_falling": round(v["CK"] - (v["D"][1] - v["Y"][1]), 3)}


def measure(sta, cfg, run, corner, edge, pads):
    libs, spef = pt.corner_files(run, cfg, corner, pads)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "arrivals.tcl")
        open(path, "w").write(script(cfg, run, libs, spef, edge))
        p = subprocess.run(shlex.split(sta) + ["-no_init", "-exit", path], capture_output=True, text=True)
    if p.returncode != 0 or "## " not in p.stdout:
        sys.exit(f"arrivals: OpenSTA failed for {corner}:\n" + (p.stderr or p.stdout)[-2000:])
    return parse(p.stdout), parse_nmi(p.stdout)


def skews(arr):
    """The two coincidences of census.py, per pad: how long the pad drives
    the wrong level, ns, at worst (the latest of the one against the
    earliest of the other; negative: never) and at best.
      addr on:  OE rises at CLK's rising edge as the address changes; wrong
                while OE is there before A:  A - OE
      data off: OE falls at CLK's rising edge as the image changes; wrong
                while A is there before OE:  OE(fall) - A"""
    out = {}
    for name, p in arr.items():
        if "rise" not in p.get("OE", {}) or "rise" not in p.get("A", {}):
            continue        # OE tied high: always driven
        a, oe = p["A"]["rise"], p["OE"]["rise"]
        a_min, a_max = min(a["r"][0], a["f"][0]), max(a["r"][1], a["f"][1])
        out[name] = {"on": [round(a_min - oe["r"][1], 3), round(a_max - oe["r"][0], 3)],
                     "off": [round(oe["f"][0] - a_max, 3), round(oe["f"][1] - a_min, 3)]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", default=os.path.join(HERE, "arrivals.json"))
    ap.add_argument("--sta", default=os.environ.get("STA") or "sta")
    ap.add_argument("--edge", type=float, default=EDGE)
    ap.add_argument("--check", help="an arrivals.json to compare the skews with")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(a.run, "resolved.json")))
    corners = sorted(cfg["STA_CORNERS"])
    pads = pt.pad_dir(cfg, "auto")
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        res = dict(zip(corners, ex.map(lambda k: measure(a.sta, cfg, a.run, k, a.edge, pads), corners)))
    doc = {"design": cfg["DESIGN_NAME"], "clk_edge_ns": a.edge,
           "note": "ns after the CLK pin's edge (50 %), [earliest, latest]; skews: ns the pad drives the wrong level, [best, worst]; "
                   "nmi_sample: ns after the CLK pin's falling edge at which the NMI pad's core side is sampled",
           "corners": {k: {"arrivals": v, "skews": skews(v), "nmi_sample": n} for k, (v, n) in res.items()}}
    print(f"{'corner':18} {'address pads turning on':>30} {'data pads turning off':>30} {'MREQ IORQ RD WR off':>24}")
    print(f"{'':18} {'A - OE, ns (wrong if > 0)':>30} {'OE - A, ns (wrong if > 0)':>30} {'OE - A, ns':>24}")
    for k in corners:
        s = doc["corners"][k]["skews"]
        row = []
        for g, kind in (("addr", "on"), ("data", "off"), ("ctl", "off")):
            v = [s[NAMES[i]][kind] for i in GROUPS[g]]
            row.append(f"{min(x[0] for x in v):+6.2f} .. {max(x[1] for x in v):+6.2f}")
        print(f"{k:18} {row[0]:>30} {row[1]:>30} {row[2]:>24}")
    rc = 0
    if a.check:
        old = json.load(open(a.check))["corners"]
        for k in corners:
            for name, s in doc["corners"][k]["skews"].items():
                for kind in ("on", "off"):
                    o = old.get(k, {}).get("skews", {}).get(name, {}).get(kind)
                    if o is None or max(abs(o[0] - s[kind][0]), abs(o[1] - s[kind][1])) > 0.05:
                        print(f"arrivals: {k} {name} {kind}: {s[kind]} against {o} in {a.check}")
                        rc = 1
            n, o = doc["corners"][k]["nmi_sample"], old.get(k, {}).get("nmi_sample")
            if o is None or any(abs(n[x] - o[x]) > 0.05 for x in n):
                print(f"arrivals: {k} nmi_sample: {n} against {o} in {a.check}")
                rc = 1
    if not a.check or os.path.abspath(a.check) != os.path.abspath(a.out):
        with open(a.out, "w") as f:
            json.dump(doc, f, indent=1, sort_keys=True)
            f.write("\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
