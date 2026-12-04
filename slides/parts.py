"""SVG building blocks shared by the slides. All coordinates are stage pixels inside a 1700-wide figure.

The deck draws everything from a small family: fact chips (a sentence cut into facts), question chips
(one training question each), a two-axis map (new values right, unchanged facts up, goal in the top right
corner), number lines, and plain boxes for models and stores.
"""

SLIDES = []


def S(id, title, body, steps=0, cite="", fn="", css="", h1=True):
    SLIDES.append(dict(id=id, title=title, body=body, steps=steps, cite=cite, fn=fn, css=css, h1=h1))


def st(step=None, until=None):
    o = ""
    if step is not None:
        o += f' data-step="{step}"'
    if until is not None:
        o += f' data-until="{until}"'
    return o


def T(x, y, s, size=28, cls="", anchor=None, step=None, until=None, extra=""):
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}"{a}{st(step, until)}{extra}>{s}</text>'


def N(x, y, value, size=96, cls="b", anchor=None, at=0, dec=1, suffix="%", step=None, until=None):
    """A number that counts up when click `at` is reached."""
    a = f' text-anchor="{anchor}"' if anchor else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" class="num {cls}"{a} data-count="{value}" data-dec="{dec}" '
            f'data-suffix="{suffix}" data-at="{at}"{st(step, until)}>{value:.{dec}f}{suffix}</text>')


def big(x, y, lines, size=64, cls="b", step=None, until=None, lh=None, anchor=None):
    """The sentence a slide is there to say, at a size that can be read from the back of the room."""
    lh = lh or round(size * 1.18)
    return "".join(T(x, y + i * lh, ln, size, cls, anchor=anchor, step=step, until=until) for i, ln in enumerate(lines))


def svg(inner, h=790, label="", w=1700, cls="fig"):
    return (f'<svg class="{cls}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{label}">{inner}</svg>')


def tw(s, size, k=0.545):
    """Rough text width in IBM Plex Sans."""
    return len(s) * size * k


def box(x, y, w, h, title, sub=None, cls="box", size=36, step=None, until=None, tcls="b"):
    o = f'<g{st(step, until)}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" class="{cls}"/>'
    cy = y + h / 2
    if sub:
        o += T(x + w / 2, cy - 4, title, size, tcls, anchor="middle")
        o += T(x + w / 2, cy + size * 0.95, sub, max(24, round(size * 0.68)), "g", anchor="middle")
    else:
        o += T(x + w / 2, cy + size * 0.35, title, size, tcls, anchor="middle")
    return o + '</g>'


def arrow(x1, y1, x2, y2, cls="s-g", w=2.5, mk="ah", step=None, until=None, extra=""):
    return (f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" class="{cls} f-none" stroke-width="{w}" '
            f'marker-end="url(#{mk})"{st(step, until)}{extra}/>')


def poly(pts, cls="s-g", w=2.5, mk="ah", step=None, until=None, extra=""):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    m = f' marker-end="url(#{mk})"' if mk else ""
    return f'<path d="{d}" class="{cls} f-none" stroke-width="{w}"{m}{st(step, until)}{extra}/>'


def fact(x, y, label, w=None, h=84, size=30, cls="", step=None, until=None, pad=26):
    """One fact of a sentence. Returns (svg, width)."""
    w = w or round(tw(label, size) + 2 * pad)
    o = (f'<g class="fc {cls}"{st(step, until)}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>'
         f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.35:.1f}" font-size="{size}" text-anchor="middle" class="md">{label}</text></g>')
    return o, w


def sentence(x, y, facts, gap=14, h=84, size=30, classes=None, step=None, until=None, pad=26):
    """A sentence as a row of fact chips. Returns (svg, [(x, w), ...])."""
    o, pos, cx = [], [], x
    for i, f in enumerate(facts):
        c = (classes or {}).get(i, "")
        s, w = fact(cx, y, f, h=h, size=size, cls=f"f{i} {c}", step=step, until=until, pad=pad)
        o.append(s)
        pos.append((cx, w))
        cx += w + gap
    return "".join(o), pos


def qchip(x, y, s=46, cls="", label="?", step=None, until=None, extra=""):
    """One training question."""
    return (f'<g class="qc {cls}"{st(step, until)}{extra}><rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" rx="{round(s * 0.22)}"/>'
            f'<text x="{x + s / 2:.1f}" y="{y + s / 2 + s * 0.17:.1f}" font-size="{round(s * 0.5)}" text-anchor="middle" class="mono md">{label}</text></g>')


