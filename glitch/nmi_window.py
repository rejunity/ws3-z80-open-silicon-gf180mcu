#!/usr/bin/env python3
"""nmi_window.py - a second edge on NMI: when the chip takes it for a second NMI.

NMI is the one input the chip takes by its edge: a flip-flop clocked by the
pad itself (z80_top's nmi_hold) catches a low pulse of any width, as the
NMOS Z80 does, and the core's samplers, one at each clock edge, make an NMI
of it once they have seen the pin high and then low. Two things on boards
put a second edge on the pin (run.py), and this runs the RTL with each and
counts the opcode fetches at 0066:

1. HALT coupled into NMI (ZX81: TR1, C1; zx81_halt_nmi_wait). When HALT
   rises with NMI held low the line is lifted for some tens of nanoseconds:
   NMI falls during HALT and stays low, but for one high pulse placed every
   quarter T-state from half a T-state before the clock edge that raises
   HALT to fourteen after it, 1/16 T, 9/16 T and 17/16 T long. No second NMI
   may come from a pulse that starts in the first ten T-states after HALT
   rises (the NMI response, during which the core holds its NMI latch clear,
   as the NMOS Z80 does), nor from any 1/16 T pulse (19 ns on a ZX81): no
   sampler sees so short a high.

2. NMI let go and taken down again (ZX Spectrum: its 10k pull-up and a
   neighbouring track; spectrum_nmi_release). NMI is released well after
   the response, at each sixteenth of a T-state, and dips low for 1/16 T one
   to ten sixteenths later. The chip takes a second NMI exactly when a clock
   edge, rising or falling, lies between the release and the dip: a sampler
   has then seen the pin high, and the catcher takes the dip whatever its
   width. This is the chip as designed; the check holds it to that rule, so
   that a change to the catcher shows here.

usage: nmi_window.py [--vvp FILE]
exit: 0 as described, 1 otherwise
"""
import argparse, hashlib, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HOLD = 10                      # T-states after HALT rises in which a second edge must be lost
RELEASE = 12                   # T-states after HALT rises at which part 2 lets NMI go


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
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
        os.environ["EVENT_SWEEP_TB_VVP"] = vvp
        sys.path.insert(0, os.path.join(ROOT, "tests", "rz80", "scripts"))
        import event_sweep as es

        def run(name, pulses):
            c = es.case(name, "nmi_window", "halt", pulses, run=260)
            img = es.image(c)
            c["prog"] = os.path.join(work, hashlib.sha1(img).hexdigest()[:16] + ".hex")
            if not os.path.exists(c["prog"]):
                es.write_hex(img, c["prog"])
            rows = es.run_case(c, work, "rtl")
            n66 = sum(1 for p, r in zip(rows, rows[1:]) if p[es.M1] == 1 and r[es.M1] == 0 and r[es.ADDR] == 0x66)
            rises = [r[es.H] for p, r in zip(rows, rows[1:]) if p[es.HALT] == 0 and r[es.HALT] == 1]
            return n66, rises

        fall, end = es.at(8, 4), es.at(8, 4) + 16 * 40          # sixteenths of a T-state
        n, rises = run("held", [(es.NMI, fall, end)])
        if n != 1 or not rises:
            print(f"nmi_window: FAIL, NMI held low gave {n} fetches at 0066 (HALT rose at half-cycles {rises})")
            return 1
        s0 = rises[0] * 8                                       # the clock edge that raises HALT
        bad = []
        for width in (1, 9, 17):
            second = []
            for d in range(-8, 16 * 14, 4):
                n, _ = run(f"w{width}_{d}", [(es.NMI, fall, s0 + d), (es.NMI, s0 + d + width, end)])
                if n > 1:
                    second.append(d)
            first = min(second) / 16 if second else None
            print(f"NMI high for {width:2}/16 T: " + (f"a second NMI from {first:.2f} T after HALT rises"
                                                     if second else "no second NMI anywhere"))
            if (width == 1 and second) or (second and min(second) < HOLD * 16):
                bad.append(width)
        # 2. released RELEASE T-states after HALT rises (the handler has returned), then a 1/16 T dip
        wrong, table = [], []
        for r in range(16):
            R = s0 + 16 * RELEASE + r
            got = [run(f"rel_{r}_{g}", [(es.NMI, fall, R), (es.NMI, R + g, R + g + 1)])[0] for g in range(1, 11)]
            table.append(f"  released at {r:2}/16 T: " + " ".join(str(n) for n in got))
            wrong += [(r, g) for g, n in zip(range(1, 11), got) if n != (2 if r % 8 + g >= 8 else 1)]
        print("NMIs from NMI let go and dipping for 1/16 T, the dip 1 to 10 sixteenths after the release:")
        print("\n".join(table))
    if bad:
        print(f"nmi_window: FAIL, a second NMI inside the response or from a 1/16 T pulse (widths {bad})")
        return 1
    if wrong:
        print(f"nmi_window: FAIL, not one NMI more exactly when a clock edge lies between release and dip: (release, gap) {wrong}")
        return 1
    print(f"nmi_window: PASS, an NMI edge in the first {HOLD} T-states after HALT rises is lost, a 1/16 T high pulse always; "
          "after a release, a dip is a second NMI exactly when a clock edge lies between them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
