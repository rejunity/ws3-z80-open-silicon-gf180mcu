#!/usr/bin/env python3
"""run.py - can a pad switch twice? The chip's pads on the boards it will meet.

Runs every scenario of scenarios.py at the three process corners in ngspice
(bench.py) and writes, to OUT (default docs/circuits/):

  results.json   every figure and verdict
  README.md      the table of them, with what each scenario is and where its
                 circuit comes from
  <scenario>.svg the waveforms the verdict was read from
  <scenario>.circuit.svg  the circuit simulated, drawn (circuits.py)
  <scenario>.json         the waveforms as numbers, every corner and every
                          variant simulated, for the site's plots

A scenario watches nodes: how often each switches at TTL levels (under
0.8 V / over 2.0 V) in a window against how often it should, and how far it
moves when it should not move at all. Its verdict is the worst of them:

  clean    switches as often as it should; a node that should hold stays on
           its side of 0.8 V / 2.0 V
  runt     a node that should hold goes between 0.8 V and 2.0 V and comes
           back (a receiver may or may not see it)
  double   a node switches more often than it should

usage: run.py [--only NAME,...] [--corners tt,ss,ff] [--out DIR] [--jobs N]
              [--pdk-root DIR] [--ngspice PATH] [--keep DIR] [--check [--ref FILE]]
              [--text]
       --text: simulate nothing; bring OUT's results.json and README.md up
       to date with the text of scenarios.py
       --check: also fail when a verdict differs from docs/circuits/results.json
       (--ref) or a figure from it by over 0.15 (V, ns) or 15 %, or a switch
       is over 1.5 ns from where it was; give --out another directory
exit: 0, or 1 when a scenario's worst verdict over tt, ss and ff is not the
      one it declares (expect=), a simulation fails, or --check finds a
      difference
"""
import argparse, concurrent.futures, json, os, sys, tempfile, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "spice"))
import bench, circuits, draw, scenarios, svgplot  # noqa: E402

RANK = {"clean": 0, "runt": 1, "double": 2}
META = ("machine", "also", "title", "what", "source", "expect", "expect_wired", "reading", "tab", "ask", "answer", "says")
IDEAL, WIRED = "ideal wiring", "with parasitics"
MACHINES = ["chip", "ZX80", "ZX81", "ZX Spectrum Issue 2", "ZX Spectrum Issue 3", "ZX Spectrum 128K", "ZX Spectrum +2A", "Santaka-002 (ZX Spectrum clone)",
            "Pentagon 128K", "Sam Coupé", "MSX (Philips VG8020)", "MSX (Yamaha YIS-503)", "MSX (Casio MX-10)", "MSX2 (Philips NMS 8245)", "MSX2 (Panasonic FS-A1)",
            "MSX2 (Sony HB-F1XD)", "Spectravideo SV-328", "Amstrad CPC464", "TRS-80 Model I", "Heathkit H89", "Luxor ABC 80", "Sharp MZ-80K", "Sega Master System",
            "ColecoVision", "NEC PC-8801", "Sharp X1", "Commodore 128", "Z-80 SoftCard (Apple II)", "BBC Micro (Acorn Z80 Second Processor)",
            "Pac-Man (arcade)", "Galaxian (arcade)", "any board"]


def once(ctx, arr, sc, corner):
    t0 = time.time()
    try:
        r = sc["fn"](ctx, corner, arr)
    except Exception:
        return {"error": "\n".join(ln for ln in traceback.format_exc().splitlines() if "Reference value" not in ln)[-1500:]}
    r["verdict"] = max((w["verdict"] for w in r["watch"]), key=RANK.get) if r.get("watch") else "clean"
    r["bare"] = scenarios.settle(r.get("views"), r["verdict"])
    r["seconds"] = round(time.time() - t0, 1)
    return r


def cases(labels):
    """A scenario's view labels as the site can split them into choices ("a, b": one of each), so that the
    wiring can be one choice more: labels that are not every combination of their parts lose their commas"""
    parts = [x.split(", ") for x in labels]
    ok = bool(parts) and all(len(q) == len(parts[0]) for q in parts)
    if ok and len(parts[0]) > 1:
        n = 1
        for k in range(len(parts[0])):
            n *= len({q[k] for q in parts})
        ok = n == len(labels)
    return {x: x if ok else x.replace(", ", "; ") for x in labels}