class Plane:
    """A two-axis map. x: how often the changed things are answered with the new value.
    y: how often the unchanged things are still right. Better is up and to the right.
    With the default 0..100 ranges the goal ring sits in the top right corner; a zoomed window gets a
    small "better" arrow instead and should be drawn with inset()."""

    def __init__(self, x0, y_bottom, w, h, xlab, ylab, xr=(0, 100), yr=(0, 100), xt=None, yt=None):
        self.x0, self.yb, self.w, self.h, self.xlab, self.ylab = x0, y_bottom, w, h, xlab, ylab
        self.xr, self.yr = xr, yr
        self.full = xr == (0, 100) and yr == (0, 100)
        self.xt = xt or (0, 50, 100)
        self.yt = yt or (50, 100)

    def px(self, v):
        return self.x0 + self.w * (v - self.xr[0]) / (self.xr[1] - self.xr[0])

    def py(self, v):
        return self.yb - self.h * (v - self.yr[0]) / (self.yr[1] - self.yr[0])

    def axes(self, step=None, goal=True, until=None, goal_r=26):
        x0, x1, yb, yt = self.x0, self.x0 + self.w, self.yb, self.yb - self.h
        o = f'<g class="plane"{st(step, until)}>'
        gx = (50,) if self.full else [v for v in self.xt if v != self.xr[0]]
        gy = (50,) if self.full else [v for v in self.yt if v != self.yr[0]]
        for v in gx:
            o += f'<path d="M{self.px(v):.1f},{yt} V{yb}" class="s-line f-none" stroke-width="1.6"/>'
        for v in gy:
            o += f'<path d="M{x0},{self.py(v):.1f} H{x1}" class="s-line f-none" stroke-width="1.6"/>'
        if self.full:
            o += f'<path d="M{x0},{yt} V{yb} H{x1}" class="s-g f-none" stroke-width="3"/>'
        else:
            o += f'<rect x="{x0}" y="{yt}" width="{self.w}" height="{self.h}" class="s-g f-none" stroke-width="3"/>'
        for v in self.xt:
            o += T(self.px(v), yb + 50, str(v), 38, "g", anchor="middle")
        for v in self.yt:
            o += T(x0 - 16, self.py(v) + 13, str(v), 38, "g", anchor="end")
        o += T(x1, yb + 97, self.xlab, 46, "", anchor="end")
        o += T(x0 - 56, yt - 34, self.ylab, 46, "")
        if goal and self.full:
            o += f'<circle cx="{x1}" cy="{yt}" r="{goal_r}" class="goal"/><circle cx="{x1}" cy="{yt}" r="{round(goal_r / 3)}" class="f-g"/>'
            o += T(x1, yt - 44, "goal", 44, "b", anchor="middle")
        return o + '</g>'

    def window(self, other, step=None, until=None, label=None):
        """The rectangle of another (zoomed) plane, drawn on this one."""
        x, y = self.px(other.xr[0]), self.py(other.yr[1])
        w, h = self.px(other.xr[1]) - x, self.py(other.yr[0]) - y
        o = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" class="s-ink f-none" stroke-width="6"{st(step, until)}/>'
        if label:
            o += T(x, y + h + 30, label, 23, "m", step=step, until=until)
        return o

    def corner(self, pos, lines, step=None, until=None, size=40):
        """Plain words in a corner of the map, so the corners can be read without the axis titles. pos: tr or br."""
        x1, yt = self.x0 + self.w, self.yb - self.h
        o = ""
        for i, ln in enumerate(lines):
            y = (yt + 86 + i * 46) if pos == "tr" else (self.yb - 24 - (len(lines) - 1 - i) * 46)
            o += T(x1 - 20, y, ln, size, "g hl", anchor="end", step=step, until=until)
        return o

    def diamond(self, xv, yv, step=None, until=None, r=30, cls="f-ink"):
        """A reference that is not a memory being fixed (a model that memorized nothing, a system without a memory)."""
        cx, cy = self.px(xv), self.py(yv)
        pts = f"{cx:.1f},{cy - r:.1f} {cx + r:.1f},{cy:.1f} {cx:.1f},{cy + r:.1f} {cx - r:.1f},{cy:.1f}"
        return f'<polygon points="{pts}" class="pt {cls}"{st(step, until)}/>'

    def inset(self, x, y, s=96, caption=("this window inside", "the full 0 to 100 square"), step=None):
        """A small 0..100 square with the plotted window marked, so a zoomed plot is read as zoomed."""
        k = s / 100
        o = f'<g{st(step)}><rect x="{x}" y="{y}" width="{s}" height="{s}" class="inset"/>'
        o += (f'<rect x="{x + self.xr[0] * k:.1f}" y="{y + (100 - self.yr[1]) * k:.1f}" width="{(self.xr[1] - self.xr[0]) * k:.1f}" '
              f'height="{(self.yr[1] - self.yr[0]) * k:.1f}" class="inset-w"/>')
        for i, c in enumerate(caption):
            o += T(x - 14, y + s - 30 + i * 26, c, 20, "m", anchor="end")
        return o + '</g>'

    def point(self, xv, yv, label=None, val=False, cls="f-ink", step=None, until=None, dx=36, dy=16, anchor=None, r=24, lcls="b", size=48, sub=None,
              subsize=40, subcls="g num"):
        """A point with a direct label. val=True adds the two values in small gray type under the label."""
        cx, cy = self.px(xv), self.py(yv)
        o = f'<g{st(step, until)}><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" class="pt {cls}"/>'
        if label:
            a = f' text-anchor="{anchor}"' if anchor else ""
            o += f'<text x="{cx + dx:.1f}" y="{cy + dy:.1f}" font-size="{size}" class="{lcls} hl"{a}>{label}</text>'
            t = sub if sub else (f"changed {xv:.1f} · rest {yv:.1f}" if val else None)
            if t:
                o += f'<text x="{cx + dx:.1f}" y="{cy + dy + max(size, subsize) * 0.98:.1f}" font-size="{subsize}" class="{subcls} hl"{a}>{t}</text>'
        return o + '</g>'

    def path(self, pts, cls="s-ink", w=3.5, step=None, until=None, draw=True, extra=""):
        d = "M" + " L".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in pts)
        c = cls + (" draw" if draw else "")
        pl = ' pathLength="1"' if draw else ""
        return f'<path d="{d}" class="{c} f-none" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{pl}{st(step, until)}{extra}/>'

    def move(self, a, b, cls="s-acc", w=10, step=None, until=None, gap=30, head="ahb-acc", dash=False):
        """A line from point a to point b that stops short of both dots, with a head that fades in after it."""
        import math
        ax, ay, bx, by = self.px(a[0]), self.py(a[1]), self.px(b[0]), self.py(b[1])
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        sx, sy, ex, ey = ax + ux * gap, ay + uy * gap, bx - ux * (gap + 26), by - uy * (gap + 26)
        # the shaft stops inside the head, so its round end does not show past the tip
        tx, ty = ex - ux * 20, ey - uy * 20
        if dash:
            o = f'<path d="M{sx:.1f},{sy:.1f} L{tx:.1f},{ty:.1f}" class="{cls} f-none dash" stroke-width="{w}"{st(step, until)}/>'
        else:
            o = f'<path d="M{sx:.1f},{sy:.1f} L{tx:.1f},{ty:.1f}" class="{cls} f-none draw" stroke-width="{w}" stroke-linecap="round" pathLength="1"{st(step, until)}/>'
        o += (f'<path d="M{ex:.1f},{ey:.1f} L{ex + ux * 2:.1f},{ey + uy * 2:.1f}" class="{cls} f-none late" stroke-width="{w}" stroke-opacity="0" '
              f'marker-end="url(#{head})"{st(step, until)}/>')
        return o


