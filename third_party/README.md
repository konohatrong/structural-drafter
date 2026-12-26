# Third-party code

Copies of other people's repositories, kept as received. Do not edit the files here: put our own rules in `docs/`,
and update a copy only from its source.

| Folder | Source | Version | Commit | Licence |
|---|---|---|---|---|
| `idea-statica-agent-skills/` | https://github.com/idea-statica/agent-skills (`main`) | plugin `ideastatica` 1.2.0, for IDEA StatiCa service 26.1.2.3948 | `ceef36f`, copied 26/12/2026 (the latest `main` on that day) | MIT, (c) 2026 IDEA StatiCa (`LICENSE` in the folder) |

The copy is reference material: Claude Code does not load a skill from here by itself.

## Known corrections: idea-statica-agent-skills

- **Fillet weld size.** `reference/welds.md` ("Weld typology") says the GUI fillet size maps 1:1 to the API `size`.
  IDEA StatiCa's own unmerged branch `fix/weld-size-is-throat` (commit `17c7dfa`) corrects this: `size` is the
  **throat** under every design code, so send **leg / √2** (6 mm leg: 0.00424, not 0.006). A leg sent as `size` gives a
  weld 1.41 times too large, on the unsafe side.
  **What the desktop shows depends on the project:** Project settings > Design > General > *Weld size indication
  method*. The AISC project created through the API had "Throat thickness", so its weld input box shows the throat too:
  typing a 6 mm leg there makes the same mistake. The fix's text ("american shows the leg") did not hold for it.
  Check this setting before reading or typing a weld size.
  **Tested here on service 26.1.2.3948, 26/12/2026** (W8X31 on W14X145, A992, E70xx, AISC 360-16 LRFD, 300 kN
  tension, double fillets):

  | `size` sent | Throat read back | Leg read back | Weld utilisation |
  |---|---|---|---|
  | 6.00 mm | 6.00 mm | 8.49 mm | 43.8 % |
  | 4.243 mm (6 / √2) | 4.243 mm | 6.00 mm | 59.9 % |

  The desktop program, recalculated on both files, gives the same utilisations. The PDF report prints the same throat
  and leg, and a hand check to AISC 360-16 Eq. J2-5 on the throat gives the program's weld capacity. In an `ecen` project `size` is the throat too, and the report shows only the throat.
  `canada`, `australia` and `rus` were not tested. On every job read `legSize` back from the raw results.

## Practice notes: AISC joints through the API

Found on service 26.1.2.3948 on 26/12/2026, on bolted beam-to-post joints. The skill does not say them, or not together.

- **Metric bolts and Q355B in an AISC project.** The `american` library has JIS H sections by name (`H300x150x6.5x9`), but
  only inch bolts and US steels. Export a small seed project that uses each material, bolt size and weld once, edit the
  values in the XML (`fy`, `fu`, bolt diameter, hole, areas, head and nut), import it with `import-iom-file`, delete the
  seed connection and build the joint in that project.
- **Sloping beams.** Model the real angle, with the end plate vertical. Cut with a work plane `relatedTo: "joint"` and
  `direction: "parallel"`: with `"perpendicular"` the beam is cut square to its own axis and the lower flange misses the
  plate, so its weld is not built. Resolve the horizontal and vertical frame forces to the beam axis.
- **A bolted stiffener under a beam** is a normal member with no load at its free end. An added member
  (`stiffening-member`) cannot be welded wall by wall.
- **Compression goes through the fillet welds.** The program does not let a flange bear on the end plate: a compression
  flange weld sized for tension only can fail.
- **Pretensioned bolts** stay near 0.98 - 1.00 of slip at the ends of a long group, whatever their number. Compare the sum
  of the bolt shears with the sum of the slip resistances as well.
- **"Not OK" at a low utilisation** can be a detailing rule: read `detailingChecksWeld`. The minimum fillet follows the inch
  table (6.35 mm); AISC 360-16 Table J2.4M asks 5 mm for a thinner part over 6 to 13 mm.
- `fexx: 0.0` in the list of welding materials is only the listing. The raw results carry the real value: check it there.
- `IdeaStatiCa.ConnectionRestApi.exe --version` starts the service; it prints no version.
- Show models in one window that is refreshed (`scripts/live_view.py`), not in a new window for each file.
