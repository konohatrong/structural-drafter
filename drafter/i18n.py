"""
drafter.i18n: a second language for a drawing set (opt-in; engineer 07/12/2026: "create another drawing as Thai
version with some specific word can be in english"). Terms: docs/general/THAI_TERMS.md.

Off unless the environment sets it, so every set builds exactly as before:

    DRAFTER_LANG=th        translate: every label and every note paragraph is looked up in the dictionaries and
                           drawn in TH Sarabun New (style AN -> THS, ANB -> THSB), shaped for AutoCAD (thai.cad_thai)
    DRAFTER_LANG=collect   English output; every string the set writes is recorded and dumped at exit to
                           DRAFTER_I18N_DUMP (default i18n_keys.json in the working folder), to build the dictionary
    DRAFTER_I18N=<a.json>;<b.json>   dictionaries, later ones win (the toolkit's drafter/i18n/th.json is always read
                           first)

A dictionary is JSON: {"exact": {english: thai}, "rules": [[regex, template], ...], "keep": [regex, ...]}.
"exact" matches the whole string after collapsing spaces; a rule's template takes the regex groups ({1}, {2});
"keep" lists strings meant to stay English (marks, bar notation, levels), so they are not reported as missing.

The hooks (each a no-op when off): fonts.text_w measures the translated string in its own font, fonts.wrap and the
engines' wrap_s translate a paragraph before wrapping it, td_engine.text / mtext draw the translated label, the title
block attributes are translated. A string with no translation stays English and is listed in the build's
i18n_missing.json, so the dictionary can be completed.
"""
import atexit
import json
import os
import re
from pathlib import Path

LANG = (os.environ.get("DRAFTER_LANG") or "").strip().lower() or None
ACTIVE = LANG == "th"
COLLECT = LANG == "collect"
THAI = re.compile("[฀-๿]")
STYLE = {"AN": "THS", "ANB": "THSB"}
MTEXT_SLACK = 1.15                # Thai MTEXT box width x this: AutoCAD must not re-wrap the wrapped lines
FONT = {"THS": ("THSarabunNew.ttf", "TH Sarabun New"), "THSB": ("THSarabunNew Bold.ttf", "TH Sarabun New")}

_EXACT, _RULES, _KEEP = {}, [], []
_SEEN = {}                      # collect: string -> count (labels)
_PARA = {}                      # collect: paragraphs wrapped by the engines -> count
_MISS = {}                      # translate: strings left in English -> count


def _norm(s):
    return " ".join(str(s).split())


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    for k, v in d.get("exact", {}).items():
        _EXACT[_norm(k)] = v
    for rx, tpl in d.get("rules", []):
        _RULES.append((re.compile(rx), tpl))
    for rx in d.get("keep", []):
        _KEEP.append(re.compile(rx))


if ACTIVE or COLLECT:
    _base = Path(__file__).with_name("i18n") / "th.json"
    if _base.exists():
        load(_base)
    for _p in filter(None, (os.environ.get("DRAFTER_I18N") or "").split(";")):
        load(_p)


def has_thai(s):
    return bool(THAI.search(str(s)))


def tr(s, record=True, kind="text"):
    """the Thai of s (whole-string lookup, then the rules); s itself when off, already Thai, kept or unknown"""
    if not (ACTIVE or COLLECT) or not isinstance(s, str) or not s.strip():
        return s
    if COLLECT:
        if record and not has_thai(s):
            d = _PARA if kind == "para" else _SEEN
            d[_norm(s)] = d.get(_norm(s), 0) + 1
        return s
    if has_thai(s):
        return s
    n = _norm(s)
    if n in _EXACT:
        return _EXACT[n]
    for rx, tpl in _RULES:
        m = rx.fullmatch(n)
        if m:
            return re.sub(r"\{(\d+)\}", lambda g: tr(m.group(int(g.group(1))) or "", record=False), tpl)
    if record and re.search("[A-Za-z]{2,}", n) and not any(k.fullmatch(n) for k in _KEEP):
        _MISS[n] = _MISS.get(n, 0) + 1
    return s


def style_for(s, style):
    """the text style a (translated) string is drawn in: on the Thai edition every Arial Narrow text in TH Sarabun New,
    the English-only labels too, so a sheet reads in one font (engineer 08/12/2026, after "not the right font?" on
    A97: "Whole Thai edition")"""
    return STYLE.get(style, style) if ACTIVE else style