class Line:
    """A number line from lo to hi with labeled markers."""

    def __init__(self, x0, x1, y, lo=0, hi=100):
        self.x0, self.x1, self.y, self.lo, self.hi = x0, x1, y, lo, hi

    def px(self, v):
        return self.x0 + (self.x1 - self.x0) * (v - self.lo) / (self.hi - self.lo)

    def axis(self, ticks, minor=None, suffix="", label=None, step=None, label_at="end"):
        o = f'<g{st(step)}><path d="M{self.x0},{self.y} H{self.x1}" class="s-g f-none" stroke-width="2.5"/>'
        for v in (minor or []):
            o += f'<path d="M{self.px(v):.1f},{self.y - 7} V{self.y + 7}" class="s-line f-none" stroke-width="2"/>'
        for v in ticks:
            o += f'<path d="M{self.px(v):.1f},{self.y - 11} V{self.y + 11}" class="s-g f-none" stroke-width="2.2"/>'
            o += T(self.px(v), self.y + 48, f"{v}{suffix}", 28, "m", anchor="middle")
        if label:
            o += T(self.x1 if label_at == "end" else self.x0, self.y + 92, label, 28, "g", anchor=label_at)
        return o + '</g>'

    def mark(self, v, label=None, value=None, up=True, cls="f-ink", lcls="b", step=None, until=None, stem=64, r=12, size=28,
             anchor="middle", detail=None, dxl=0, vsize=36, vcls="", shape="circle"):
        """A dot on the line with a stem. Read from the top: label, gray detail, value (up) or value, label, detail (down)."""
        x = self.px(v)
        vt = f"{v:.1f}" if value is None else value
        a = f'text-anchor="{anchor}"'
        tx = x + dxl
        o = f'<g{st(step, until)}>'
        if up:
            ys = self.y - stem
            yv = ys - 12
            yd = yv - vsize - 4
            yl = (yd - 32) if detail else (yv - vsize - 6)
        else:
            ys = self.y + stem
            yv = ys + vsize
            yl = yv + size + 14
            yd = yl + 32
        o += f'<path d="M{x:.1f},{self.y} V{ys}" class="s-m f-none" stroke-width="2"/>'
        if shape == "diamond":
            q = r + 2
            o += f'<polygon points="{x:.1f},{self.y - q} {x + q:.1f},{self.y} {x:.1f},{self.y + q} {x - q:.1f},{self.y}" class="pt {cls}"/>'
        else:
            o += f'<circle cx="{x:.1f}" cy="{self.y}" r="{r}" class="pt {cls}"/>'
        o += f'<text x="{tx:.1f}" y="{yv:.1f}" font-size="{vsize}" class="b num {vcls}" {a}>{vt}</text>'
        if label:
            o += f'<text x="{tx:.1f}" y="{yl:.1f}" font-size="{size}" class="{lcls}" {a}>{label}</text>'
        if detail:
            o += f'<text x="{tx:.1f}" y="{yd:.1f}" font-size="24" class="g" {a}>{detail}</text>'
        return o + '</g>'

    def seg(self, a, b, cls="s-acc", w=12, step=None, until=None, draw=True, dy=0, dash=False):
        c = cls + (" draw" if draw and not dash else "") + (" dash" if dash else "")
        pl = ' pathLength="1"' if draw and not dash else ""
        return f'<path d="M{self.px(a):.1f},{self.y + dy} H{self.px(b):.1f}" class="{c} f-none" stroke-width="{w}" stroke-linecap="butt"{pl}{st(step, until)}/>'