def one(ctx, arr, sc, corner):
    """A scenario at a corner: as its schematic draws it, and, with ctx["wired"] (a second context, in a build
    directory of its own), once more with the leads' and tracks' parasitics (bench.WIRING). The second run's
    verdict, figures and watched nodes go under "wired"; its views beside the first run's, as one choice more."""
    r = once(ctx, arr, sc, corner)
    if "error" in r or not ctx.get("wired") or sc.get("own"):
        return r
    w = once(ctx["wired"], arr, sc, corner)
    r["seconds"] = round(r["seconds"] + w.get("seconds", 0), 1)
    if "error" in w:
        r["wired"] = {"error": w["error"]}
        return r
    r["wired"] = {k: w[k] for k in ("verdict", "figures", "watch") if k in w}
    r["bare"] = [f"{x} ({tag})" for run, tag in ((r, IDEAL), (w, WIRED)) for x in run.get("bare", [])]
    views = {}
    for run, tag in ((r, IDEAL), (w, WIRED)):
        name = cases(list(run.get("views") or {}))
        for label, v in (run.get("views") or {}).items():
            v["verdict"] = v.get("verdict") or run["verdict"]
            views[f"{name[label]}, {tag}"] = v
        if run is r and r.get("view") in name:
            r["view"] = f"{name[r['view']]}, {tag}"
    r["views"] = views
    return r


def gather(fut, every=300):
    """The results of {(scenario, corner): future}, with a line as each comes in: how many are in, the time since
    the start, its verdicts and how long it took. When `every` seconds pass with none, a line that says which are
    still open and how many ngspice runs are behind us, so that a long run never sits silent."""
    t0, left, key = time.time(), set(fut.values()), {f: k for k, f in fut.items()}

    def clock():
        m, sec = divmod(int(time.time() - t0), 60)
        return f"{m:3}:{sec:02}"

    while left:
        done, left = concurrent.futures.wait(left, timeout=every, return_when=concurrent.futures.FIRST_COMPLETED)
        for i, f in enumerate(sorted(done, key=lambda f: key[f])):
            (n, k), r = key[f], f.result()
            w = r.get("wired")
            print(f"[{len(fut) - len(left) - len(done) + i + 1:3}/{len(fut)} {clock()}] {n} {k}: "
                  + ("ERROR" if "error" in r else r["verdict"])
                  + (", with parasitics " + ("ERROR" if "error" in w else w["verdict"]) if w else "")
                  + (f"  ({r['seconds']:.0f} s)" if "seconds" in r else ""))
        if not done:
            names = sorted(key[f] for f in left)
            print(f"[{len(fut) - len(left):3}/{len(fut)} {clock()}] {bench.RUNS[0]} ngspice runs done; open: "
                  + ", ".join(f"{n} {k}" for n, k in names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else ""))
    return {k: f.result() for k, f in fut.items()}


def differs(new, old, path=""):
    """figures that moved: [text]"""
    out = []
    if isinstance(new, dict):
        for k, v in new.items():
            if k in ("waves", "seconds", "views", "view", "bare"):
                continue
            if not isinstance(old, dict) or k not in old:
                out.append(f"{path}/{k}: new")
            else:
                out += differs(v, old[k], f"{path}/{k}")
    elif isinstance(new, list):
        if not isinstance(old, list) or len(old) != len(new):
            out.append(f"{path}: {old} -> {new}")
        else:
            for i, (a, b) in enumerate(zip(new, old)):
                out += differs(a, b, f"{path}[{i}]")
    elif isinstance(new, (int, float)) and not isinstance(new, bool) and isinstance(old, (int, float)):
        tol = 1.5 if path.endswith("_ns") or "/switched_at" in path else 0.15
        if abs(new - old) > max(tol, 0.15 * abs(old)):
            out.append(f"{path}: {old} -> {new}")
    elif new != old:
        out.append(f"{path}: {old} -> {new}")
    return out


def boards(s):
    """the machines a scenario's circuit is on"""
    return [s["machine"]] + list(s.get("also") or [])


def named(s):
    """those machines as a title's first words: "ZX Spectrum Issue 2, Issue 3, +2: ..." """
    on = boards(s)
    first = on[0].split()
    for n in range(len(first), 0, -1):                       # the longest run of first words they all share
        head = " ".join(first[:n]) + " "
        if all(m.startswith(head) for m in on):
            return on[0] + "".join(", " + m[len(head):] for m in on[1:])
    return ", ".join(on)


