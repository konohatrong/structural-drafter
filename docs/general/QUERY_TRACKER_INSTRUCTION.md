# Query tracker with callouts: answering a reviewer's list on the drawings

How the office answers a list of queries or comments from a reviewer, a client or a contractor: **one PDF with a table
of every query and, behind it, the sheets that answer them, each answer marked by a numbered bubble in the colour of
its status.** The reader sees what was asked, how it is solved and where to look, without searching the set.

User, 2026-12-14: "make also another pack with callout following query list then add summary table for each query and
how we solve"; "make separate package for small and big building also add query tracker and tracker callout each
separated package"; and on the result: "I love how we create tracker in drawing".

Built by `drafter/query_tracker.py`. The rules are for any structure and any drawing format (our own sets, or sheets in
the client's title block).

![Example: the table and one sheet with callouts](img/query_tracker_example.png)

*The example is made up (`tests/test_query_tracker.py`, `example()`).*

## QT1. What the tracker is, and what it is not

- **An overlay on copies of the sheets.** The drawing set is never changed and stays clean for use; the tracker says on
  every sheet that it is the callout copy.
- **It shows the latest print.** Build it again after every new print of the set. An answer that names a sheet, a size
  or a ratio which is no longer on the drawings is worse than no answer.
- **It is for the reader outside the office.** No internal notes, no reasoning between the engineer and the drafter, no
  open engineering decision shown as if it were agreed (QT7).
- It is not the revision record: the revision rows and the list of changes stay in the set.

## QT2. Contents, in this order

1. **The table**: every query of the list, in the reviewer's numbering, none left out.
2. **Sketches of the proposals**, if a query is answered by a proposal that has to be agreed: one page, the options
   side by side with the result of each, the proposed one marked.
3. **The sheets with callouts**, in the order of the set. Only the sheets that answer a query.

PDF bookmarks: the table, the proposals, then every sheet with its query numbers.

## QT3. The table

A3 landscape, title "QUERIES OF <date of the list>: HOW EACH ONE IS SOLVED", the project, revision, date and tag at the
right. Columns:

| Column | Holds |
|---|---|
| NO. | Bubble with the reviewer's number, in the status colour |
| QUERY | A title of two or three words in bold, then the query in short. Shorten it, never change what was asked |
| HOW IT IS SOLVED | **The answer first** ("Yes.", "You are right:", "No slope:"), then the result with its number and unit, then the sheet. Three lines at most |
| SHEETS (CLICK) | Every sheet with a callout for this query; each number is a link to that page |
| STATUS | The label of QT4 |
| STILL NEEDED | Who has to do what: "Reviewer: confirm the design rainfall, 200 mm/h." A dash when nothing is left |

Above the table: one line that says how to use the file, then the legend with **the count of each status**, so that the
state of the whole list is read in one look. Each row has a light tint of its status colour.

Plain words, short sentences. A ratio is written with its meaning at least once ("0.65 of the strength used"); no name
of a program or of an internal model.

## QT4. Status

Our own statuses are fixed. A party that has to act gets a status with **its own name**, so each reader finds the rows
that wait for them.

| Label | Colour | Use when |
|---|---|---|
| SOLVED | green `#2e7d32` | It is shown or calculated on the latest drawings |
| ANSWERED | teal `#00796b` | It was a question; the drawings do not change |
| PROPOSED | violet `#6a1b9a` | We propose a solution; it is not drawn until it is agreed |
| PARTLY | ochre `#b26a00` | Part of the answer is there; the rest is named under STILL NEEDED |
| TO FOLLOW | red `#c62828` | Ours to do, in the next issue |
| *name of the party* | magenta `#ad1457`, blue `#1565c0`, ... | They confirm or send something before we can go on |

- SOLVED means solved **on the sheet**. A design that is done but not yet drawn is PARTLY or TO FOLLOW.
- A solved query may still have a need (a soil report, a confirmation); it is written under STILL NEEDED.
- A colour is never the only sign: the label is always written beside it.

## QT5. The callouts on a sheet

| Part | Form (A3; an A1 sheet takes twice the size) |
|---|---|
| Bubble | Filled circle Ø 6.6 mm in the status colour, the query number in white bold, a thin white ring around it |
| Leader | Straight, 0.4 mm in the status colour on a 0.9 mm white line, so it can be seen over linework; a dot Ø 1.7 mm on the spot |
| Box | "QUERIES ON THIS SHEET", white, navy frame; per query the bubble, the title in bold, one or two lines, the status label at the right |
| Foot line | "QUERY CALLOUTS", the date and the set, bottom left |

- **The dot is on the thing itself**: the bolt row, the plate, the cell of the table. Not beside it, not on its title.
- **The bubble stands in clear space**, near the spot, with a short leader that crosses no text and no other leader.
  Two spots for one query: one bubble with two leaders when they are close, otherwise the bubble twice.
- **The box stands in clear space**, at the same place on similar sheets if it can, and covers nothing of the drawing.
- The box gives the answer **for this sheet**; it does not repeat the whole row of the table.
- **The callouts must not look like the drawing.** Status colours and filled bubbles are used for the tracker only; the
  detail callouts, grid bubbles and item numbers of the set keep their own form (guide §9.7).
- A proposal may be sketched on the copy in green dashed lines with its own label ("PROPOSED ..."). It never appears on
  the sheet of the set before it is agreed.

## QT6. Links

- A sheet number in the table opens the sheet; a row of the box on the sheet goes back to the row of the table.
- Every link is checked: the page behind it carries that sheet number. The page order changes with every new sheet.

## QT7. Packages

- **One tracker per package.** A project with two buildings gets two packages, each with its own drawing pack and its
  own tracker: only its queries, its numbers and its sheets.
- A query that belongs to the other building is left out, and the line above the table says where it is answered. The
  reviewer's numbering is kept, also when numbers are missing.
- Folder in `07 Review`: `YYYYMMDD - <building> package <tag>\` with `1 - <drawing pack>.pdf` and
  `2 - <building> query tracker and callouts <rev> <tag>.pdf`. The pack in the folder is a copy, byte for byte.
- A print is never overwritten: the next one gets the next tag (A1, A2 ...).
- **Before it is sent**, the engineer has approved every row marked SOLVED and PROPOSED. List the rows that are not
  approved yet in the report to the engineer; never write that in the tracker. Sending is the engineer's decision.

## QT8. Make it

```python
from drafter.query_tracker import Mark, Query, Sheet, Tracker, spot, statuses

t = Tracker(title="QUERIES OF 11/12/2026", project="Car park roof · Rev C", date="14/12/2026", tag="A1",
            queries=[Query(4, "Base plate", "Provide the base plate detail.",
                           "Designed and drawn on S-308: one plate for all posts, eight M30 rods.", "", "S",
                           "Base plate and rods: this sheet.")],
            sheets=[Sheet("S-308", "set.pdf", 21, [Mark(4, (914, 80), (934, 50))], (424, 325, 134))],
            status=statuses(R=("REVIEWER", "information needed from the reviewer")))
t.save("20261214 - query tracker and callouts Rev C A1.pdf")
```

- `Mark(no, spot, bubble)`, `Sheet(..., box=(x, y, width))`: points from the top left corner of the sheet **as seen on
  screen**. `spot(page, "pattern")` finds a text on the sheet, so a callout follows it when the sheet is edited.
- `Sheet(extra=f)`: `f(page, tracker)` draws a proposal on the copy. `Tracker(proposals=[(title, pdf)])`: pages after
  the table. `Tracker(fonts=...)`: the fonts of the set, default Arial.
- Text read back from a PDF may hold look-alike characters (no-break space, soft hyphen, Greek question mark), so a
  search for "S-308" finds nothing: pass it through `plain()` first. `spot()` does.
- Take the page of a sheet from the bookmarks of the set, not from a typed number.
- The texts of the queries live in the project's script (`04 Code\drawings`), never in this repository.

The build **stops** when a query has no callout, a callout has no query, or the file exists. It prints `!!` when:
- a bubble or a box covers the drawing, or leaves the sheet;
- the sheet number is not written on the page (wrong page);
- a query that is not SOLVED or ANSWERED does not say what is still needed;
- the box is too narrow for a title.

Fix each one; then look at every page, because the checks do not see a leader that crosses a text.

## QT9. Checklist

- [ ] Every query of the list has a row, with the reviewer's number.
- [ ] The answers agree with the **latest** print: sheets, sizes, ratios.
- [ ] SOLVED only where the sheet shows it; every other row says who does what next.
- [ ] No `!!`; no leader over text; every dot on the thing it is about.
- [ ] All links open the right page, both ways.
- [ ] One tracker per package; nothing of the other building in it.
- [ ] No internal notes; rows waiting for the engineer's approval reported separately.
