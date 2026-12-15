"""Exercise per-game automatic feedback in real, hidden Windows Tk widgets."""

from dataclasses import replace
import json
import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Uses Windows Tk widgets")


@pytest.fixture
def tab(tk_window, tmp_path, monkeypatch):
    from src.games.bridge_profiles import read_profiles
    from src.ui.dynamic_tab import DynamicTab
    from src.controller.engine import Engine
    from src.detection.hud_capture import Monitor

    engine = Engine()
    engine.set_profile("base", b"left", b"right")
    engine._pad = SimpleNamespace(report=SimpleNamespace(wButtons=0, bLeftTrigger=0, bRightTrigger=0))
    monkeypatch.setattr(Monitor, "start", lambda self: None)
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "example.exe")
    widget = DynamicTab(tk_window, engine, read_profiles(), tmp_path)
    widget.pack()
    try:
        yield widget
    finally:
        widget.stop()
        widget.destroy()


def test_controller_only_enables_without_capture_and_restores_base(tab, monkeypatch):
    from src.controller.mapping import XBOX

    monkeypatch.setattr("src.ui.dynamic_tab.Monitor", lambda *_: pytest.fail("Started screen capture"))
    tab.open_game("example.exe")
    pack = tab.pack_data
    pack.feedback = replace(pack.feedback, controller=True, bindings=(("RB", "light_all", "charge_hold"),))
    tab.enabled.set(True)
    tab.toggle()
    assert tab.load("example.exe").enabled and pack.region is None
    tab.tick("example.exe", True)
    engine = tab.engine
    assert tab.monitor is None
    assert "controller" in tab.live.get().lower()
    engine._pad.report.wButtons = XBOX["RB"]
    engine._update_melee(1)
    assert engine._triggers(1)[:2] == tab.effects["light_all"]
    engine._update_melee(1.45)
    assert engine._triggers(1.45)[:2] == tab.effects["charge_hold"]
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "other.exe")
    tab.tick("example.exe", True)
    assert engine._melee is None and engine._triggers(1.46)[:2] == (b"left", b"right")
    for _ in range(2):
        tab.tick("example.exe", True)
        assert "RB" in tab.live.get() and "charge_hold" in tab.live.get()
        assert "background" in tab.live.get()
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "example.exe")
    tab.tick("example.exe", True)
    assert engine._melee
    tab.tick("example.exe", False)
    assert engine._melee is None
    tab.tick("example.exe", True)
    tab.tick("new.exe", True)
    assert engine._melee is None
    assert "charge_hold" not in tab.live.get()
    tab.tick("example.exe", True)
    tab.enabled.set(False)
    tab.toggle()
    assert engine._melee is None and not tab.load("example.exe").enabled


def test_separate_driving_and_controller_sources_without_hud(tab, monkeypatch):
    tab.open_game("example.exe")
    pack = tab.pack_data
    pack.feedback = replace(pack.feedback, driving=True, drive_preset="driving_rough", controller=True,
                            bindings=(("X", "light_all", "investigate"),))
    tab.enabled.set(True)
    tab.toggle()
    tab.tick("example.exe", True)
    assert tab.monitor and tab.monitor.manager.detector is None
    assert tab.engine._melee and tab.engine._item is None
    tab.monitor.manager.driving.observe(.8, 1)
    tab.monitor.manager.driving.observe(.8, 1.4)
    tab.tick("example.exe", True, pedal=True)
    assert tab.engine._item == tab.effects["driving_rough"] and tab.engine._melee is None
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "desktop.exe")
    tab.tick("example.exe", True)
    assert tab.engine._item is None and not tab.monitor.manager.driving.active
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "example.exe")
    tab.tick("example.exe", True)
    assert tab.engine._melee and tab.engine._item is None


def test_removing_last_icon_does_not_disable_controller_feedback(tab):
    from PIL import Image

    tab.open_game("example.exe")
    pack = tab.pack_data
    pack.feedback = replace(pack.feedback, controller=True, bindings=(("A", "off", "charge_hold"),))
    pack.region = [0, 0, .4, .4]
    image = Image.new("L", (32, 24))
    image.paste(255, (2, 4, 20, 12))
    pack.learn("Circle", "light_all", image)
    tab.enabled.set(True)
    tab.toggle()
    tab.items.selection_set("0")
    tab.remove()
    loaded = tab.load("example.exe")
    assert loaded.enabled and loaded.region is None and loaded.can_switch
    tab.tick("example.exe", True)
    assert tab.monitor is None and tab.engine._melee


