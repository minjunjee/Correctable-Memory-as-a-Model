"""SVG building blocks shared by the slides. All coordinates are stage pixels inside a 1700-wide figure.

The deck draws everything from a small family: fact chips (a sentence cut into facts), question chips
(one training question each), 100-square blocks (per cent of cases), a 900-square field (the 900 changed
test facts), and plain boxes for models and stores.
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
        o += T(x + w / 2, cy + size * 0.95, sub, round(size * 0.66), "g", anchor="middle")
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


def sentence(x, y, facts, gap=14, h=84, size=30, classes=None, step=None, until=None):
    """A sentence as a row of fact chips. Returns (svg, [(x, w), ...])."""
    o, pos, cx = [], [], x
    for i, f in enumerate(facts):
        c = (classes or {}).get(i, "")
        s, w = fact(cx, y, f, h=h, size=size, cls=f"f{i} {c}", step=step, until=until)
        o.append(s)
        pos.append((cx, w))
        cx += w + gap
    return "".join(o), pos


def qchip(x, y, s=46, cls="", label="?", step=None, until=None, extra=""):
    """One training question."""
    return (f'<g class="qc {cls}"{st(step, until)}{extra}><rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" rx="{round(s * 0.22)}"/>'
            f'<text x="{x + s / 2:.1f}" y="{y + s / 2 + s * 0.17:.1f}" font-size="{round(s * 0.5)}" text-anchor="middle" class="mono md">{label}</text></g>')


def squares(x, y, cols, rows, cell, gap, marks, cls="", rx=4):
    """A block of squares filled column by column. marks: [(class, start, end)] index ranges in fill order.
    Returns (svg, width, height)."""
    o = [f'<g class="sq {cls}" transform="translate({x} {y})">']
    for c in range(cols):
        for r in range(rows):
            i = c * rows + r
            k = " ".join(m for m, a, b in marks if a <= i < b)
            o.append(f'<rect class="{k}" x="{c * (cell + gap)}" y="{r * (cell + gap)}" width="{cell}" height="{cell}" rx="{rx}" style="--c:{c}"/>')
    o.append('</g>')
    return "".join(o), cols * (cell + gap) - gap, rows * (cell + gap) - gap


def pct_marks(values):
    """For a 100-square block that shows a different percentage in each state."""
    return [(f"s{k}", 0, round(v)) for k, v in enumerate(values)]


def state_css(slide, sel, n_states, rule):
    """CSS that applies `rule` to `.sK` squares of `sel` while the slide is in state K."""
    return ",".join(f'.sl-{slide}[data-now="{k}"] {sel} .s{k}' for k in range(n_states)) + "{" + rule + "}"


def table_css(slide, n_rows_by_state):
    """Bottom rule on the last visible row of a table revealed row by row. n_rows_by_state[k] = rows shown at click k."""
    return "".join(f'.sl-{slide}[data-now="{k}"] table.bt tr.r{n} td{{border-bottom:2.5px solid var(--ink)}}'
                   for k, n in enumerate(n_rows_by_state))


DEFS = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<marker id="ah" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#4a5058"/></marker>
<marker id="ah-ink" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#15181c"/></marker>
<marker id="ah-acc" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#2468cc"/></marker>
<marker id="ah-m" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0.6 L9.4,5 L0,9.4 Z" fill="#7c838d"/></marker>
</defs></svg>'''

# CSS shared by this deck's figures (added after engine.css)
CSS = '''
.fc rect{fill:var(--paper);stroke:var(--ink2);stroke-width:2.5;transition:fill .4s ease,stroke .4s ease}
.fc text{transition:fill .4s ease}
.fc.acc rect{fill:var(--acc-soft);stroke:var(--acc)} .fc.acc text{fill:var(--acc-ink)}
.fc.dim rect{stroke:var(--line)} .fc.dim text{fill:var(--mute)}
.fc.old rect{stroke:var(--mute);stroke-dasharray:7 6} .fc.old text{fill:var(--ink2)}
.qc rect{fill:var(--paper);stroke:var(--ink2);stroke-width:2.2;transition:fill .35s ease,stroke .35s ease}
.qc text{fill:var(--ink2);transition:fill .35s ease}
.qc.acc rect{fill:var(--acc);stroke:var(--acc)} .qc.acc text{fill:#fff}
.qc.dim rect{stroke:var(--line)} .qc.dim text{fill:var(--mute)}
.sq rect{fill:var(--cell);transition:fill .45s ease;transition-delay:calc(var(--c)*14ms)}
.num{font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.doc{fill:var(--cell)}
.note{fill:var(--paper);stroke:var(--line);stroke-width:2}
.big{font-size:44px;line-height:1.3;font-weight:600;margin:0}
.shake{animation:wob .5s ease}
.dash{stroke-dasharray:9 7}
'''
