# Country Puzzle and Relief Lesson Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `map_puzzle` question type (drag country shapes into their outlines) with 5 Arab-world puzzles, plus a relief lesson skill, shipped as smart_school 1.4.0.

**Architecture:** The puzzle reuses `school.question.zone` (one zone = one piece, `pos_x/pos_y` = centre of the piece box) and the `map_label` grading. A Pillow script rasterises Natural Earth into background maps and piece PNGs plus a JSON of positions; `sample_content.py` reads them.

**Tech Stack:** Odoo 20 / Owl 3, Python 3.12, Pillow.

**Spec:** `docs/superpowers/specs/2026-12-06-map-puzzle-design.md`

## Global Constraints

- Odoo 20 APIs (`ir.access`, `models.Constraint`, `BinaryBytes`, Material icons), `odoo-web-guidelines`.
- Students never receive a zone label or a URL with a zone id before answering.
- Borders: Palestine = ISR ∪ PSX named «فلسطين»; Somalia = SOM ∪ SOL; Western Sahara dashed, unnamed, not a piece; Halaib in Egypt; Comoros in an inset.
- New strings translated in `i18n/ar.po`; `test_po_is_complete` passes.
- Content in our own words, not copied from the textbook.

## Review Focus

- Two pieces with the same drop slot: the second dropped replaces the first, which goes back to the tray.
- A piece dropped outside the map goes back to the tray.
- A `map_puzzle` zone without piece image: refused by the constraint, never a broken payload.
- The payload of a puzzle contains no label-to-zone link other than the visual shape (labels on pieces, ids only on slots).
- Existing `map_label` questions unchanged (payload has no `pieces` content for them).

---

### Task 1: Puzzle generator

**Files:** Create `tools/make_arab_puzzles.py`; output `smart_school/data/puzzle/*.png` and `smart_school/data/puzzle/puzzles.json`.

**Produces:** `puzzles.json` = `{key: {"name": str, "map": "<key>.png", "pieces": [{"label": str, "file": str, "x": float, "y": float, "width": float}]}}` with x/y the box centre and width the box width, all in percent of the map. Keys: `maghreb`, `nile`, `levant`, `peninsula`, `full`.

- [ ] Rasterise per country (merged sets as above) into a mask at 3× then reduce; background = sea, non-Arab land grey, Arab countries white with dark outlines, WS dashed line; pre-placed countries (full map: BHR QAT LBN PSX KWT DJI COM) filled in colour. Pieces = coloured country with outline, cropped to its box plus 2 px padding, transparent elsewhere.
- [ ] Comoros: inset box drawn in the corner of `nile` and `full`, piece/fill drawn in the inset transform.
- [ ] Run it, look at every map and a few pieces; check every piece's box lies inside 0..100.
- [ ] Commit.

### Task 2: Model

**Files:** `models/school_question.py`, `models/school_question_zone.py`, `views/school_question_views.xml`, `tests/test_school_puzzle.py` (+ `tests/__init__.py`).

**Produces:** type `('map_puzzle', "Country Puzzle")`; zone fields `piece_image` (Binary, attachment) and `piece_width` (Float, % of map width, default 10); payload key `pieces: [{label, image (data:image/png;base64,...), width}]` shuffled, `zones: [{id, number, x, y}]`; `_check_given_answer`, `_zone_results`, formats shared with `map_label`.

- [ ] Tests first: constraint (needs image, ≥2 zones, piece image on each); right/wrong answers; payload has pieces with data URLs, no `label` in zones, no zone id in pieces; `zone_results` after submit; `map_label` payload `pieces == []`.
- [ ] Watch them fail; implement; pass; commit.

### Task 3: Student screen and teacher form

**Files:** `static/src/practice/map_puzzle.{js,xml}`, `school_practice.{js,xml,scss}`, question form view.

- [ ] `SchoolMapPuzzle` (props as `SchoolMapLabel`): pieces tray below the map; drag with pointer events or tap-tap; drop → nearest slot (same `DROP_DISTANCE` logic), placed piece drawn `left: x%; top: y%; width: w%; transform: translate(-50%,-50%)` (`/*rtl:ignore*/`); dropping on a filled slot sends the old piece back; tap a placed piece to take it back; min grab area 44px; after result, outline green/red and the right name on wrong ones.
- [ ] Teacher form: for `map_puzzle` the spot list shows `piece_image` (image widget) and `piece_width`.
- [ ] Check by hand in Chrome (school_test): solve a region puzzle right and one wrong.
- [ ] Commit.

### Task 4: Content and migration

**Files:** `sample_content.py`, `migrations/1.4.0/post-migrate.py`, `__manifest__.py` (1.4.0), tests.

**Produces:** `create_puzzle_content(env)` (skips if S.4 exists) creating S.4 «دول الوطن العربي» (4 region puzzles difficulty 1–2, full map 3) and S.5 «تضاريس الوطن العربي» (map labelling of the 11 relief places in 3 questions, terms, explained questions; each model answer passes its own ideas).

- [ ] Tests first: S.4 has 5 `map_puzzle` questions with piece images; S.5 exists with map, term and explain questions; all S.5 model answers pass; calling it twice creates nothing more.
- [ ] Implement, migration, version, pass, commit.

### Task 5: Guide, translations, release checks

- [ ] Guide: section on the puzzle and the new skills; translate new terms.
- [ ] Full suite on school_test; fresh install on a new DB with tests.
- [ ] Final self-review; backup + update school20; merge into main after the user agrees.
