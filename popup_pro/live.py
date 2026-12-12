"""Debounced rebuilds and small shared helpers."""

import json

import bpy

_pending = set()
_items_cache = []


def schedule(scene, delay=0.15):
    if scene is not None and scene.popup.is_carousel:
        from . import carousel  # size changed: every stage follows
        carousel.schedule_sync(scene)
        return
    if scene is None or not scene.popup.live or scene.popup.rig is None:
        return
    name = scene.name
    if name in _pending:
        return
    _pending.add(name)

    def run():
        # (while painting too: a change to a mechanism comes from the panel,
        # never mid-stroke, and the rebuild puts you back in Texture Paint)
        _pending.discard(name)
        sc = bpy.data.scenes.get(name)
        if sc is None:
            return None
        from . import build
        from .carousel import in_scene
        from .core import lilysolve
        lilysolve.WAIT = False  # (a bouquet's new settings: worked out in the background)
        try:
            with in_scene(sc):  # a neighbouring stage may not be the one on screen
                build.rebuild(sc)
        except Exception as ex:  # keep the UI alive; report in the panel
            sc.popup.status = f"Rebuild failed: {ex}"
        finally:
            lilysolve.WAIT = True
        if lilysolve.busy():
            _when_solved(name)
        return None

    bpy.app.timers.register(run, first_interval=delay)


def _when_solved(name):
    """Rebuild the card once the bouquet worked out in the background is ready."""
    def poll():
        from .core import lilysolve
        if lilysolve.busy():
            return 0.25
        sc = bpy.data.scenes.get(name)
        if sc is not None:
            schedule(sc, delay=0.0)
        return None
    if not bpy.app.timers.is_registered(poll):
        bpy.app.timers.register(poll, first_interval=0.25)


def meta(rig):
    if rig is None or "pop_meta" not in rig:
        return None
    try:
        return json.loads(rig["pop_meta"])
    except ValueError:
        return None


def panel_items(scene):
    """Enum items for panels of the current card (cached: Blender needs the
    strings to stay alive)."""
    global _items_cache
    m = meta(scene.popup.rig) if scene else None
    items = []
    if m:
        for i, p in enumerate(m["panels"]):
            if p["kind"] != "tab":
                items.append((p["name"], p["label"], "", i))
    if not items:
        items = [("NONE", "Build the card first", "", 0)]
    _items_cache = items
    return _items_cache