def test_controller_profile_from_game_folder_can_be_enabled_directly(tab, tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"detection": {"controller": {"enabled": True,
                            "bindings": {"A": "light_all"}}}}))
    tab.sources["example.exe"] = source
    tab.open_game("example.exe")
    assert not tab.enabled.get()
    tab.enabled.set(True)
    tab.toggle()
    tab.tick("example.exe", True)
    assert tab.monitor is None and tab.engine._melee
    assert "capture" in tab.live.get().lower()


def test_feedback_controls_configure_an_executable_from_scratch(tab, monkeypatch):
    """Use actual Tk controls to set and edit a rule, then reload after switching games."""
    tab.select_feedback(["example.exe", "second.exe"])
    panel = tab.options
    assert tab.games.get() == "example.exe" and "second.exe" in tab.games["values"]
    assert not panel.controller.get() and not panel.driving.get() and not panel.hud.get()
    assert panel.hud_check.instate(["disabled"])
    panel.controller_check.invoke()
    assert panel.controller.get() and tab.load("example.exe").feedback.controller
    assert panel.rules.get_children() and not tab.enabled.get()
    assert "no screen capture" in panel.summary.get().lower()
    editor = panel.edit_binding(0)
    editor.button.set("RB")
    editor.extra.set("LB")
    editor.press.set("investigate")
    editor.hold.set("charge_hold")
    editor.save_button.invoke()
    assert tab.load("example.exe").feedback.bindings == (("RB+LB", "investigate", "charge_hold"),)
    editor = panel.edit_binding()
    editor.button.set("LB")
    editor.extra.set("RB")
    editor.save_button.invoke()
    assert "already" in editor.error.get().lower()
    editor.button.set("A")
    editor.extra.set("None")
    editor.save_button.invoke()
    assert len(tab.load("example.exe").feedback.bindings) == 2
    panel.rules.selection_set("1")
    panel.remove_button.invoke()
    assert len(tab.load("example.exe").feedback.bindings) == 1
    tab.enabled.set(True)
    tab.toggle()
    tab.tick("example.exe", True)
    assert tab.monitor is None
    panel.driving_check.invoke()
    panel.drive_preset.set("driving_rough")
    panel.drive_combo.event_generate("<<ComboboxSelected>>")
    tab.update()
    assert "chase" in panel.summary.get().lower()
    assert tab.load("example.exe").feedback.drive_preset == "driving_rough"
    tab.tick("example.exe", True)
    assert tab.monitor is not None
    tab.open_game("second.exe")
    assert not tab.enabled.get() and not panel.controller.get() and not panel.driving.get()
    tab.open_game("example.exe")
    assert tab.enabled.get() and panel.controller.get() and panel.driving.get()
    panel.driving_check.invoke()
    assert tab.monitor is None
    panel.controller_check.invoke()
    assert not tab.enabled.get() and not tab.load("example.exe").enabled


def test_builtin_hud_can_be_paused_without_deleting_icons_or_bindings(tab, monkeypatch):
    exe = "007firstlight.exe"
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    tab.open_game(exe)
    panel = tab.options
    assert panel.driving.get() and panel.controller.get() and panel.hud.get()
    panel.hud_check.invoke()
    panel.driving_check.invoke()
    tab.enabled.set(True)
    tab.toggle()
    tab.tick(exe, True)
    assert tab.monitor is None and tab.engine._melee
    assert tab.engine._item is None
    panel.defaults_button.invoke()
    assert tab.load(exe).feedback == tab.load(exe).defaults, tab.note.get()
    tab.tick(exe, True)
    assert tab.monitor and tab.monitor.manager.detector and panel.hud.get()


def test_kept_rules_survive_edits_until_removed_and_clear_on_focus_loss(tab, monkeypatch):
    from src.controller.mapping import XBOX

    tab.open_game("example.exe")
    panel = tab.options
    panel.controller_check.invoke()
    editor = panel.edit_binding()
    editor.button.set("D-pad Left")
    editor.press.set("light_all")
    editor.hold.set("charge_hold")
    editor.keep.set(True)
    editor.save_button.invoke()
    assert panel.rules.selection() == ("1",)
    assert tab.load("example.exe").feedback.keep_after_release == ("D-pad Left",)
    editor = panel.edit_binding(1)
    assert editor.keep.get()
    editor.button.set("D-pad Right")
    editor.save_button.invoke()
    panel.block_check.invoke()
    assert tab.load("example.exe").feedback.keep_after_release == ("D-pad Right",)
    tab.enabled.set(True)
    tab.toggle()
    tab.tick("example.exe", True)
    engine = tab.engine
    engine._pad.report.wButtons = XBOX["D-pad Right"]
    engine._update_melee(1)
    engine._pad.report.wButtons = 0
    engine._update_melee(2)
    assert engine._triggers(2)[:2] == tab.effects["light_all"]
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "other.exe")
    tab.tick("example.exe", True)
    assert engine._triggers(3)[:2] == (b"left", b"right")
    assert "D-pad Right" in tab.live.get() and "light_all" in tab.live.get()
    panel.rules.selection_set("1")
    panel.remove_button.invoke()
    assert tab.load("example.exe").feedback.keep_after_release == ()


