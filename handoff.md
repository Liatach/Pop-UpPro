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

Pictures for checking by eye: `scripts/render_views.py` (add a scene; about
half a minute each). Look at them: a model can pass its asserts and still
look wrong.

## Done

* 0.99.11: Tab Side for angled box folds (`core/boxes.py` `_angled_box`),
  test `tests/test_tabs_v9911.py`. Tubes and pyramids already had the
  choice, so that whole roadmap line is gone.
