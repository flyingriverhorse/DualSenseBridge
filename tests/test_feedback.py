"""Check per-game feedback independently of physical controllers and game windows."""

from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from src.games.bridge_profiles import game_folders, read_profiles
from src.games.feedback import Feedback
from src.detection.dynamic import Pack
from src.controller.engine import Engine
from src.controller.mapping import XBOX


def game(tmp_path, detection):
    """Load a portable, HUD-free game with a separate personal settings folder."""
    source = tmp_path / "profile.json"
    source.write_text(json.dumps({"preset": "light_all", "detection": detection}))
    return Pack(tmp_path / "local", "example.exe", source)


def test_no_hud_profile_is_opt_in_and_keeps_local_overrides(tmp_path):
    pack = game(tmp_path, {
        "controller": {"enabled": True, "bindings": {"X": "melee_hits", "X_hold": "melee_swing"}},
        "driving": {"enabled": True, "preset": "racing"},
        "hud": {"enabled": False},
    })
    assert not pack.enabled and pack.hud is None and pack.region is None
    assert pack.can_switch and not pack.uses_icons and pack.needs_capture
    assert pack.feedback.controller and pack.feedback.driving
    pack.feedback = replace(pack.feedback, driving=False, bindings=(("RB", "light_all", "charge_hold"),))
    pack.enabled = True
    pack.save()
    restored = Pack(tmp_path / "local", "Example.exe", tmp_path / "profile.json")
    assert restored.enabled and restored.can_switch and not restored.needs_capture
    assert restored.feedback == pack.feedback
    assert not Pack(tmp_path / "local", "other.exe").can_switch
    assert json.loads((tmp_path / "profile.json").read_text())["detection"]["driving"]["enabled"]
    assert not (pack.folder / "icons").exists()


def test_legacy_and_current_profiles_offer_the_same_independent_sources(tmp_path):
    """Keep local installations using the older nested settings fully functional."""
    source = game_folders()["007_first_light"]
    current = json.loads(source.read_text(encoding="utf-8"))
    assert "driving" not in current["hud"] and "melee" not in current["hud"]
    old = {"hud": {**current["hud"], "melee": ["melee_hits", "melee_swing"], "driving": "racing"}}
    legacy = tmp_path / "legacy.json"
    legacy.write_text(json.dumps(old))
    expected = Pack(tmp_path, "007firstlight.exe", source)
    assert not expected.feedback.controller
    assert not expected.feedback.drive_requires_pedal
    assert Pack(tmp_path, "old.exe", legacy).feedback == replace(
        expected.feedback, controller=True, drive_requires_pedal=True, drive_model="",
        drive_enter=Feedback.drive_enter, drive_keep=Feedback.drive_keep)
    no_icons = game(tmp_path, current["detection"])
    assert no_icons.feedback.bindings and no_icons.feedback.driving
    assert not no_icons.uses_icons and no_icons.can_switch and not no_icons.enabled


def test_defaults_and_personal_region_survive_hud_opt_out(tmp_path):
    source = game_folders()["007_first_light"]
    original = Pack(tmp_path, "007firstlight.exe", source)
    assert original.uses_icons and not original.feedback.controller and original.feedback.driving
    assert original.feedback.bindings == (("X", "melee_hits", "melee_swing"),)
    assert original.feedback.block_lt
    original.feedback = replace(original.feedback, hud=False, driving=False, controller=True)
    original.enabled = True
    original.save()
    loaded = Pack(tmp_path, original.exe, source)
    assert loaded.can_switch and not loaded.needs_capture and not loaded.uses_icons
    assert loaded.hud == original.hud and loaded.region == original.region
    loaded.feedback = loaded.defaults
    loaded.save()
    assert Pack(tmp_path, original.exe, source).uses_icons