@pytest.mark.parametrize("driving", [False, True])
def test_missing_personal_icon_keeps_independent_sources_available(tab, driving, monkeypatch):
    """Broken icon data must not prevent controller actions or require a full-screen grab."""
    tab.open_game("example.exe")
    pack = tab.pack_data
    pack.feedback = replace(pack.feedback, controller=True, bindings=(("X", "light_all", "charge_hold"),),
                            driving=driving)
    pack.region = [0, 0, .1, .1]
    pack.items.append({"name": "Lost", "icon": "icons/missing.png", "preset": "off"})
    started = []
    monkeypatch.setattr("src.detection.hud_capture.Monitor.start", lambda monitor: started.append(monitor))
    tab.enabled.set(True)
    tab.toggle()
    tab.tick("example.exe", True)
    assert tab.engine._melee == (tab.effects["light_all"], tab.effects["charge_hold"])
    assert tab.engine._item is None and "HUD unavailable" in tab.live.get()
    assert len(started) == int(driving)
    if driving:
        assert tab.monitor.manager.detector is None
        tab.monitor.manager.driving.observe(.8, 1)
        tab.monitor.manager.driving.observe(.8, 1.4)
        tab.tick("example.exe", True, pedal=True)
        assert tab.engine._item == tab.effects["racing"]


def test_profile_editor_opens_per_game_settings(tab, tk_window, tmp_path):
    from src.games.bridge_profiles import read_profiles
    from src.ui.editor_tab import EditorTab

    editor = EditorTab(tk_window, tab.engine, read_profiles, str, str(tmp_path / "mine.json"),
                       lambda key: None, on_feedback=tab.select_feedback)
    try:
        editor.feedback_button.invoke()
        assert ".exe" in editor.lbl_status.cget("text")
        editor.var_exe.set("Alpha.EXE, bravo.exe")
        editor.feedback_button.invoke()
        assert tab.games.get() == "alpha.exe" and "bravo.exe" in tab.games["values"]
        assert tab.pages.select() == str(tab.options)
        tab.options.controller_check.invoke()
        assert tab.load("alpha.exe").feedback.controller
        assert not tab.load("bravo.exe").feedback.controller
        assert not (tmp_path / "mine.json").exists()
    finally:
        editor.destroy()


def test_app_stops_automatic_capture_until_a_dualsense_is_ready(tk_window, tmp_path, monkeypatch):
    """Run the desktop polling path without real settings, drivers, audio, tray or network."""
    import tkinter as tk

    from src.ui import app
    from src.controller.engine import Engine

    monkeypatch.setattr(app, "SETTINGS_DIR", str(tmp_path))
    monkeypatch.setattr(app, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(app, "USER_PROFILES", str(tmp_path / "my_profiles.json"))
    monkeypatch.setattr(app, "load_settings", lambda: {"check_updates": False, "xbox": True})
    monkeypatch.setattr(app, "autostart_enabled", lambda: False)
    monkeypatch.setattr(app.App, "start_tray", lambda self: None)
    monkeypatch.setattr("src.windows.game_watch.GameWatcher.start", lambda self: None)
    monkeypatch.setattr("src.haptics.audio_haptics.list_outputs", lambda: [])
    monkeypatch.setattr("src.ui.dynamic_tab.Monitor.start", lambda self: None)
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "example.exe")
    root = tk.Toplevel(tk_window)
    root.withdraw()
    monkeypatch.setattr(root, "after", lambda *args: None)
    engine = Engine()
    try:
        ui = app.App(root, engine, True)
        ui.editor.add_exe("example.exe")
        ui.editor.feedback_button.invoke()
        tab = ui.dynamic
        assert ui.nb.select() == str(tab) and tab.games.get() == "example.exe"
        tab.options.controller_check.invoke()
        tab.options.driving_check.invoke()
        tab.enabled.set(True)
        tab.toggle()
        ui.game = "example.exe"
        for connected, xbox, model in [(False, False, ""), (True, False, "dualsense"), (True, True, "ds4")]:
            engine._set(connected=True, xbox=True, model="dualsense")
            ui.tick()
            monitor = tab.monitor
            assert monitor and engine._melee
            engine._set(connected=connected, xbox=xbox, model=model)
            ui.tick()
            assert monitor.done.is_set() and tab.monitor is None
            assert engine._melee is None and engine._item is None
    finally:
        root.destroy()
