"""
Query tracker with callouts: the answer to a reviewer's query list, as one PDF. Rule: docs/general/QUERY_TRACKER_INSTRUCTION.md.

    page 1 ...   the summary table: query, how it is solved, sheets (links), status, still needed
    then         sketches of the proposals, if any
    then         copies of the sheets that answer the queries, with numbered bubbles in the status colour and a box
                 "QUERIES ON THIS SHEET"; the box links back to the row of the table

The drawing set is never changed: the callouts are drawn on copies of its pages. One tracker per package (building).

    from drafter.query_tracker import Mark, Query, Sheet, Tracker, statuses
    t = Tracker(title="QUERIES OF 11/12/2026", project="Car park roof · Rev C", date="14/12/2026", tag="A1",
                queries=[Query(4, "Base plate", "Provide the detail.", "Drawn on S-308.", "", "S", "Detail: S-308.")],
                sheets=[Sheet("S-308", "set.pdf", 21, [Mark(4, (914, 80), (934, 50))], (424, 325, 134))],
                status=statuses(R=("REVIEWER", "information needed from the reviewer")))
    t.save("tracker A1.pdf")                                          # prints the counts; `!!` lines must be fixed

Positions are PDF points of the sheet as seen on screen, from its top left corner. Sizes are for A3 and grow with the
sheet (A1: x 2), so the tracker reads the same when it is printed on A3.
"""
import re
from collections import namedtuple
from dataclasses import dataclass, field
from pathlib import Path

import fitz

from .fonts import FONT_DIR, _UNIT

A3 = (1190.55, 841.89)
FONTS = {"R": FONT_DIR / "arial.ttf", "B": FONT_DIR / "arialbd.ttf", "H": FONT_DIR / "arialbd.ttf"}
NAVY, INK, GREY, WHITE = (0.04, 0.08, 0.27), (0.1, 0.1, 0.12), (0.42, 0.42, 0.46), (1, 1, 1)
LINK = (0.05, 0.25, 0.65)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def plain(s):
    """text read from a PDF: some fonts give the space, the hyphen and the semicolon back as look-alikes"""
    return s.translate({0xA0: " ", 0xAD: "-", 0x2010: "-", 0x2011: "-", 0x37E: ";"})


Status = namedtuple("Status", "label colour meaning")
OURS = {
    "S": Status("SOLVED", rgb("#2e7d32"), "shown or calculated on the latest drawings"),
    "A": Status("ANSWERED", rgb("#00796b"), "a question, no change to the drawings"),
    "P": Status("PROPOSED", rgb("#6a1b9a"), "solution proposed, to be agreed"),
    "H": Status("PARTLY", rgb("#b26a00"), "part of the answer follows"),
    "O": Status("TO FOLLOW", rgb("#c62828"), "comes with the next issue"),
}
PARTY_COLOURS = [rgb("#ad1457"), rgb("#1565c0"), rgb("#5d4037"), rgb("#455a64")]


def statuses(**parties):
    """the office statuses, then one per party that has to act: R=("REVIEWER", "information needed from the reviewer")"""
    assert not set(parties) & set(OURS), f"letters {sorted(OURS)} are taken"
    assert len(parties) <= len(PARTY_COLOURS), "too many parties for the colours"
    return {**OURS, **{k: Status(lab, c, what) for (k, (lab, what)), c in zip(parties.items(), PARTY_COLOURS)}}


@dataclass
class Query:
    no: int
    title: str                                                        # two or three words
    query: str                                                        # what was asked, shortened, never changed in meaning
    how: str                                                          # how it is solved, with the result
    need: str                                                         # who still has to do what; "" = nothing
    status: str
    short: str                                                        # one or two lines for the box on the sheet


@dataclass
class Mark:
    no: int
    at: object                                                        # the spot, or a list of spots
    bubble: tuple                                                     # centre of the bubble, in clear space


@dataclass
class Sheet:
    no: str
    pdf: object
    page: int                                                         # 0-based page in pdf
    marks: list
    box: tuple                                                        # x, y, width of "QUERIES ON THIS SHEET"
    extra: object = None                                              # f(page, tracker): what a proposal adds to the sheet