def ensure_style(doc, style):
    if style in FONT and style not in doc.styles:
        font, family = FONT[style]
        doc.styles.add(style, font=font).set_extended_font_data(family=family, bold=(style == "THSB"))


def dim_style(doc, style="AN"):
    """the text style of a dimension style: TH Sarabun New on the Thai edition (the dimension values in the sheet's
    one font), the style itself otherwise"""
    st = style_for("", style)
    if doc is not None:
        ensure_style(doc, st)
    return st


def draw(doc, s, style):
    """(text to write, style) for a label written into the DXF: translated, shaped for AutoCAD (Thai only), in the
    Thai edition's font"""
    if not ACTIVE:
        tr(s)
        return s, style
    t = tr(s)
    st = style_for(t, style)
    ensure_style(doc, st)
    if not has_thai(t):
        return t, st
    from .thai import cad_thai
    return cad_thai(t), st


_CMAP = {}


def _has(style, c):
    if style not in _CMAP:
        from .fonts import _font
        _CMAP[style] = _font(style)[0]
    return ord(c) in _CMAP[style]


def fallback(s, style):
    """True when a Thai-styled string holds a character TH Sarabun New lacks (Greek, arrows): AutoCAD would draw it
    in a substitute font (ArialMT, SimSun - refused by the plot's font check)"""
    return ACTIVE and style in FONT and any(not _has(style, c) for c in s if not c.isspace())


def inline_fallback(s, style, escape=False):
    """s with each run of characters TH Sarabun New lacks switched inline to Arial Narrow (MTEXT codes);
    escape: s is plain text, its braces and backslashes escaped"""
    out, run = [], ""
    sw = "{\\fArial Narrow|b%d|i0|c0|p34;%s}"
    for c in s:
        if c.isspace() or _has(style, c) or (not escape and c in "\\{};"):
            if run:
                out.append(sw % (style == "THSB", run))
                run = ""
            out.append({"{": "\\{", "}": "\\}", "\\": "\\\\"}.get(c, c) if escape else c)
        else:
            run += c
    if run:
        out.append(sw % (style == "THSB", run))
    return "".join(out)


_BASE = {}


def _base_k(style):
    """AutoCAD's "bottom" of a TEXT in this style, below the baseline, per unit of text height (= the font's
    descender over its cap height): Arial Narrow 0.30, TH Sarabun New 0.96 (07/12/2026, markup of the Thai A95)"""
    if style not in _BASE:
        from fontTools.ttLib import TTFont
        from .fonts import FONT_DIR, _font
        f = FONT[style][0] if style in FONT else ("ARIALNB.TTF" if style == "ANB" else "ARIALN.TTF")
        _BASE[style] = -TTFont(str(FONT_DIR / f))["hhea"].descent / _font(style)[2]
    return _BASE[style]


def place(p, h, align, rot, style_en):
    """(point, alignment) for a Thai TEXT laid out as a style_en (Arial Narrow) one. AutoCAD puts a BOTTOM-aligned
    text's descender line on the point, and TH Sarabun New's descender is 0.96 of the text height against Arial
    Narrow's 0.30: a bottom-aligned Thai line rose 1.3 mm (at 2.0 mm) above the English it replaces, into the table or
    the line above (markup of the Thai A95, 07/12/2026). It is drawn on its baseline instead, at the English
    baseline. TOP and MIDDLE are cap-height based in both fonts and stay."""
    import math
    from ezdxf.enums import TextEntityAlignment as TA
    m = {"BOTTOM_LEFT": TA.LEFT, "BOTTOM_CENTER": TA.CENTER, "BOTTOM_RIGHT": TA.RIGHT}
    if align.name not in m:
        return p, align
    k = _base_k(style_en if style_en in ("AN", "ANB") else "AN") * h
    a = math.radians(rot or 0.0)
    return (p[0] - math.sin(a) * k, p[1] + math.cos(a) * k), m[align.name]


