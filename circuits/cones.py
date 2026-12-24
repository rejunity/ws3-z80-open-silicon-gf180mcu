#!/usr/bin/env python3
"""cones.py - what drives each pad's data and enable pins, from the netlist.

A pad pin can change twice after one clock edge only if two signals that
both move on that edge meet in a gate before it. This reads the chip's
gate-level netlist and follows every bus pad's A (data), OE (output enable)
and IE (input enable) back through buffers and inverters. Each must be

  a tie cell, or
  one XOR2 / XNOR2 of two flip-flops' outputs (through buffers), one clocked
  on the rising and one on the falling edge: z80_top's dual-edge output
  former, of which only one input moves on any clock edge -- one transition
  of the pin per edge, whatever the delays.

Anything else (a clock in the data, a multiplexer, logic of several
flip-flops) is reported and fails.

usage: cones.py NETLIST [--json FILE]       (final/nl/chip_top.nl.v)
exit: 0 every pin is one of the two, 1 otherwise
"""
import argparse, collections, json, re, sys

OUT_PINS = {"Z", "ZN", "Q", "QN", "Y", "CO", "S"}
SUPPLY = {"VDD", "VSS", "VNW", "VPW", "DVDD", "DVSS"}
NAMES = [f"D{i}" for i in range(8)] + [f"A{i}" for i in range(16)] + \
        ["M1", "MREQ", "IORQ", "RD", "WR", "RFSH", "HALT", "BUSAK"]


def read(path):
    """{instance: (cell, {pin: net})} and {net: (instance, cell, pin)} of its drivers"""
    src = open(path).read()
    cells, driver = {}, {}
    for cell, name, body in re.findall(r"^\s*(gf180mcu_\w+)\s+(\\\S+\s|\S+)\s*\((.*?)\);", src, re.S | re.M):
        name = name.strip()
        pins = {p: n.strip() for p, n in re.findall(r"\.(\w+)\s*\(\s*([^()]*?)\s*\)", body)}
        cells[name] = (cell, pins)
        for p, n in pins.items():
            if p in OUT_PINS:
                driver[n] = (name, cell, p)
    return cells, driver


def kind(cell):
    c = re.sub(r"gf180mcu_fd_sc_mcu\dt5v0__", "", cell)
    return re.sub(r"_\d+$", "", c)


def back(net, cells, driver, inv=False):
    """Through buffers and inverters to what is behind `net`: (kind, cell
    instance, inverted)"""
    while True:
        if net not in driver:
            return ("port", net, inv)
        name, cell, _ = driver[net]
        k = kind(cell)
        if k in ("buf", "clkbuf", "dlya", "dlyb", "dlyc", "dlyd"):
            net = cells[name][1]["I"]
        elif k in ("inv", "clkinv"):
            net, inv = cells[name][1]["I"], not inv
        else:
            return (k, name, inv)


def classify(net, cells, driver):
    k, name, inv = back(net, cells, driver)
    if k in ("tieh", "tiel"):
        return "tie", f"tied {'high' if (k == 'tieh') != inv else 'low'}"
    if k in ("xor2", "xnor2"):
        ins = [back(n, cells, driver) for p, n in cells[name][1].items() if p not in OUT_PINS | SUPPLY]
        ks = sorted(i[0] for i in ins)
        rising = [i for i in ins if re.match(r"dff(q|rnq|snq|rsnq)$", i[0])]
        falling = [i for i in ins if re.match(r"dffn(q|rnq|snq|rsnq)$", i[0])]
        if len(ins) == 2 and len(rising) == 1 and len(falling) == 1:
            clk = {cells[i[1]][1].get("CLK") or cells[i[1]][1].get("CLKN") for i in ins}
            return "former", f"{k}({rising[0][0]}, {falling[0][0]})" + ("" if len(clk) == 1 else ", clock leaves differ")
        return "other", f"{k}({', '.join(ks)})"
    return "other", k


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("netlist")
    ap.add_argument("--json")
    a = ap.parse_args()
    cells, driver = read(a.netlist)
    pads = {}
    for name, (cell, pins) in cells.items():
        m = re.match(r"\\?bidir\[(\d+)\]\.pad$", name)
        if m and "_io__bi" in cell:
            pads[int(m.group(1))] = pins
    if len(pads) != 32:
        sys.exit(f"cones: {len(pads)} bus pads in {a.netlist}, not 32")
    res, bad, count = {}, [], collections.Counter()
    for i in sorted(pads):
        res[NAMES[i]] = {}
        for pin in ("A", "OE", "IE"):
            c, what = classify(pads[i][pin], cells, driver)
            res[NAMES[i]][pin] = what
            count[(pin, c)] += 1
            if c == "other":
                bad.append(f"{NAMES[i]} {pin}: {what}")
    for pin in ("A", "OE", "IE"):
        print(f"{pin:2}: {count[(pin, 'former')]:2} pads from one XOR of a rising-edge and a falling-edge flip-flop, "
              f"{count[(pin, 'tie')]:2} tied, {count[(pin, 'other')]} other")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1, sort_keys=True)
            f.write("\n")
    if bad:
        print("cones: FAIL, pins that more than one signal can move on a clock edge:\n  " + "\n  ".join(bad))
        return 1
    print("cones: PASS, no pad pin can change twice after one clock edge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
