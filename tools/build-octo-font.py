"""Build Manrope Octo as a variable font (wght 200 to 800).

Manrope Octo is Manrope with the logo's arched "o". The old file was a single
static weight. This script takes the site's trimmed variable Manrope
(site/assets/fonts/manrope-latin.woff2), redraws the arch at the lightest and
heaviest weights, and writes site/assets/fonts/manrope-octo-latin.woff2.

The arch outline is the one from the original Manrope Octo, treated as weight
400. At other weights its side and crown strokes scale with Manrope's own "o"
strokes, and its width follows Manrope's "o" advance. Every other glyph,
the kerning and the metrics are Manrope's, untouched.

    python3 -m venv .venv && .venv/bin/pip install fonttools brotli
    .venv/bin/python tools/build-octo-font.py
"""
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen, replayRecording
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_v_a_r import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site/assets/fonts/manrope-latin.woff2"
OUT = ROOT / "site/assets/fonts/manrope-octo-latin.woff2"

# The original arched "o" (2000 UPM), one closed contour of quadratic segments.
# Points are tagged: "o" outer edge, "i" inner edge, "t" a tip shared by both.
ARCH = [
    ("move", [("o", 97, 637)]),
    ("q", [("o", 89, 584), ("o", 89, 539)]),
    ("q", [("o", 89, 384), ("o", 226, 97), ("t", 322, 0)]),
    ("q", [("i", 254, 94), ("i", 188, 309), ("i", 188, 419)]),
    ("q", [("i", 188, 557), ("i", 237, 685)]),
    ("q", [("i", 260, 745), ("i", 370, 879), ("i", 515, 969), ("i", 588, 969)]),
    ("q", [("i", 663, 969), ("i", 806, 878), ("i", 910, 745), ("i", 931, 685)]),
    ("q", [("i", 986, 557), ("i", 986, 407)]),
    ("q", [("i", 986, 299), ("i", 922, 90), ("t", 856, 0)]),
    ("q", [("o", 955, 99), ("o", 1096, 380), ("o", 1096, 532)]),
    ("q", [("o", 1096, 586), ("o", 1086, 637)]),
    ("q", [("o", 1056, 787), ("o", 896, 1021), ("o", 763, 1109)]),
    ("q", [("o", 729, 1132), ("o", 640, 1156), ("o", 591, 1156)]),
    ("q", [("o", 543, 1156), ("o", 453, 1132), ("o", 417, 1109)]),
    ("q", [("o", 279, 1018), ("o", 121, 784), ("o", 97, 637)]),
]
# Reference measurements of the arch as drawn (weight 400).
OUT_L, OUT_R, TOP = 89, 1096, 1156
IN_L, IN_R, IN_TOP = 188, 986, 969
SIDE_L, SIDE_R, CROWN = IN_L - OUT_L, OUT_R - IN_R, TOP - IN_TOP

# Glyphs drawn as the arch plus Manrope's own accent contours.
ACCENTED = ["ograve", "oacute", "ocircumflex", "otilde", "odieresis"]


def o_metrics(font):
    """Manrope "o" at a static instance: right edge, side stroke, crown stroke."""
    rec = RecordingPen()
    font.getGlyphSet()["o"].draw(rec)
    starts = [i for i, (op, _) in enumerate(rec.value) if op == "moveTo"]
    outer = [p for _, a in rec.value[: starts[1]] for p in a]
    inner = [p for _, a in rec.value[starts[1]:] for p in a]
    ox0 = min(x for x, _ in outer)
    ox1 = max(x for x, _ in outer)
    ix0 = min(x for x, _ in inner)
    top = max(y for _, y in outer)
    itop = max(y for _, y in inner)
    return {"right": ox1, "side": ix0 - ox0, "crown": top - itop}