def test_old_local_settings_inherit_new_sources_without_forcing_capture(tmp_path):
    old = Pack(tmp_path / "local", "example.exe")
    old.path.parent.mkdir(parents=True)
    old.path.write_text('{"detection":{"enabled":true,"region":null},"items":[]}')
    pack = game(tmp_path, {"controller": {"enabled": True, "bindings": {"A": "light_all"}}})
    assert pack.feedback.bindings == (("A", "light_all", "light_all"),)
    assert pack.can_switch and not pack.needs_capture
    pack.save()
    assert "controller" not in json.loads(pack.path.read_text())["detection"]


@pytest.mark.parametrize("locked", [2, 20])
def test_atomic_profile_save_handles_a_transient_windows_file_lock(tmp_path, monkeypatch, locked):
    """Keep the original file safe even when the OS briefly holds it open."""
    from pathlib import Path

    pack = game(tmp_path, {"controller": {"enabled": True, "bindings": {"A": "light_all"}}})
    pack.save()
    previous = pack.path.read_bytes()
    pack.enabled = True
    real_replace = Path.replace
    attempts = []

    def replace_locked(temp, path):
        attempts.append(path)
        if len(attempts) <= locked:
            raise PermissionError("Temporary sharing violation")
        return real_replace(temp, path)

    monkeypatch.setattr(Path, "replace", replace_locked)
    if locked == 2:
        pack.save()
        assert len(attempts) == 3 and json.loads(pack.path.read_text())["detection"]["enabled"]
    else:
        with pytest.raises(PermissionError):
            pack.save()
        assert pack.path.read_bytes() == previous
    assert not list(pack.folder.glob("*.tmp"))


def test_direct_item_slots_keep_their_preset_after_release_and_yield_to_other_sources(tmp_path):
    """Direct item selection should work with no screen and no extra key during play."""
    pack = game(tmp_path, {"controller": {
        "enabled": True, "block_lt": True,
        "bindings": {"D-pad Left": "one", "D-pad Right": "two", "D-pad Right_hold": "three", "X": "tap"},
        "keep_after_release": ["D-pad Left", "D-pad Right"],
    }})
    assert not pack.needs_capture
    effects = {k: (b"left", k.encode()) for k in ("one", "two", "three", "tap")}
    engine = Engine()
    report = SimpleNamespace(wButtons=0, bLeftTrigger=0, bRightTrigger=0)
    engine._pad = SimpleNamespace(report=report)
    engine.set_profile("base", b"left", b"base")
    actions = pack.feedback.actions(effects)
    engine.set_actions(actions)

    def button(now, key=None):
        report.wButtons = XBOX[key] if key else 0
        engine._update_melee(now)
        return engine._triggers(now)[1]

    assert button(1, "D-pad Left") == b"one"
    assert button(2) == b"one"
    assert button(3, "X") == b"tap"
    assert button(4) == b"one"
    assert button(5, "D-pad Right") == b"two"
    assert button(5.5, "D-pad Right") == b"three"
    engine.set_actions(actions)
    report.bLeftTrigger = 180
    assert button(6) == b"three"
    report.bLeftTrigger = 0
    engine.set_item((b"left", b"idle"), idle=True)
    assert button(7) == b"three"
    engine.set_item((b"left", b"detected"))
    assert button(8) == b"detected"
    engine.set_item(None)
    assert button(9) == b"base"
    assert button(10, "D-pad Left") == b"one"
    assert button(11) == b"one"
    engine.set_actions(())
    engine.set_actions(actions)
    assert button(12) == b"base"