def plot(name, sc, res, out):
    charts = []
    for corner, r in res.items():
        for title, traces in (r.get("waves") or {}).items():
            ch = svgplot.Chart(f"{title} ({corner})", "ns", "V")
            for label, pts in traces.items():
                ch.line([p[0] for p in pts], [p[1] for p in pts], label)
            ch.hline(bench.VIH, "2.0 V")
            ch.hline(bench.VIL, "0.8 V")
            charts.append(ch)
    if charts:
        n = max(1, len(charts) // max(1, len(res)))
        svgplot.write(os.path.join(out, name + ".svg"), charts, cols=min(3, n) if n > 1 else min(3, len(charts)),
                      w=520, h=300, title=f"{named(sc)}: {sc['title']}")


def thin(pts, eps=0.012):
    """the points a plot needs: none of those left out is over eps V off the line drawn without it"""
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ta, va), (tb, vb) = pts[a], pts[b]
        worst, at = eps, None
        for i in range(a + 1, b):
            t, v = pts[i]
            d = abs(v - (va + (vb - va) * (t - ta) / (tb - ta) if tb > ta else va))
            if d > worst:
                worst, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def waveforms(name, res, out):
    """<scenario>.json: {"signals": [in the order of their colours], "default": a view's label,
    "corners": {corner: [{"label", "verdict": this case's own, or the scenario's where the scenario does not judge
    its cases one by one, "traces": [{"name", "t": [ns from the view's start], "v": [V]}], and, where the case is not clean,
    "marks": [[from, to (ns as "t"; the same for a moment), the signal it shows on or null]]: where it is not}]}}"""
    sig = circuits.signals(name)
    doc = {"signals": sig, "default": None, "corners": {}}
    for corner, r in res.items():
        views = r.get("views") or {}
        doc["default"] = r.get("view") or next(iter(views), None)
        doc["corners"][corner] = []
        for label, v in views.items():
            traces = []
            for nm in sorted(v["traces"], key=sig.index):          # (a name circuits.py does not draw stops here)
                pts = thin(v["traces"][nm])
                traces.append({"name": nm, "t": [round(t - v["t0"], 2) for t, _ in pts], "v": [round(y, 3) for _, y in pts]})
            doc["corners"][corner].append({"label": label, "verdict": v.get("verdict") or r.get("verdict", "clean"), "traces": traces,
                                           **({"marks": v["marks"]} if v.get("marks") else {})})
    doc["default"] = first_shown(doc)
    with open(os.path.join(out, name + ".json"), "w") as f:
        json.dump(doc, f, separators=(",", ":"), ensure_ascii=False)
        f.write("\n")


def first_shown(doc):
    """The case a plot opens on: the scenario's own choice, unless that one is clean at every corner while
    another case of the chip as it is (no fix, no NMOS part) is not, as when only the parasitics bring the
    finding out. Then the first such case that keeps the scenario's own choices, the earlier ones first, so that
    the page does not open on a row of green switches under a red tab."""
    own = doc["default"]
    seen = {c: {v["label"]: v["verdict"] for v in vs} for c, vs in doc["corners"].items()}
    if own is None or any(seen[c].get(own, "clean") != "clean" for c in seen):
        return own
    parts = own.split(", ")
    found = [v["label"] for c in ("tt", "ss", "ff") for v in doc["corners"].get(c, [])
             if v["verdict"] != "clean" and " + " not in v["label"] and not v["label"].startswith("NMOS")]
    return max(found, key=lambda l: [a == b for a, b in zip(l.split(", "), parts)], default=own)


def drawings(doc, out):
    for name, s in doc["scenarios"].items():
        open(os.path.join(out, name + ".circuit.svg"), "w").write(circuits.svg(name, f"{named(s)}: {s['title']}"))