def arch_points(m, ref):
    """Arch outline for a master with metrics m, given the 400 metrics ref."""
    k_side = m["side"] / ref["side"]
    k_crown = m["crown"] / ref["crown"]
    out_r = OUT_R + (m["right"] - ref["right"])
    in_l = OUT_L + SIDE_L * k_side
    in_r = out_r - SIDE_R * k_side
    in_top = TOP - CROWN * k_crown

    def place(kind, x, y):
        if kind == "o":
            return (OUT_L + (x - OUT_L) * (out_r - OUT_L) / (OUT_R - OUT_L), y)
        nx = in_l + (x - IN_L) * (in_r - in_l) / (IN_R - IN_L)
        ny = y * in_top / IN_TOP
        return (nx, ny)

    return [(op, [place(*p) for p in pts]) for op, pts in ARCH]


def draw_arch(pen, segs):
    for op, pts in segs:
        pts = [(round(x), round(y)) for x, y in pts]
        if op == "move":
            pen.moveTo(pts[0])
        else:
            pen.qCurveTo(*pts)
    pen.closePath()


def glyph_for(name, segs, static):
    """New glyph: the arch, plus Manrope's accent contours (those wholly above
    the x-height), in Manrope's order."""
    pen = TTGlyphPen(None)
    draw_arch(pen, segs)
    if name != "o":
        rec = RecordingPen()
        static.getGlyphSet()[name].draw(rec)
        starts = [i for i, (op, _) in enumerate(rec.value) if op == "moveTo"]
        bounds = starts[1:] + [len(rec.value)]
        for a, b in zip(starts, bounds):
            contour = rec.value[a:b]
            if min(y for _, pts in contour for _, y in pts) > 1110:
                replayRecording(contour, pen)
    return pen.glyph()


def coords(glyph, glyf):
    c, _, _ = glyph.getCoordinates(glyf)
    return list(c)


def main():
    var = TTFont(SRC)
    lo = instantiateVariableFont(TTFont(SRC), {"wght": 200})
    mid = instantiateVariableFont(TTFont(SRC), {"wght": 400})
    hi = instantiateVariableFont(TTFont(SRC), {"wght": 800})
    ref = o_metrics(mid)
    seg_lo = arch_points(o_metrics(lo), ref)
    seg_hi = arch_points(o_metrics(hi), ref)

    glyf, gvar, hmtx = var["glyf"], var["gvar"], var["hmtx"]
    for name in ["o"] + ACCENTED:
        g_lo = glyph_for(name, seg_lo, lo)
        g_hi = glyph_for(name, seg_hi, hi)
        c_lo = coords(g_lo, lo["glyf"])
        c_hi = coords(g_hi, hi["glyf"])
        assert len(c_lo) == len(c_hi), name
        assert list(g_lo.endPtsOfContours) == list(g_hi.endPtsOfContours), name
        adv_lo, adv_hi = lo["hmtx"][name][0], hi["hmtx"][name][0]
        g_lo.recalcBounds(glyf)
        glyf[name] = g_lo
        hmtx[name] = (adv_lo, g_lo.xMin)
        deltas = [(round(b[0] - a[0]), round(b[1] - a[1])) for a, b in zip(c_lo, c_hi)]
        # Phantom points: left side bearing origin, advance, top, bottom.
        deltas += [(0, 0), (adv_hi - adv_lo, 0), (0, 0), (0, 0)]
        gvar.variations[name] = [TupleVariation({"wght": (0.0, 1.0, 1.0)}, deltas)]

    name_tbl = var["name"]
    for rec in list(name_tbl.names):
        if rec.nameID in (1, 3, 4, 16, 21):
            name_tbl.setName(str(rec).replace("Manrope", "Manrope Octo"), rec.nameID,
                             rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID in (6, 25):
            name_tbl.setName(str(rec).replace("Manrope", "ManropeOcto"), rec.nameID,
                             rec.platformID, rec.platEncID, rec.langID)
    var.flavor = "woff2"
    var.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