@pytest.mark.parametrize("remaining", ["LB", "X"])
def test_releasing_a_pair_one_button_at_a_time_keeps_the_selected_slot(tmp_path, remaining):
    """Releasing the modifier a frame earlier must not count as a second selection."""
    pack = game(tmp_path, {"controller": {
        "enabled": True, "bindings": {"LB": "one", "X": "one", "LB+X": "two"},
        "keep_after_release": ["LB", "X", "LB+X"],
    }})
    engine = Engine()
    report = SimpleNamespace(wButtons=XBOX["X"] | XBOX["LB"], bLeftTrigger=0)
    engine._pad = SimpleNamespace(report=report)
    engine.set_actions(pack.feedback.actions({"one": (b"", b"one"), "two": (b"", b"two")}))
    engine._update_melee(1)
    report.wButtons = XBOX[remaining]
    engine._update_melee(1.02)
    report.wButtons = 0
    engine._update_melee(1.04)
    assert engine._triggers(2)[1] == b"two"
    report.wButtons = XBOX[remaining]
    engine._update_melee(3)
    assert engine._triggers(3)[1] == b"one"


@pytest.mark.parametrize("invalid", [
    {"hud": {"enabled": "false"}},
    {"driving": {"enabled": 1}},
    {"driving": {"enabled": True, "preset": []}},
    {"controller": []},
    {"controller": {"enabled": True, "bindings": {}}},
    {"controller": {"bindings": {"Bad": "off"}}},
    {"controller": {"bindings": {"X_hold": "off"}}},
    {"controller": {"bindings": {"X+X": "off"}}},
    {"controller": {"bindings": {"X+Y": "off", "Y+X": "racing"}}},
    {"controller": {"bindings": {"X": None}}},
    {"controller": {"bindings": {"X": "off"}, "keep_after_release": "X"}},
    {"controller": {"bindings": {"X": "off"}, "keep_after_release": ["X", "X"]}},
    {"controller": {"bindings": {"X": "off"}, "keep_after_release": ["Y"]}},
])
def test_invalid_feedback_never_enables_capture(tmp_path, invalid):
    with pytest.raises(ValueError):
        game(tmp_path, invalid)


def test_check_unknown_preset_before_starting_a_source(tmp_path):
    pack = game(tmp_path, {"controller": {"enabled": True, "bindings": {"X": "missing"}}})
    with pytest.raises(ValueError, match="missing"):
        pack.feedback.validate_presets(read_profiles()["_presets"])


def test_mapped_buttons_and_combinations_do_not_change_game_input(tmp_path):
    pack = game(tmp_path, {"controller": {"enabled": True, "bindings": {
        "X": "tap", "X_hold": "hold", "LB+X": "combo", "LT+RB": "trigger", "RT": "right"
    }}})
    effects = {key: (b"left", key.encode()) for key in ("tap", "hold", "combo", "trigger", "right")}
    engine = Engine()
    report = SimpleNamespace(wButtons=XBOX["X"], bLeftTrigger=0, bRightTrigger=0)
    engine._pad = SimpleNamespace(report=report)
    engine.set_item((b"base", b"normal"))
    actions = pack.feedback.actions(effects)
    engine.set_actions(actions)
    assert engine._update_melee(1) == (110, 75)
    assert engine._triggers(1)[1] == b"tap"
    engine.set_actions(actions)
    engine._update_melee(1.40)
    assert engine._triggers(1.40)[1] == b"hold"
    report.wButtons |= XBOX["LB"]
    engine._update_melee(1.42)
    assert engine._triggers(1.42)[1] == b"combo"
    assert report.wButtons == XBOX["LB"] | XBOX["X"]
    report.wButtons = XBOX["RB"]
    report.bLeftTrigger = 150
    engine._update_melee(1.50)
    assert engine._triggers(1.50)[1] == b"trigger"
    report.wButtons = 0
    report.bLeftTrigger = 0
    report.bRightTrigger = 90
    engine._update_melee(1.55)
    assert engine._triggers(1.55)[1] == b"right"
    engine.set_actions(())
    assert engine._triggers(1.56)[1] == b"normal"
    engine.set_actions(actions)
    assert engine._triggers(1.57)[1] == b"normal"
    report.bRightTrigger = 0
    assert engine._update_melee(1.59) == (0, 0)
    engine.set_xbox(False)
    assert engine._melee is None
