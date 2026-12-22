#!/usr/bin/env python3
"""census.py - every time a pad's output enable changes: what its data does.

The 6510-in-a-C64 glitch is an output told to change level and to let go of
its pin at the same moment: for as long as one order arrives before the
other, the pin is driven where it should not be. This looks for the same in
the chip: it runs RZ80's pin sweep (tests/rz80/scripts/event_sweep.py: BUSREQ,
RESET, WAIT, INT and NMI placed at every half T-state of a set of
instructions, and random mixes of them) on the RTL, and at every clock edge
where the enable of a pad group changes it records whether the group's
data image changes on that same edge, and for MREQ IORQ RD WR what level
they are let go at and taken up at.

What a clean chip shows, and what this one does (EXPECTED):

  MREQ IORQ RD WR  let go and taken up only at a rising clock edge, all four
                   high before and after, none changing on that edge
  address          let go with the address unchanged; taken up with the new
                   address arriving on the same edge (arrivals.py: the
                   address is at the pad before its enable)
  data             taken up on a falling edge with the byte already there;
                   let go on a rising edge, on which the image changes (to
                   00 or to what the core holds next; arrivals.py: the
                   enable falls up to 3.8 ns after; run.py chip_data_release: what that
                   does to the pin)

Any other combination fails.

It also lists which of M1 MREQ IORQ RD WR RFSH HALT BUSAK change together on
one clock edge. A board's gate that takes two of them sees a wrong pair of
levels for as long as one pin is ahead of the other; the sets in which pins
move in opposite directions are the ones marked. The NMOS Z80 has the same
sets (they are its timing diagrams); run.py's chip_same_edge_order measures
which pin is first on this chip. --check fails on a set, or a combination of
enable and data, that census.json does not have.

usage: census.py [--groups G,...] [--jobs N] [--json FILE] [--check FILE] [--shard K/N]
exit: 0 only the expected combinations, 1 another one
"""
import argparse, collections, concurrent.futures, hashlib, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GROUPS = ["busreq", "reset_busreq", "reset", "reset_release", "reset_wait", "reset_short", "reset_m1wait",
          "reset_nmi", "wait", "int", "im0", "im2", "nmi", "combo", "fuzz", "fuzz_reset"]
# (pads, enable, clock edge, image) -> why it is clean, or what looks at it
EXPECTED = {
    ("ctl", "off", "rise", "steady", "1111", "1111"): "let go high, unchanged",
    ("ctl", "on", "rise", "steady", "1111", "1111"): "taken up high, unchanged",
    ("addr", "off", "rise", "steady"): "let go, unchanged",
    ("addr", "on", "rise", "steady"): "taken up, unchanged",
    ("addr", "on", "rise", "changes"): "taken up with a new address: arrivals.py (A before OE)",
    ("data", "on", "fall", "steady"): "taken up, the byte already there",
    ("data", "off", "rise", "steady"): "let go, unchanged",
    ("data", "off", "rise", "changes"): "let go as the image changes: arrivals.py, run.py chip_data_release",
    ("data", "off", "rise", "bits 1 -> 0"): "of those: pins that were high, pushed low until the enable falls",
    ("data", "off", "rise", "bits 0 -> 1"): "of those: pins that were low, pushed high until the enable falls",
}