def fig(v):
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def readme(doc, out):
    L = ["# Can a pad switch twice?", "",
         "What `circuits/` found, as `circuits/run.py` wrote it (do not edit: `make circuits-results`). What the scenarios are,",
         "how the boards were read from their schematics and what the models leave out: [`circuits/README.md`](../../circuits/README.md).",
         "", f"ngspice {doc['simulator']}, PDK `{doc['pdk']}`; corners tt 25 °C 5 V, ss 125 °C 4.5 V, ff -40 °C 5.5 V.", "",
         "Each scenario runs twice: as its schematic draws it, and with what a pin's lead and track add (`bench.WIRING`:",
         "the last column, tt / ss / ff).", "",
         "| Machine | Scenario | tt | ss | ff | Expected | With parasitics |", "|---|---|---|---|---|---|---|"]
    for m in MACHINES:
        for name, s in doc["scenarios"].items():
            if m not in boards(s):
                continue
            v = [s["corners"].get(k, {}).get("verdict", "-") for k in ("tt", "ss", "ff")]
            wv = [s["corners"].get(k, {}).get("wired", {}).get("verdict", "-") for k in ("tt", "ss", "ff")]
            L.append(f"| {m} | [{s['title']}](#{name}) | {v[0]} | {v[1]} | {v[2]} | {s['expect']} | {' / '.join(wv)} |")
    L += ["", "Schematics the boards were read from:", ""]
    for m in doc.get("machines", []):
        if m["schematics"] or m.get("note"):
            L.append(f"- {m['name']}: " + ", ".join(f"[{label}]({url})" for label, url in m["schematics"])
                     + (". " + m["note"] if m.get("note") else ""))
    for m in MACHINES:
        for name, s in doc["scenarios"].items():
            if s["machine"] != m:
                continue
            L += ["", f"## {name}", "", f"**{named(s)}: {s['title']}.** {s['what']}", "", f"Circuit: {s['source']}", ""]
            if s.get("ask"):
                L += [f"{s['ask']} {s['answer']}", ""]
            if os.path.exists(os.path.join(out, name + ".circuit.svg")):
                L += [f"![the circuit simulated]({name}.circuit.svg)", ""]
            if os.path.exists(os.path.join(out, name + ".svg")):
                L += [f"![{name}]({name}.svg)", ""]
            corners = [k for k in ("tt", "ss", "ff") if k in s["corners"] and "error" not in s["corners"][k]]
            if not corners:
                continue
            L += ["| Watched node | should switch | " + " | ".join(f"{k}: switched, range V" for k in corners) + " |",
                  "|---|---|" + "---|" * len(corners)]
            for i, w in enumerate(s["corners"][corners[0]]["watch"]):
                cells = []
                for k in corners:
                    x = s["corners"][k]["watch"][i]
                    cells.append(f"{len(x['switched_at'])} ({x['verdict']}), {x['min_V']:.2f} .. {x['max_V']:.2f}")
                L.append(f"| {w['what']} | {w['expect']} | " + " | ".join(cells) + " |")
            figs = s["corners"][corners[0]].get("figures") or {}
            if figs:
                L += ["", "| Figure | " + " | ".join(corners) + " |", "|---|" + "---|" * len(corners)]
                for f in figs:
                    L.append(f"| {f} | " + " | ".join(fig(s["corners"][k]["figures"].get(f, "-")) for k in corners) + " |")
            if s.get("reading"):
                L += ["", s["reading"]]
    open(os.path.join(out, "README.md"), "w").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--corners", default="tt,ss,ff")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "docs", "circuits"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--pdk-root")
    ap.add_argument("--ngspice")
    ap.add_argument("--keep")
    ap.add_argument("--text", action="store_true", help="run nothing: rewrite OUT's text from scenarios.py")
    ap.add_argument("--ideal", action="store_true", help="skip the second run of each scenario, with parasitics")
    ap.add_argument("--check", action="store_true", help="compare with --ref; with --out elsewhere, e.g. build/circuits")
    ap.add_argument("--ref", default=os.path.join(HERE, "..", "docs", "circuits", "results.json"))
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)                 # a log file or a CI job sees each line as it is printed
    want = [s for s in a.only.split(",") if s]
    todo = {n: s for n, s in scenarios.ALL.items() if not want or any(n.startswith(x) for x in want)}
    if a.text:
        todo = {}
    corners = a.corners.split(",")
    pdk = bench.find_pdk(a.pdk_root)
    arr = bench.Arrivals()
    os.makedirs(a.out, exist_ok=True)
    old_path = os.path.join(a.out, "results.json")
    old = json.load(open(old_path)) if os.path.exists(old_path) else {"scenarios": {}}
    ref = json.load(open(a.ref))["scenarios"] if a.check else {}
    same = a.check and os.path.abspath(a.ref) == os.path.abspath(old_path)      # checking in place: write nothing
    with tempfile.TemporaryDirectory() as tmp:
        ctx = bench.context(pdk, a.keep or tmp, a.ngspice)
        if not a.ideal:
            ctx["wired"] = dict(bench.context(pdk, os.path.join(a.keep or tmp, "wired"), a.ngspice), wiring=dict(bench.WIRING))
        ver = os.popen(f"{ctx['ngspice']} -v").read()
        ver = next((x for x in ver.split() if x.startswith("ngspice-")), "ngspice").replace("ngspice-", "")
        bench.slots(a.jobs)                 # --jobs ngspice at a time; the threads beyond that wait for one
        with concurrent.futures.ThreadPoolExecutor(max(a.jobs, len(todo) * len(corners))) as ex:
            fut = {(n, k): ex.submit(one, ctx, arr, s, k) for n, s in todo.items() for k in corners}
            res = gather(fut)
    if bench.CLAMPED:
        print(f"{len(bench.CLAMPED)} runs finished only with the rail clamp (bench.py): " + ", ".join(sorted(bench.CLAMPED)))
    doc = {"simulator": ver, "pdk": pdk.split("/versions/")[-1].split("/")[0][:12], "scenarios": dict(old["scenarios"])}
    rc = 0
    for n, s in todo.items():
        entry = {k: s[k] for k in META if k in s}
        entry["corners"] = {k: res[(n, k)] for k in corners}
        worst, wired = "clean", "clean"
        for k in corners:
            r = entry["corners"][k]
            for x, what in ((r, ""), (r.get("wired", {}), " with parasitics")):
                if "error" in x:
                    print(f"{n} {k}{what}: ERROR\n{x['error']}")
                    rc = 1
            if "error" in r:
                continue
            worst = max(worst, r["verdict"], key=RANK.get)
            wired = max(wired, r.get("wired", {}).get("verdict", "clean"), key=RANK.get)
        both = not a.ideal and all("wired" in entry["corners"][k] for k in corners)
        print(f"{n:28} " + "  ".join(f"{k} {entry['corners'][k].get('verdict', 'error'):6}" for k in corners)
              + f"   (expected {s['expect']})"
              + ("   with parasitics: " + " ".join(entry["corners"][k]["wired"].get("verdict", "error") for k in corners) if both else ""))
        whole = {"tt", "ss", "ff"} <= set(corners) and not any("error" in entry["corners"][k] for k in corners)
        if worst != s["expect"] and whole:
            print(f"  FAIL: {n} is {worst}, declared {s['expect']}")
            rc = 1
        if both and whole and wired != s["expect_wired"] and not any("error" in entry["corners"][k]["wired"] for k in corners):
            print(f"  FAIL: {n} with parasitics is {wired}, declared {s['expect_wired']}")
            rc = 1
        if a.check:
            if n not in ref:
                print(f"  FAIL: {n} is not in {a.ref}")
                rc = 1
            for k in corners if n in ref else ():
                bad = differs({x: y for x, y in entry["corners"][k].items()}, ref[n]["corners"].get(k, {}))
                for b in bad[:8]:
                    print(f"  differs from results.json: {n} {k} {b}")
                rc = rc or (1 if bad else 0)
        if not same:
            ok = {k: r for k, r in entry["corners"].items() if "error" not in r}
            plot(n, s, ok, a.out)
            if set(ok) == {"tt", "ss", "ff"}:
                waveforms(n, ok, a.out)
        for k in corners:
            for x in entry["corners"][k].get("bare", []):
                print(f"  note: {n} {k}, {x}: not clean, and what was found is not in the stretch its plot shows")
            for x in ("waves", "views", "view", "bare"):
                entry["corners"][k].pop(x, None)
        doc["scenarios"][n] = entry
    doc["scenarios"] = {n: doc["scenarios"][n] for n in scenarios.ALL if n in doc["scenarios"]}
    for n, e in doc["scenarios"].items():           # the text of scenarios that were not run this time, too
        for k in ("risk", "found", "also", "whatif", "reading"):
            e.pop(k, None)
        e.update({k: scenarios.ALL[n][k] for k in META if k in scenarios.ALL[n]})
    doc["palette"] = draw.PALETTE
    doc["machines"] = [{"name": m, "schematics": [list(x) for x in scenarios.SCHEMATICS.get(m, [])],
                        **({"note": " ".join(scenarios.ABOUT[m].split())} if m in scenarios.ABOUT else {})}
                       for m in MACHINES if any(m in boards(e) for e in doc["scenarios"].values())]
    if not same:
        with open(old_path, "w") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
        drawings(doc, a.out)
        readme(doc, a.out)
    print("circuits: " + ("FAIL" if rc else "PASS, every scenario is as declared"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
