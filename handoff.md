# Handoff

Working notes for whoever picks this up next (person or model).
Updated as work goes on; newest state first.

## Where things are

* Branch for review: `claude/roadmap-review-2026-12-25` (off `main` at 0.99.10).
* Task from Kim: get as far as possible through README roadmap items with
  little supervision; Kim reviews in the evening.
* One commit per version, as the history does: code, a test, guide,
  CHANGELOG, README (roadmap + the three newest versions), manifest version.
  No pull request unless Kim asks.

## Setup

    pip install bpy ruff        # Python 3.13, bpy 5.3.1 worked here
    python tests/run_all.py     # slow on 4 cores (~110 tests)
    ruff check

The drawing and ink tests need `apt-get install libegl1 libgl1` in a bare
container.

Pictures for checking by eye: `scripts/render_views.py` (add a scene; about
half a minute each). Look at them: a model can pass its asserts and still
look wrong.

## Done

* 0.99.11: Tab Side for angled box folds (`core/boxes.py` `_angled_box`),
  test `tests/test_tabs_v9911.py`. Tubes and pyramids already had the
  choice, so that whole roadmap line is gone.
* 0.99.12: Overhang on towers' pointed roofs (`core/towers.py`
  `_tower_ledge(square=True)`), test `tests/test_eaves_v9912.py`. Cube
  towers refused: their eaves cut into the cube's walls.
* 0.99.13: Battlements on tube walls (`core/tubes.py` `_tube_crenels`, run
  after all mechanisms so towers have already raised their walls), test
  `tests/test_battlements_v9913.py`.
* 0.99.14: flap **Guide Strap and Stops** (`core/flaps.py` `_pull_stops`),
  test `tests/test_stops_v9914.py`. Not tried in real card: the ears' reach
  (3 mm), channel clearance (0.5 mm a side) and strap width (6 mm) are
  guesses worth a paper test.
* Roadmap lines removed as already done: a cylinder's lid following its
  curve; Tab Side for tubes and pyramids.
* 0.99.15: pivot **Behind the Page** (`core/pivots.py`), test
  `tests/test_behind_v9915.py`. The window's size is fixed by the disc's
  (0.7R x 0.45R); a setting for it, or its shape, would be a natural next.
* 0.99.16: Overhang on tubes' pointed roofs (`core/roofs.py` `_roof_eaves`),
  test `tests/test_eaves_v9916.py`. Note: a saved file whose pointed roof had
  an Overhang value left over from a flat roof will now show eaves.