def census(es, c, work):
    H, CLK, ADDR, DATA, MREQ, WR, AEN, DEN, CEN = es.H, es.CLK, es.ADDR, es.DATA, es.MREQ, es.WR, es.AEN, es.DEN, es.CEN
    rows = es.run_case(c, work, "rtl")
    seen = {}
    pins = [("M1", es.M1), ("MREQ", MREQ), ("IORQ", es.IORQ), ("RD", es.RD), ("WR", WR), ("RFSH", es.RFSH),
            ("HALT", es.HALT), ("BUSAK", es.BUSACK)]
    for p, r in zip(rows, rows[1:]):
        edge = "rise" if r[CLK] else "fall"            # the edge that starts half-cycle r
        ch = " ".join(f"{n}{'^' if r[i] else 'v'}" for n, i in pins if p[i] != r[i])
        if ch:
            seen.setdefault(("same edge", edge, ch), [0, c["name"], r[H]])[0] += 1
        for g, en, a, b in (("addr", AEN, p[ADDR], r[ADDR]), ("data", DEN, p[DATA], r[DATA])):
            if bool(p[en]) != bool(r[en]):
                k = (g, "on" if r[en] else "off", edge, "changes" if a != b else "steady")
                seen.setdefault(k, [0, c["name"], r[H]])[0] += 1
                if g == "data" and k[1] == "off" and a != b:      # which way the pins are pushed
                    for kk, bits in (("bits 1 -> 0", a & ~b), ("bits 0 -> 1", ~a & b)):
                        if bits & 0xff:
                            seen.setdefault(("data", "off", edge, kk), [0, c["name"], r[H]])[0] += bin(bits & 0xff).count("1")
        sp, sr = "".join(map(str, p[MREQ:WR + 1])), "".join(map(str, r[MREQ:WR + 1]))
        on0, on1 = bool(p[CEN] & 0xf), bool(r[CEN] & 0xf)
        if on0 != on1:
            k = ("ctl", "on" if on1 else "off", edge, "changes" if sp != sr else "steady", sp, sr)
            seen.setdefault(k, [0, c["name"], r[H]])[0] += 1
        elif not on1 and sp != "1111":
            k = ("ctl", "floating", edge, "not high", sp, sr)
            seen.setdefault(k, [0, c["name"], r[H]])[0] += 1
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--groups", default=",".join(GROUPS))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--shard", default="", metavar="K/N")
    ap.add_argument("--json")
    ap.add_argument("--check", metavar="FILE", help="fail on anything FILE (an earlier --json) does not list")
    ap.add_argument("--vvp", help="tb_event_sweep.vvp (default: compiled here with iverilog)")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as work:
        vvp = a.vvp or os.path.join(work, "tb_event_sweep.vvp")
        if not a.vvp:
            src = sorted(os.path.join(ROOT, "src", "rz80", f) for f in os.listdir(os.path.join(ROOT, "src", "rz80"))
                         if f.endswith(".v"))
            subprocess.run(["iverilog", "-g2001", "-I" + os.path.join(ROOT, "src", "rz80"), "-s", "tb_event_sweep",
                            "-o", vvp] + src + [os.path.join(ROOT, "tests", "rz80", "iverilog", "tb_event_sweep.v")],
                           check=True)
        os.environ["EVENT_SWEEP_TB_VVP"] = vvp          # read when event_sweep is imported
        sys.path.insert(0, os.path.join(ROOT, "tests", "rz80", "scripts"))
        import event_sweep as es
        cases = es.cases(a.groups.split(","), 2)
        if a.shard:
            k, n = (int(x) for x in a.shard.split("/"))
            cases = cases[k - 1::n]
        for c in cases:                                 # one file per distinct program image
            img = es.image(c)
            c["prog"] = os.path.join(work, f"prog_{hashlib.sha1(img).hexdigest()[:16]}.hex")
            if not os.path.exists(c["prog"]):
                es.write_hex(img, c["prog"])
        total = {}
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
            for seen in ex.map(lambda c: census(es, c, work), cases):
                for k, (n, name, h) in seen.items():
                    t = total.setdefault(k, [0, name, h])
                    t[0] += n
    same = {k: total.pop(k) for k in list(total) if k[0] == "same edge"}
    print(f"census: {len(cases)} sweep cases ({a.groups})\n")
    print(f"{'pads':5} {'enable':9} {'edge':5} {'data image':28} {'times':>7}  first seen in (half-cycle)")
    bad = []
    for k in sorted(total):
        n, name, h = total[k]
        img = k[3] + (f" ({k[4]} -> {k[5]})" if len(k) > 4 else "")
        ok = k in EXPECTED
        print(f"{k[0]:5} {k[1]:9} {k[2]:5} {img:28} {n:7}  {name} ({h}){'' if ok else '   <-- NOT EXPECTED'}")
        if not ok:
            bad.append(k)
    missing = [k for k in EXPECTED if k not in total and k[0] != "addr"] if not a.shard else []
    opposite = lambda pins: "^" in pins and "v" in pins
    print(f"\n{'edge':5} {'control pins changing together':36} {'times':>7}  first seen in (half-cycle)")
    for k in sorted(same):
        n, name, h = same[k]
        print(f"{k[1]:5} {k[2]:36} {n:7}  {name} ({h}){'   opposite directions' if opposite(k[2]) else ''}")
    doc = {"cases": len(cases), "groups": a.groups.split(","),
           "events": [{"pads": k[0], "enable": k[1], "edge": k[2], "image": " ".join(k[3:]),
                       "times": total[k][0], "first": f"{total[k][1]} ({total[k][2]})",
                       "expected": EXPECTED.get(k)} for k in sorted(total)],
           "same_edge": [{"edge": k[1], "pins": k[2], "opposite": opposite(k[2]), "times": same[k][0],
                          "first": f"{same[k][1]} ({same[k][2]})"} for k in sorted(same)]}
    if a.json:
        with open(a.json, "w") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
    if a.check:
        ref = json.load(open(a.check))
        new = [f"{e['edge']} {e['pins']}" for e in doc["same_edge"]
               if (e["edge"], e["pins"]) not in {(x["edge"], x["pins"]) for x in ref["same_edge"]}]
        new += [f"{e['pads']} {e['enable']} {e['edge']} {e['image']}" for e in doc["events"]
                if (e["pads"], e["enable"], e["edge"], e["image"]) not in
                {(x["pads"], x["enable"], x["edge"], x["image"]) for x in ref["events"]}]
        if new:
            print(f"\ncensus: FAIL, not in {a.check}: " + "; ".join(new))
            return 1
    if bad:
        print(f"\ncensus: FAIL, {len(bad)} combinations of enable and data that were not expected")
        return 1
    if missing:
        print(f"\ncensus: FAIL, the sweep did not exercise {missing}")
        return 1
    print("\ncensus: PASS, MREQ IORQ RD WR never change with their enable; the address is taken up with its new "
          "value, the data let go as its image clears (arrivals.py, run.py chip_data_release)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