def table_css(slide, n_rows_by_state):
    """Bottom rule on the last visible row of a table revealed row by row. n_rows_by_state[k] = rows shown at click k."""
    return "".join(f'.sl-{slide}[data-now="{k}"] table.bt tr.r{n} td{{border-bottom:2.5px solid var(--ink)}}'
                   for k, n in enumerate(n_rows_by_state))


DEFS = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<marker id="ah" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#4a5058"/></marker>
<marker id="ah-ink" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#15181c"/></marker>
<marker id="ah-acc" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#2468cc"/></marker>
<marker id="ahb-acc" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="44" markerHeight="44" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#2468cc"/></marker>
<marker id="ahb" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="44" markerHeight="44" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#4a5058"/></marker>
<marker id="ah-m" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#7c838d"/></marker>
</defs></svg>'''

# CSS shared by this deck's figures (added after engine.css)
CSS = '''
.fc rect{fill:var(--paper);stroke:var(--ink2);stroke-width:2.5;transition:fill .4s ease,stroke .4s ease}
.fc text{transition:fill .4s ease}
.fc.acc rect{fill:var(--acc-soft);stroke:var(--acc)} .fc.acc text{fill:var(--acc-ink)}
.fc.dim rect{stroke:var(--line)} .fc.dim text{fill:var(--mute)}
.fc.old rect{stroke:var(--mute);stroke-width:4;stroke-dasharray:10 8} .fc.old text{fill:var(--ink2)}
.fc.tested rect{stroke:var(--ink);stroke-width:6} .fc.tested text{font-weight:600}
.hl{paint-order:stroke;stroke:var(--paper);stroke-width:12px;stroke-linejoin:round}
.qc rect{fill:var(--paper);stroke:var(--ink2);stroke-width:2.2;transition:fill .35s ease,stroke .35s ease}
.qc text{fill:var(--ink2);transition:fill .35s ease}
.qc.acc rect{fill:var(--acc);stroke:var(--acc)} .qc.acc text{fill:#fff}
.qc.dim rect{stroke:var(--line)} .qc.dim text{fill:var(--mute)}
.pt{stroke:var(--paper);stroke-width:3}
.pt.hollow{fill:var(--paper);stroke:var(--ink);stroke-width:9}
.pt.hollow.acc{stroke:var(--acc)}
.pt.gray{fill:#6b7280}
.goal{fill:none;stroke:var(--ink2);stroke-width:5}
.inset{fill:var(--paper);stroke:var(--mute);stroke-width:1.5}
.inset-w{fill:var(--cell);stroke:var(--ink2);stroke-width:1.5}
.late[data-step]{transition:opacity .25s ease .6s}
.num{font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.doc{fill:var(--cell)}
.note{fill:var(--paper);stroke:var(--line);stroke-width:2}
.big{font-size:44px;line-height:1.3;font-weight:600;margin:0}
.shake{animation:wob .5s ease}
.dash{stroke-dasharray:9 7}
:root{--mute:#676e78}
.note.old{stroke:var(--mute);stroke-dasharray:7 6}
.thin{stroke-dasharray:3 7}
'''