@dataclass
class Tracker:
    title: str
    project: str
    date: str
    tag: str
    queries: list
    sheets: list
    status: dict = field(default_factory=lambda: dict(OURS))
    intro: str = "The numbers are the callouts on the sheets that follow. Click a sheet number to open it; click the box on a sheet to come back."
    proposals: list = field(default_factory=list)                     # [(bookmark title, pdf path)]
    fonts: dict = field(default_factory=lambda: dict(FONTS))

    def __post_init__(self):
        self.fo = {k: fitz.Font(fontfile=str(f)) for k, f in self.fonts.items()}
        self.q = {q.no: q for q in self.queries}
        self.warnings = []

    # ---------------------------------------------------------------- text
    def width(self, s, f, size):
        return self.fo[f].text_length(s, size)

    def wrap(self, s, width, f, size):
        """greedy; a number keeps its unit (guide 2.4.2)"""
        words = []
        for w in s.split():
            if words and _UNIT.match(w) and words[-1][-1:].isdigit():
                words[-1] += " " + w
            else:
                words.append(w)
        out = []
        for w in words:
            if out and self.width(out[-1] + " " + w, f, size) <= width:
                out[-1] += " " + w
            else:
                out.append(w)
        return out or [""]

    def text(self, pg, x, y, s, f="R", size=8.5, col=INK, right=None):
        """font names of its own: a sheet may carry fonts under the same short names with other glyph codes"""
        if right is not None:
            x = right - self.width(s, f, size)
        pg.insert_text((x, y), s, fontname=f"qtrk{f}", fontfile=str(self.fonts[f]), fontsize=size, color=col)

    def bubble(self, pg, x, y, n, r=9.4):
        c, z = self.status[self.q[n].status].colour, r * 0.936
        pg.draw_circle((x, y), r * 1.13, color=WHITE, fill=WHITE, width=0)
        pg.draw_circle((x, y), r, color=c, fill=c, width=0.5)
        self.text(pg, x - self.width(str(n), "B", z) / 2, y + z * 0.36, str(n), "B", z, WHITE)

    def label(self, pg, x, y, st, size=7.4):
        """status label on baseline y, its right edge at x"""
        s = self.status[st]
        w = self.width(s.label, "B", size) + size * 1.1
        pg.draw_rect((x - w, y - size * 1.0, x, y + size * 0.36), color=s.colour, fill=s.colour)
        self.text(pg, x - w + size * 0.55, y, s.label, "B", size, WHITE)

    # ---------------------------------------------------------------- the table
    def table(self, doc, where):
        x0, cw = 28.0, [30, 218, 418, 150, 78, 240]
        full = sum(cw)
        pos, links = {}, []
        pg, y = None, 0.0

        def start(first):
            nonlocal pg, y
            pg = doc.new_page(width=A3[0], height=A3[1])
            self.text(pg, x0, 36, f"{self.title}: HOW EACH ONE IS SOLVED" + ("" if first else " (CONTINUED)"), "H", 15, NAVY)
            self.text(pg, 0, 36, f"{self.project} · {self.date} · {self.tag}", "R", 8, GREY, right=x0 + full)
            y = 46.0
            if first:
                for s in self.wrap(self.intro, full, "R", 8.6):
                    self.text(pg, x0, y + 10, s, "R", 8.6)
                    y += 11
                x, y = x0, y + 15
                for st, s in self.status.items():                     # legend with the count of each status
                    n = sum(q.status == st for q in self.queries)
                    if not n:
                        continue
                    t, w = f"{n}: {s.meaning}", self.width(s.label, "B", 7.4) + 8.2
                    tw = w + 5 + self.width(t, "R", 8) + 16
                    if x + tw > x0 + full:
                        x, y = x0, y + 15
                    self.label(pg, x + w, y, st)
                    self.text(pg, x + w + 5, y, t, "R", 8)
                    x += tw
                y += 10
            pg.draw_rect((x0, y, x0 + full, y + 16), color=NAVY, fill=NAVY)
            x = x0
            for h, w in zip(("NO.", "QUERY", "HOW IT IS SOLVED", "SHEETS (CLICK)", "STATUS", "STILL NEEDED"), cw):
                self.text(pg, x + 5, y + 11.2, h, "B", 7.8, WHITE)
                x += w
            y += 16

        start(True)
        for q in self.queries:
            a, b, c = (self.wrap(s, w - 11, "R", 8.6) for s, w in ((q.query, cw[1]), (q.how, cw[2]), (q.need or "–", cw[5])))
            ws = where[q.no]
            h = max(11 + 10.4 * len(a), 10.4 * len(b), 10.4 * len(c), 10.4 * -(-len(ws) // 4)) + 9
            if y + h > 818:
                start(False)
            pos[q.no] = (pg.number, y)
            col = self.status[q.status].colour
            pg.draw_rect((x0, y, x0 + full, y + h), color=(0.78, 0.78, 0.82), fill=tuple(1 - (1 - v) * 0.06 for v in col), width=0.5)
            self.bubble(pg, x0 + 15, y + 15, q.no, 9)
            x = x0 + cw[0] + 5
            self.text(pg, x, y + 13, q.title, "B", 8.8, NAVY)
            for k, s in enumerate(a):
                self.text(pg, x, y + 24 + 10.4 * k, s, "R", 8.6)
            x += cw[1]
            for k, s in enumerate(b):
                self.text(pg, x, y + 13 + 10.4 * k, s, "R", 8.6)
            x += cw[2]
            for k, no in enumerate(ws):
                xx, yy = x + 36 * (k % 4), y + 13 + 10.4 * (k // 4)
                self.text(pg, xx, yy, no, "B", 8.2, LINK)
                links.append((pg.number, fitz.Rect(xx - 2, yy - 8, xx + 33, yy + 2), no))
            x += cw[3]
            self.label(pg, x + self.width(self.status[q.status].label, "B", 7.4) + 8.2, y + 13, q.status)
            x += cw[4]
            for k, s in enumerate(c):
                self.text(pg, x, y + 13 + 10.4 * k, s, "R", 8.6)
            y += h
        return pos, links

    # ---------------------------------------------------------------- one sheet
    def callouts(self, pg, sh):
        z = max(1.0, min(pg.rect.width, pg.rect.height) / A3[1])      # A3 = 1, A1 = 2
        nos = sorted({m.no for m in sh.marks})
        x, y, w = sh.box
        rows, h = [], 21.0 * z
        for n in nos:
            t = self.wrap(self.q[n].short, w - 37 * z, "R", 8 * z)
            rows.append((n, t, h))
            h += (17 + 9.8 * len(t)) * z
        box = fitz.Rect(x, y, x + w, y + h)
        for what, r in [("the box", box)] + [(f"bubble {m.no}", fitz.Rect(m.bubble[0] - 9.4 * z, m.bubble[1] - 9.4 * z, m.bubble[0] + 9.4 * z, m.bubble[1] + 9.4 * z)) for m in sh.marks]:
            if r not in pg.rect:
                self.warnings.append(f"{sh.no}: {what} is outside the sheet")
            elif not self.clear(pg, r):
                self.warnings.append(f"{sh.no}: {what} covers the drawing")
        if sh.extra:
            sh.extra(pg, self)
        for m in sh.marks:
            c = self.status[self.q[m.no].status].colour
            for p in (m.at if isinstance(m.at, list) else [m.at]):
                pg.draw_line(m.bubble, p, color=WHITE, width=2.6 * z)
                pg.draw_line(m.bubble, p, color=c, width=1.2 * z)
                pg.draw_circle(p, 2.4 * z, color=c, fill=c, width=0.3)
        for m in sh.marks:
            self.bubble(pg, *m.bubble, m.no, 9.4 * z)
        pg.draw_rect(box, color=NAVY, fill=WHITE, width=1.0 * z)
        self.text(pg, x + 7 * z, y + 13 * z, "QUERIES ON THIS SHEET", "B", 8.2 * z, NAVY)
        back = {}
        for n, t, dy in rows:
            yy, q = y + dy + 8 * z, self.q[n]
            self.bubble(pg, x + 16 * z, yy + 3 * z, n, 8.2 * z)
            self.label(pg, x + w - 6 * z, yy, q.status, 6.6 * z)
            self.text(pg, x + 31 * z, yy, q.title, "B", 8.4 * z)
            if self.width(q.title, "B", 8.4 * z) + self.width(self.status[q.status].label, "B", 6.6 * z) + 50 * z > w:
                self.warnings.append(f"{sh.no}: the box is too narrow for the title of query {n}")
            for k, s in enumerate(t):
                self.text(pg, x + 31 * z, yy + (10.6 + 9.8 * k) * z, s, "R", 8 * z)
            back[n] = fitz.Rect(x, y + dy - 2 * z, x + w, yy + (6.6 + 9.8 * len(t)) * z)
        self.text(pg, 30 * z, pg.rect.height - 17 * z, f"QUERY CALLOUTS · {self.date} · {self.project} · click the box to go to the table", "B", 6.8 * z, NAVY)
        return back

    @staticmethod
    def clear(pg, r, share=0.01):
        """nothing but paper or one light tint under the rectangle"""
        px = pg.get_pixmap(clip=r, dpi=50, colorspace=fitz.csGRAY, alpha=False)
        v = sorted(px.samples)
        paper = v[len(v) // 2]
        return paper > 200 and sum(abs(k - paper) > 40 for k in v) <= share * len(v)

    # ---------------------------------------------------------------- the file
    def build(self):
        where = {}
        for sh in self.sheets:
            for n in sorted({m.no for m in sh.marks}):
                where.setdefault(n, []).append(sh.no)
        assert len(self.q) == len(self.queries), "a query number is used twice"
        assert len({s.no for s in self.sheets}) == len(self.sheets), "a sheet is listed twice: give it one entry with all its marks"
        assert set(where) == set(self.q), f"queries without a callout {sorted(set(self.q) - set(where))}, callouts without a query {sorted(set(where) - set(self.q))}"
        assert all(q.status in self.status for q in self.queries), "unknown status letter"
        for q in self.queries:
            if q.status not in "SA" and not q.need:
                self.warnings.append(f"query {q.no} is {self.status[q.status].label}: say what is still needed and from whom")
        doc = fitz.open()
        pos, links = self.table(doc, where)
        toc = [[1, "Summary: how each query is solved", 1]]
        for name, pdf in self.proposals:
            toc.append([1, name, len(doc) + 1])
            with fitz.open(str(pdf)) as d:
                doc.insert_pdf(d)
        toc.append([1, "Sheets with callouts", len(doc) + 1])
        src, page, boxes = {}, {}, []
        for sh in self.sheets:
            d = src.setdefault(str(sh.pdf), None) or fitz.open(str(sh.pdf))
            src[str(sh.pdf)] = d
            doc.insert_pdf(d, from_page=sh.page, to_page=sh.page, annots=False)
            pg = doc[-1]
            if pg.rotation:
                pg.remove_rotation()                                  # positions are as seen on screen
            pg.wrap_contents()                                        # leave the sheet's own graphics state behind
            if sh.no not in plain(pg.get_text()):
                self.warnings.append(f"{sh.no} is not written on page {sh.page + 1} of {Path(str(sh.pdf)).name}: wrong page?")
            boxes.append((pg.number, self.callouts(pg, sh)))
            page[sh.no] = pg.number
            toc.append([2, f"{sh.no}  (quer{'y' if len(boxes[-1][1]) == 1 else 'ies'} {', '.join(map(str, boxes[-1][1]))})", pg.number + 1])
        for p, r, no in links:
            doc[p].insert_link({"kind": fitz.LINK_GOTO, "from": r, "page": page[no], "to": fitz.Point(0, 0)})
        for p, back in boxes:
            for n, r in back.items():
                doc[p].insert_link({"kind": fitz.LINK_GOTO, "from": r, "page": pos[n][0], "to": fitz.Point(0, max(pos[n][1] - 20, 0))})
        doc.set_toc(toc)
        return doc

    def save(self, out):
        """never overwrites a print: the next one gets the next tag"""
        out = Path(out)
        if out.exists():
            raise SystemExit(f"!! {out.name} exists: use the next tag")
        doc = self.build()
        doc.save(str(out), garbage=3, deflate=True)
        for w in self.warnings:
            print("!!", w)
        n = {s.label: sum(q.status == k for q in self.queries) for k, s in self.status.items()}
        print(f"{out.name}: {len(doc)} pages, {len(self.sheets)} sheets;", ", ".join(f"{v} {k}" for k, v in n.items() if v))
        return out


def spot(page, pattern, nth=0):
    """centre of the nth text line on a page that matches: a callout set out from the sheet's own text moves with it"""
    hits = [s["bbox"] for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for s in ln["spans"] if re.search(pattern, plain(s["text"]))]
    assert len(hits) > nth, f"no text {pattern!r} on the page"
    x0, y0, x1, y1 = hits[nth]
    return (x0 + x1) / 2, (y0 + y1) / 2
