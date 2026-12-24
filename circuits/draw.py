#!/usr/bin/env python3
"""draw.py - small schematics (SVG) for the circuits of scenarios.py.

A Sheet takes parts at coordinates (px, y down) and gives back the points
their leads end at; wires join points. A probe is a dot in the colour its
signal has in the waveform plots (PALETTE, in the order of the scenario's
signals), with the signal's name beside it in the text colour.

The drawing carries its own style, light and dark, in CSS variables on
svg.gc, so it reads as a file (docs/circuits/README.md) and inline in a page
that sets the same variables (the site).
"""
import html

# categorical colours, light and dark surface, in a fixed order (the first is
# a scenario's first signal); the order is what keeps neighbours apart for
# colour-blind readers
PALETTE = {"light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
           "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]}

STYLE = (".gc{--gi:#1c1c1a;--gm:#6a6a64;--gb:#fff;--gchip:#e9effc;--gcl:#1f55c0;"
         + "".join(f"--s{i + 1}:{c};" for i, c in enumerate(PALETTE["light"]))
         + 'font:10.5px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}'
         "@media (prefers-color-scheme:dark){.gc{--gi:#ebeae6;--gm:#a2a19b;--gb:#1d1d1c;--gchip:#1c2740;--gcl:#8fb1ff;"
         + "".join(f"--s{i + 1}:{c};" for i, c in enumerate(PALETTE["dark"])) + "}}"
         ".gc .w{fill:none;stroke:var(--gi);stroke-width:1.3;stroke-linejoin:round;stroke-linecap:round}"
         ".gc .d{stroke-dasharray:4 3}.gc .f{fill:var(--gb)}.gc .j{fill:var(--gi)}"
         ".gc .chip{fill:var(--gchip);stroke:var(--gcl);stroke-width:1.5}"
         ".gc text{fill:var(--gi)}.gc .m{fill:var(--gm);font-size:9.5px}.gc .b{font-weight:600}"
         ".gc .pr{stroke:var(--gb);stroke-width:2}.gc .fx{fill:none;stroke:var(--gm);stroke-width:1;stroke-dasharray:4 3}")


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Sheet:
    def __init__(self, w, h, signals, title=""):
        self.w, self.h, self.sig, self.title, self.o, self.top = w, h, list(signals), title, [], []

    def _(self, s, top=False):
        (self.top if top else self.o).append(s)

    def fix(self, name):
        """with s.fix("150 Ω in series"): what is drawn inside is one group, data-fix its name: a fix to try,
        which the site shows faint until its switch is on"""
        sheet = self

        class Group:
            def __enter__(self):
                self.at = len(sheet.o), len(sheet.top)

            def __exit__(self, *exc):
                for lst, i in ((sheet.o, self.at[0]), (sheet.top, self.at[1])):
                    lst[i:] = [f'<g data-fix="{html.escape(name)}">' + "".join(lst[i:]) + "</g>"]
        return Group()

    # ---- wires and text
    def wire(self, *p, dash=False):
        self._(f'<polyline class="w{" d" if dash else ""}" points="{" ".join(n(x) + "," + n(y) for x, y in p)}"/>')
        return p[-1]

    def dot(self, p):
        self._(f'<circle class="j" cx="{n(p[0])}" cy="{n(p[1])}" r="2.3"/>')
        return p

    def text(self, x, y, s, a="start", cls=""):
        self._(f'<text x="{n(x)}" y="{n(y)}" text-anchor="{a}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>'
               f'{html.escape(s)}</text>', top=True)

    def path(self, d, cls="w"):
        self._(f'<path class="{cls}" d="{d}"/>')

    # ---- passive parts: centred at (x, y), leads 20 px each way; return their two ends
    def res(self, x, y, label="", v=False, side=1):
        """a resistor; label above (side 1) or below a horizontal one, right (1) or left of a vertical one"""
        z = "l2.5,-5 5,10 5,-10 5,10 5,-10 5,10 2.5,-5" if not v else "l-5,2.5 10,5 -10,5 10,5 -10,5 10,5 -5,2.5"
        if v:
            self.path(f"M{n(x)},{n(y - 20)} V{n(y - 15)} {z} V{n(y + 20)}")
            self._label(x + 9 * side, y + 3.5, label, "start" if side > 0 else "end")
            return (x, y - 20), (x, y + 20)
        self.path(f"M{n(x - 20)},{n(y)} H{n(x - 15)} {z} H{n(x + 20)}")
        self._label(x, y - 9 if side > 0 else y + 17, label, "middle")
        return (x - 20, y), (x + 20, y)

    def cap(self, x, y, label="", v=False, side=1, dash=False, lead=20):
        d = " d" if dash else ""
        if v:
            self._(f'<path class="w{d}" d="M{n(x)},{n(y - lead)} V{n(y - 2.5)} M{n(x)},{n(y + 2.5)} V{n(y + lead)}"/>'
                   f'<path class="w" d="M{n(x - 8)},{n(y - 2.5)} h16 M{n(x - 8)},{n(y + 2.5)} h16"/>')
            self._label(x + 12 * side, y + 3.5, label, "start" if side > 0 else "end")
            return (x, y - lead), (x, y + lead)
        self._(f'<path class="w{d}" d="M{n(x - lead)},{n(y)} H{n(x - 2.5)} M{n(x + 2.5)},{n(y)} H{n(x + lead)}"/>'
               f'<path class="w" d="M{n(x - 2.5)},{n(y - 8)} v16 M{n(x + 2.5)},{n(y - 8)} v16"/>')
        self._label(x, y - 12 if side > 0 else y + 20, label, "middle")
        return (x - lead, y), (x + lead, y)

    def diode(self, x, y, label="", v=False, side=1, flip=False):
        """anode left (or top), cathode right (or bottom); flip: a horizontal one the other way round"""
        if flip:
            self.path(f"M{n(x + 16)},{n(y)} H{n(x + 6)} M{n(x + 6)},{n(y - 6)} v12 l-12,-6 z M{n(x - 6)},{n(y - 6)} v12 "
                      f"M{n(x - 6)},{n(y)} H{n(x - 16)}")
            self._label(x, y - 10 if side > 0 else y + 18, label, "middle")
            return (x - 16, y), (x + 16, y)
        if v:
            self.path(f"M{n(x)},{n(y - 16)} V{n(y - 6)} M{n(x - 6)},{n(y - 6)} h12 l-6,12 z M{n(x - 6)},{n(y + 6)} h12 "
                      f"M{n(x)},{n(y + 6)} V{n(y + 16)}")
            self._label(x + 11 * side, y + 3.5, label, "start" if side > 0 else "end")
            return (x, y - 16), (x, y + 16)
        self.path(f"M{n(x - 16)},{n(y)} H{n(x - 6)} M{n(x - 6)},{n(y - 6)} v12 l12,-6 z M{n(x + 6)},{n(y - 6)} v12 "
                  f"M{n(x + 6)},{n(y)} H{n(x + 16)}")
        self._label(x, y - 10 if side > 0 else y + 18, label, "middle")
        return (x - 16, y), (x + 16, y)

    def _label(self, x, y, label, a):
        for i, ln in enumerate(label.split("\n") if label else []):
            self.text(x, y + 11 * i, ln, a, "m")

    def gnd(self, p):
        x, y = p
        self.path(f"M{n(x - 7)},{n(y)} h14 M{n(x - 4.5)},{n(y + 3)} h9 M{n(x - 2)},{n(y + 6)} h4")

    def vcc(self, p, label="+5 V"):
        x, y = p
        self.path(f"M{n(x - 6)},{n(y)} h12")
        self.text(x, y - 4, label, "middle", "m")

    def load(self, p, label="", side=1, drop=6):
        """a capacitor from p to ground, below it"""
        x, y = p
        self.wire(p, (x, y + drop))
        self.cap(x, y + drop + 9, label, v=True, side=side, lead=9)
        self.gnd((x, y + drop + 18))

    def pull(self, p, label="", side=1, rail="+5 V"):
        """a resistor from p up to the supply"""
        x, y = p
        self.res(x, y - 24, label, v=True, side=side)
        self.wire(p, (x, y - 4))
        self.vcc((x, y - 44), rail)

    def npn(self, x, y, label="", side=1):
        """base lead at (x - 16, y); returns b, c (above), e (below)"""
        self._(f'<circle class="w f" cx="{n(x + 2)}" cy="{n(y)}" r="14"/>')
        self.path(f"M{n(x - 16)},{n(y)} H{n(x - 5)} M{n(x - 5)},{n(y - 9)} v18 M{n(x - 5)},{n(y - 4)} L{n(x + 8)},{n(y - 12)} "
                  f"V{n(y - 22)} M{n(x - 5)},{n(y + 4)} L{n(x + 8)},{n(y + 12)} V{n(y + 22)}")
        self._(f'<path class="j" d="M{n(x + 8)},{n(y + 12)} l-6.5,-1 3.2,-5.2 z"/>')
        self._label(x + 20 * side, y + 3.5, label, "start" if side > 0 else "end")
        return {"b": (x - 16, y), "c": (x + 8, y - 22), "e": (x + 8, y + 22)}

    def switch(self, p, label=""):
        """whatever lets a line go: a contact from p to ground, open"""
        x, y = p
        self.path(f"M{n(x)},{n(y)} v6 M{n(x)},{n(y + 22)} v6 M{n(x)},{n(y + 22)} l-8,-14")
        self._(f'<circle class="j" cx="{n(x)}" cy="{n(y + 6)}" r="1.8"/><circle class="j" cx="{n(x)}" cy="{n(y + 22)}" r="1.8"/>')
        self.gnd((x, y + 28))
        self._label(x + 9, y + 14, label, "start")

    def tline(self, x1, y, x2, label=""):
        self._(f'<rect class="w f" x="{n(x1)}" y="{n(y - 4)}" width="{n(x2 - x1)}" height="8" rx="4"/>')
        self._label((x1 + x2) / 2, y - 9, label, "middle")
        return (x1, y), (x2, y)

    # ---- gates: (x, y) is the middle of the input side; returns {"i": [inputs], "o": output}
    def gate(self, kind, x, y, label="", ins=2, schmitt=False, flip=False, dash=False, below=False):
        """kind: buf inv and nand or nor tri (a 3-state buffer: its enable is "en", on top)"""
        inv = kind in ("inv", "nand", "nor")
        base = {"inv": "buf", "nand": "and", "nor": "or"}.get(kind, kind)
        cls = "w f" + (" d" if dash else "")
        g, r = [], {}
        if base in ("buf", "tri"):
            g.append(f'<path class="{cls}" d="M0,-11 L22,0 L0,11 z"/>')
            out, r["i"] = 22, [(0, 0)]
            if base == "tri":
                g.append('<path class="w" d="M11,-5.5 V-16"/>')
                r["en"] = (11, -16)
            if schmitt:
                g.append('<path class="w" style="stroke-width:1" d="M3,2.5 h5 v-5 h4 M6,2.5 v-5 h-0"/>')
        elif base == "and":
            g.append(f'<path class="{cls}" d="M0,-13 h13 a13,13 0 0 1 0,26 h-13 z"/>')
            out = 26
        else:
            g.append(f'<path class="{cls}" d="M0,-13 q9,0 16,3 q7,3.5 10,10 q-3,6.5 -10,10 q-7,3 -16,3 q6,-13 0,-26 z"/>')
            out = 26
        if base in ("and", "or"):
            ys = {1: [0], 2: [-7, 7], 3: [-9, 0, 9]}[ins]
            off = 0 if base == "and" else 2.5
            r["i"] = [(0, yy) for yy in ys]
            if off:
                g += [f'<path class="w" d="M0,{yy} h{off if yy else off + 1}"/>' for yy in ys]
        if inv:
            g.append(f'<circle class="{cls}" cx="{out + 3}" cy="0" r="3"/>')
            out += 6
        r["o"] = (out, 0)
        sx = -1 if flip else 1
        self._(f'<g transform="translate({n(x)},{n(y)}) scale({sx},1)">{"".join(g)}</g>')
        if label:
            self._label(x + sx * 13, y + 27 if below else y - 17 - (4 if base == "tri" else 0) - 11 * label.count("\n"), label, "middle")
        return {k: [(x + sx * a, y + b) for a, b in v] if k == "i" else (x + sx * v[0], y + v[1]) for k, v in r.items()}

    # ---- blocks
    def box(self, x, y, w, h, title="", sub="", left=(), right=(), top=(), bottom=(), chip=False, dash=False, above=False):
        """an IC: pins [(name, offset)] along a side; returns {name: the pin's outer end}, 12 px out.
        above: the names of side pins sit over their line, which a caller then draws on inside"""
        cls = "chip" if chip else "w f" + (" d" if dash else "")
        self._(f'<rect class="{cls}" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{5 if chip else 2}"/>')
        r = {}
        for name, yy in left:
            self.wire((x - 12, y + yy), (x, y + yy))
            self.text(x + 5, y + yy + (-4.5 if above else 3.5), name)
            r[name] = (x - 12, y + yy)
        for name, yy in right:
            self.wire((x + w, y + yy), (x + w + 12, y + yy))
            self.text(x + w - 5, y + yy + (-4.5 if above else 3.5), name, "end")
            r[name] = (x + w + 12, y + yy)
        for name, xx in top:
            self.wire((x + xx, y - 12), (x + xx, y))
            self.text(x + xx, y + 12, name, "middle")
            r[name] = (x + xx, y - 12)
        for name, xx in bottom:
            self.wire((x + xx, y + h), (x + xx, y + h + 12))
            self.text(x + xx, y + h - 5, name, "middle")
            r[name] = (x + xx, y + h + 12)
        if title:
            pins = [yy for _, yy in list(left) + list(right)]
            low = y + h - 6 - (11 * (sub.count("\n") + 1) if sub else 0)
            named = [yy for nm, yy in list(left) + list(right) if nm.strip()]
            ty = low if top or (left and right and not chip and named and min(named) < 40) else y + 14
            tx, a = (x + w / 2, "middle") if not (left and right) else (x + w / 2, "middle")
            if left and not right:
                tx, a = x + w - 6, "end"
            elif right and not left:
                tx, a = x + 6, "start"
            self.text(tx, ty, title, a, "b")
            for i, ln in enumerate(sub.split("\n") if sub else []):
                self.text(tx, ty + 12 + 11 * i, ln, a, "m")
        return r

    def chip(self, x, y, w, h, left=(), right=(), sub="", above=False):
        """this chip"""
        return self.box(x, y, w, h, "RZ80", sub, left, right, chip=True, above=above)

    def probe(self, p, names, label=None, dx=0, dy=-9, a="middle"):
        """a dot per signal at p (side by side), and what to call the place"""
        names = [names] if isinstance(names, str) else names
        x0 = p[0] - 4.5 * (len(names) - 1)
        for i, name in enumerate(names):
            self._(f'<circle class="pr" cx="{n(x0 + 9 * i)}" cy="{n(p[1])}" r="4.6" style="fill:var(--s{self.sig.index(name) + 1})"/>',
                   top=True)
        label = names[0] if label is None else label
        if label:
            self.text(p[0] + dx, p[1] + dy, label, a)

    def svg(self):
        return (f'<svg class="gc" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}" role="img" aria-label="{html.escape(self.title)}"><style>{STYLE}</style>'
                + "".join(self.o) + "".join(self.top) + "</svg>\n")
