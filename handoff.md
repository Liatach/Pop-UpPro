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

## Found along the way (for Kim to decide)

* The **flat** tower roof's ledge (there before today) passes through itself
  at the two corners where its V-folds meet, by about its overhang, at any
  opening short of flat. Real paper would slide over/under. Left as it was:
  cutting it square would leave a notch in the ledge when open flat.
* `tests/test_bouquet_v997.py` fails on untouched `main` here ("pokes through
  the card around 0 degrees", line 129), with bpy 5.3.1 on Linux. Not looked
  into; possibly the solver's known sensitivity to Blender's rounding.

## Push

`git push` was refused (403: Claude has no GitHub access to the repository).
Commits are local until Kim reconnects GitHub / installs the Claude GitHub
App; a git bundle of the branch is sent to Kim as a backup.