def mixed_text(sp, s, p, h, attribs, align, rot, style, style_en="AN"):
    """s on one line: its runs in TH Sarabun New and the characters that font lacks (Greek, arrows) in Arial Narrow,
    as TEXT entities side by side on one baseline (an MTEXT moved off the line in AutoCAD). Returns the first."""
    import math
    from ezdxf.enums import TextEntityAlignment as TA
    from .fonts import text_w
    an = "ANB" if style == "THSB" else "AN"
    runs = []
    for c in s:
        st = style if (c.isspace() or _has(style, c)) else an
        if runs and runs[-1][1] == st:
            runs[-1][0] += c
        else:
            runs.append([c, st])
    ws = [text_w(t, h, st) for t, st in runs]
    p, align = place(p, h, align, rot, style_en)
    name = align.name
    hz = ("RIGHT" if name.endswith("RIGHT") else
          "CENTER" if (name.endswith("CENTER") or name in ("MIDDLE", "ALIGNED", "FIT")) else "LEFT")
    va = {"TOP": TA.TOP_LEFT, "MIDDLE": TA.MIDDLE_LEFT}.get(name.split("_")[0], TA.LEFT)
    if name == "MIDDLE":
        va = TA.MIDDLE_LEFT
    tot = sum(ws)
    x0 = {"LEFT": 0.0, "CENTER": -tot / 2, "RIGHT": -tot}[hz]
    a = math.radians(rot or 0.0)
    first = None
    for (t, st), w in zip(runs, ws):
        q = (p[0] + math.cos(a) * x0, p[1] + math.sin(a) * x0)
        e = sp.add_text(t, height=h, rotation=rot, dxfattribs=dict(attribs, style=st))
        e.set_placement(q, align=va)
        first = first or e
        x0 += w
    return first


def finish(doc):
    """before the save, Thai edition: every MTEXT in a Thai style (dimension values included: their style is TH Sarabun)
    with a character TH Sarabun New lacks gets that run in Arial Narrow inline (a Δ dimension on 1114 plotted in
    ISOCPEUR, 08/12/2026). Returns the number of MTEXT changed"""
    if not ACTIVE:
        return 0
    dim_st = {ds.dxf.name: ds.dxf.get("dimtxsty", "Standard") for ds in doc.dimstyles}
    n = 0
    for lay in list(doc.blocks) + list(doc.layouts):
        for e in lay:
            st = None
            if e.dxftype() == "MTEXT":
                st = e.dxf.style
            elif e.dxftype() == "DIMENSION" and e.dxf.hasattr("text") and e.dxf.text not in ("", "<>", " "):
                st = dim_st.get(e.dxf.get("dimstyle", ""), None)
            if st not in FONT:
                continue
            t = e.text if e.dxftype() == "MTEXT" else e.dxf.text
            if "\\f" in t or not fallback(t.replace("\\P", " "), st):
                continue
            new = inline_fallback(t, st)
            if e.dxftype() == "MTEXT":
                e.text = new
            else:
                e.dxf.text = new
            n += 1
    return n


def check_lines(lines, h, width, style="AN"):
    """a wrapped Thai line still wider than its column (one Thai word with no space to break at): reported, so the
    translation can be shortened or given a space"""
    if ACTIVE:
        from .fonts import text_w
        for ln in lines:
            if has_thai(ln) and " " not in ln.strip() and text_w(ln, h, style) > width + 0.05:
                print(f"  !! i18n: '{ln}' is {text_w(ln, h, style):.1f} mm in a {width:.1f} mm column")
    return lines


def para(s):
    """a paragraph about to be wrapped: its translation (spaces in the Thai mark where a line may break)"""
    return tr(s, kind="para") if (ACTIVE or COLLECT) else s


def _dump():
    if COLLECT and (_SEEN or _PARA):
        out = Path(os.environ.get("DRAFTER_I18N_DUMP") or "i18n_keys.json")
        old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        for kind, d in (("text", _SEEN), ("para", _PARA)):
            o = old.setdefault(kind, {})
            for k, v in d.items():
                o[k] = o.get(k, 0) + v
        out.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        print(f"i18n: {len(_SEEN)} labels, {len(_PARA)} paragraphs recorded -> {out}")
    if ACTIVE:
        out = Path(os.environ.get("DRAFTER_I18N_MISSING") or "i18n_missing.json")
        out.write_text(json.dumps(dict(sorted(_MISS.items())), ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"i18n: Thai; {len(_MISS)} strings without a translation -> {out}")


atexit.register(_dump)