* 0.99.17 (Kim's request): windows round the axle over a disc behind the
  page (`core/pivots.py` `_pivot_windows`), wavy disc edge, and two export
  fixes (handle's foot, specks: `export_svg.SPECK`), test
  `tests/test_windows_v9917.py`.
* 0.99.18 (Kim's request): window distances (same / stepped / each) and the
  thumb notch (`_pivot_notch`), test `tests/test_notch_v9918.py`.
* 0.99.19 (a user's request from Blender Extensions, passed on by Kim):
  Page Turn in the movement test (`build.turn_rig`: a root bone `pop_turn`,
  only when on), test `tests/test_turn_v9919.py`.
* The Birmingham book isn't in the repo (don't add it: it's in copyright).
  Kim attached a scan to this session; a later one needs it attached again.
  It's images only, and the PDF page is the printed page + 1. The Rotating
  Window is no. 104 (p. 84), the Hub no. 103.
* `docs/birmingham_plan.md`: the 58 book mechanisms still to do, by family, with a
  proposed order. Reviewed by Kim: step 1 dropped, steps 2 and 4-8 agreed, step 3
  reviewed in the doc, step 9 being checked by Kim, 10-11 not decided.
* 0.99.20 (plan step 2): quadrilaterals, `box_reach` / `_quad_box` in
  `core/boxes.py`, test `tests/test_quad_v9920.py`. Left in step 2: 69 (a
  small quadrilateral as a tube lid's support) and building 58's boat to
  check the parts suffice. Nothing stands on a quadrilateral's folds yet.
* 0.99.21 (plan step 3): the slide, kind `PULLSLIDE` (`core/pullslides.py`),
  `model.slides` and `model.marks` (outlines printed on a piece), test
  `tests/test_slide_v9921.py`. Not done: the slit near the edge, a folded
  double strip, a backing sheet. Kim should make one in card before step 4.
* 0.99.22: plan step 4 started: windows in rows and columns (no. 85), in `pullslides.py`,
  test `tests/test_slides_v9922.py`.
* 0.99.23: slide styles SLOT and KNEE (`_slot_slide`, `_knee`), test `tests/test_slot_v9923.py`.
  91 needs a picture that stands on the tongues and can fold flat when shut: not done.
* 0.99.24: slide styles EXTEND and BLINDS (`_slit_slide`: each piece in a plane tilted to
  cross the page at its slit), test `tests/test_slits_v9924.py`. Not modelled: 88's
  guide piece that leads a hidden tip into its slit; 93 is made with slits for
  every band, not the book's stuck-on panels. Left in step 4: 86 (woven through,
  a different way of guiding 84), 91 (standing picture) and 92 (woven dissolve;
  the blind pulled sideways gives a similar effect).
* 0.99.25: slide style FLIP (`_flip`), test `tests/test_flip_v9925.py`. Step 5 left: 101
  (one flap then another: needs lost motion between strip and flap) and 102
  (slides out from a mask then flips: a multi-creased linking strip). 98 gives the
  same look already.
* 0.99.26: plan step 6 started: slide style WAVE (`_wave`), test `tests/test_wave_v9926.py`.
  110 (rocking on a hub) moves the same way but is built with a hub: not done.
* 0.99.27: plan step 9: V-fold shape PYRAMID (`_pyramid_back`), test
  `tests/test_pyramid_v9927.py`.
* 0.99.28: plan step 9: Zig-zag setting `zz_lean` (`_zigzag_lean` in `core/zigzags.py`, its own
  4-unknown solve), test `tests/test_lean_v9928.py`. Noticed, not changed: the square
  zig-zag with Sits Back at the default glue angle (120) already dips about 3 mm through
  the page part way shut; glue angle 60 is the clean way to sit back.
* 0.99.29: plan step 9: V-fold settings `rev_n/rev_at/rev_l/rev_r`, new mixin `core/tiers.py`
  (a four-crease point per tier, solved as two cones meeting; no tables), test
  `tests/test_tiers_v9929.py`. Not yet: nothing can be hosted on a tier, and tiers don't
  mix with bite, drawn lines or 45° pleats. Kim hadn't commented on 32; built with 33.
* 0.99.30: plan step 9: `_cone(..., straight=True)` in `core/tubes.py` (one wall a quarter),
  test `tests/test_frustum_v9930.py`. Cones now honour Strips: 2. Step 9 is done bar 44
  (needs Kim's taken-apart prototype). Next: step 8 slots (61, 62, 63, 64).
* 0.99.31: plan step 8: BOX settings `cross`/`cross_style` (`_cross_cells` in `core/boxes.py`),
  test `tests/test_cross_v9931.py`. The slits are print outlines; nothing checks the two
  strips against each other or other mechanisms where they cross.
* 0.99.32: plan step 8: SLOT settings `slot_run`/`slot_turn` (`_slot_up` in `core/slots.py`) and
  `slot_up` (`_slot_bent`), test `tests/test_slotted_v9932.py`. 61's piece outline is a
  generic nose and tongue, not art-shaped; 64's two arms are two Slotted Pieces (no
  preset). Step 8 is done.
* 0.99.33: plan step 6: new mixin `core/links.py` (seven `slide_style`s), parts posed by
  `_planar_drivers` in `build.py` (six curves over the pull), test
  `tests/test_links_v9933.py`. Not yet: 112 (needs 91's strip first); 111 is one chain
  of three pieces, not the several-chain figure; hubs are single discs in the print;
  nothing checks the moving parts against each other or other mechanisms.
* 0.99.34: plan step 7: new mixin `core/pagestrips.py` (styles AUTOSTRIP, AUTOFLAP, BOW,
  SHUTTERS) and `_slot_saw` in `core/slots.py`, test `tests/test_auto_v9934.py`. No curved
  pull strip was needed: the strip runs straight from its glue to the slit, and the bow is
  3 mm flat bands. Not yet: 117's strip-above-the-page variant; pop-ups can't be built on
  the automatic flap; the strip isn't fit-checked; the shutter pull tabs are plain ends.
* 1.0.0 (Kim: version numbers were getting silly; continue from 1.0): fixes from Kim's
  viewport test of 0.99.34. Parts that move behind a window need a shape whose edge crosses
  the window, or nothing shows (white card on white card). `main` was pushed at 0.99.34 for
  Blender Extensions on Kim's say-so. Still asked for: the Automatic Strip and Flap as hosts
  for other mechanisms (not started).
* 1.1.0: the Automatic Flap is a gully host (`_gully[uid]["angle"]`, tabulated gully driver
  in `_t_var`), paste-ons on it and on the strip's end. Fixed: linkage and shutter styles
  weren't in `model.slides`, so a fresh rig had no Pull slider (tests had set the property
  themselves, hiding it). Kim's template brief for 70/71/72 is in the plan (step 10).
  Next: Kim "happy with your suggestions": 86, 91, 92, 101, 102, then 112, 69, 58, then the
  templates. 44 waits for Kim's prototype. `main` is at 1.0.0 (push it only when asked).
  The ink/drawing tests (v59, v81, v97) now crash this container (EGL, illegal
  instruction) with or without changes.
* 1.2.0: Slide style WOVEN (86), `_woven` in core/pagestrips.py (banded where it passes a slit).
  Next: 91, 92, 101, 102, then 112.
* 1.3.0: FLAP `flap_delay` (101): waiting flaps are `planar` (tabulated over the pull), a hook
  through a window in the main strip. Next: 102, 91, 92, then 112. Kim will test 1.2.0/1.3.0
  before `main` is updated.
* 1.3.1 (Kim tested 1.3.0): delayed flaps glued per flap so all reach Lift, 18 mm catch strip;
  flap Step never stacks; `_clear_strap` (links.py) moves strap and stops past moving parts;
  Slide renamed "Pull Tab Mechs (19 styles)"; "Two Flaps" menu entry removed (op variant kept).
  Kim: Pull Bar fully functional, Woven Slide "perfect".
* 1.4.0: core/layout.py nests by shape (raster + FFT, 2 mm cells, 4 mm gap, 4 turns unless
  upright). Force Field warns when the pulled tubes are off regular by over 15 degrees
  (Dome Curve is the cause; Kim is building one to check against card).
* Kim's card tests of 1.4.0 (1 Jan 2027, no code changed):
  - Force field, 3 rings, Dome Curve 0.15: squeezed throughout and tending shut, worse than
    the rigid model (which has no crease spring-back). To try: Spread 1.05, Dome Curve 0.05,
    fewer rings. Don't change defaults until card says what works.
  - Lily, Flower Size 59.47: petal tips creased on the card's fold when full open. The model
    does not show it (nearest petals 10 mm above the fold), so no warning added yet.
  - Print about 5 degrees skewed: the SVG's spine is exactly vertical; printer feed.
* 1.4.1: Kim's photos: a 19-tube field (Rings 2; Kim calls it "3 ring", counting the centre),
  Dome Curve 0.15, is nearly regular hexagons held flat, and rests partly shut and squeezed
  when let go (crease spring). Warning threshold raised to 30 degrees. Suggested trial: Spread
  1.03, creases flexed both ways, heavier page card. Lily petal crease: not yet pinned down.
* 1.5.0 (Kim builds in 160 gsm): the lily's four petals along the spine had their tips on the
  fold while opening, catching and pushing the bouquet past its glue points. `lily_spine`
  (default 0.75) shortens just those. Not yet confirmed in card; 0.65 if it still catches.
* 1.5.1: Kim's screenshots (frames 103 to 112): a glued petal tip swung out through the page.
  Rig bug, not the solver: free and planar bones used Euler angles, which lock at 90 degrees.
  Now quaternions (`_turn_of` in build.py). Still open: the lily solver never keeps one flower
  clear of another (only near glued walls), so petals overlap near shut.
* Kim's card (1 Jan 2027): 1.5.1 fixed the passthroughs. Re-gluing the 59.47 lily 5 mm further
  from the spine gave all the clearance needed (read as Spread about 1.58; the model is as
  happy there as at 1.5). 1.5.2: Kim chose 1.618 as the default; `lily_default.npz` re-solved for it, with a second downward
  pass in `solve_down` (the first could stick, jumping 16 mm at 50 degrees).
* Kim reviewed plan step 9 (notes in the plan). Zig-zag and Quadrilaterals
  don't offer extra cuts and creases (an earlier note here calling that a bug
  was a misreading of `ui.py`).
* Where the work stands (27 Dec): 0.99.22 to 0.99.34 cover steps 4, 5 (94), 7, 6
  (bar 112), 8 (slots) and all of step 9 bar 44 (missing: needs Kim's taken-apart
  prototype). Full suite: all pass but `test_bouquet_v997.py`, which already
  fails on main. Nothing has been tried in real card or looked at in Blender's
  viewport. Next: 86/91/92/101/102, then 112.
  Step 10 templates: agree the choices with Kim first.
* Kim reviewed step 10: templates for 70, 71, 72 (and 43), each with lots of
  adjustable choices, not fixed designs. Agree the choices with Kim first.
* Kim reviewed step 11: 78 needs flexing arms that slide inside the card; 19,
  114, 115 need settings for spiral/arm length and complexity, and a detail
  level from low-poly to animation quality.

## Found along the way (for Kim to decide)

* The **flat** tower roof's ledge (there before today) passes through itself
  at the two corners where its V-folds meet, by about its overhang, at any
  opening short of flat. Real paper would slide over/under. Left as it was:
  cutting it square would leave a notch in the ledge when open flat.
* `tests/test_bouquet_v997.py` fails on untouched `main` here ("pokes through
  the card around 0 degrees", line 129), with bpy 5.3.1 on Linux. Not looked
  into; possibly the solver's known sensitivity to Blender's rounding.

## State at the end of the day (0.99.16)

* Pushed to `claude/roadmap-review-2026-12-25`; no pull request.
* Full suite on 0.99.15: 99 of 100 pass, the bouquet one above the only
  failure. On 0.99.16: the roofs, tubes, towers and UI families and `ruff`
  re-run after it.
* Nothing has been tried in Blender's UI by hand or in real card: everything
  was checked headless (tests, renders, exported sheets, and a check that new
  parts don't pass through other paper).

## To review (suggested order)

1. Paper test: flap strap and stops (0.99.14), the pivot behind the page
   (0.99.15), the eaves (0.99.12, 0.99.16).
2. The flat ledge crossing itself, above.

## Ideas for next, from the roadmap

* Drawbridge: a door flap hinged at the bottom may already cover a simple
  one; decide what the roadmap means before building.
* Flaps lifting in turn (a delayed second flap on a slot in the strip).
* A pull strip to turn a pivot's disc.
* Arm behind a mask: a mask of its own shape.

The README's roadmap has had stale entries (Tab Side on tubes and pyramids,
the cylinder lid): check the code before starting one.
