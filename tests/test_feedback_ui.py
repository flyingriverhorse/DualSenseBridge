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


def test_rdr2_menu_choices_do_not_replace_the_initial_game(tab, tk_window):
    """Exercise the actual game and suggestion dropdowns without opening either game."""
    assert tab.games.get() == "007firstlight.exe"
    assert "rdr2.exe" in tab.games["values"]
    tab.games.set("rdr2.exe")
    tab.games.event_generate("<<ComboboxSelected>>")
    tk_window.update()
    assert "Camera" in tab.names["values"]
    assert "Service Pistol" not in tab.names["values"]
    tab.names.set("Camera")
    tab.names.event_generate("<<ComboboxSelected>>")
    tk_window.update()
    assert tab.preset.get() == "investigate"
    assert not tab.enabled.get() and not tab.pack_data.path.exists()
    tab.open_game("007firstlight.exe")
    assert "Camera" not in tab.names["values"]
    assert "Service Pistol" in tab.names["values"]


def test_new_game_profile_drives_both_triggers_without_game_code(tab, monkeypatch):
    from test_profile_wheel import EXAMPLE
    from PIL import Image

    source = EXAMPLE / "profile.json"
    monkeypatch.setattr("src.ui.dynamic_tab.game_folders", lambda: {"demo": source})
    assert tab.refresh_games({"demo": json.loads(source.read_text())}) == []
    exe = "sample_wheel.exe"
    assert exe in tab.games["values"]
    tab.open_game(exe)
    assert not tab.enabled.get() and tab.options.wheel_icons.get()
    assert "colored" in tab.options.wheel_hint.cget("text")
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    tab.switch.invoke()
    tab.tick(exe, True)
    previous = None
    for j, sample in enumerate(tab.pack_data.feedback.radial.samples):
        opened = tab.pack_data.visual(sample.image)
        closed = Image.new("RGB", opened.size)
        frames = iter([opened, opened, closed, closed])
        monkeypatch.setattr("src.detection.hud_capture.grab_game", lambda *a, **k: next(frames))
        for i in range(4):
            tab.monitor.sample(None, (j * 4 + i) * .08)
            tab.tick(exe, True)
            assert tab.engine._item == (previous if i < 3 else tab.effects[sample.preset])
        previous = tab.effects[sample.preset]


def test_shortcuts_apply_both_triggers_without_opening_a_wheel(tab, monkeypatch):
    from test_shortcuts import overlay
    from PIL import Image

    exe = "re9.exe"
    tab.open_game(exe)
    assert tab.options.shortcuts.get() and not tab.options.radial.get()
    assert tab.options.shortcuts_check.grid_info()
    assert not tab.options.radial_check.grid_info()
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    if not tab.enabled.get():
        tab.switch.invoke()
    tab.tick(exe, True)
    frames = iter([overlay(tab.pack_data, "shotgun")] * 2 +
                  [overlay(tab.pack_data, "gal", slot=2)] * 2 + [Image.new("RGB", (768, 432))])
    def capture(screen, exe, region, **kwargs):
        if tuple(region) == tab.pack_data.feedback.shortcuts.region:
            return next(frames)
        return Image.new("RGB", (248, 200))

    monkeypatch.setattr("src.detection.hud_capture.grab_game", capture)
    for i, preset in enumerate([None, "gun_heavy", "gun_heavy", "gun_auto", "gun_auto"]):
        tab.monitor.sample(None, i * .08)
        tab.tick(exe, True)
        assert tab.engine._item == (tab.effects[preset] if preset else None)
    assert "Gal" in tab.live.get()
    tab.options.shortcuts_check.invoke()
    assert tab.enabled.get() and not tab.options.shortcuts.get()
    tab.options.hud_check.invoke()
    assert not tab.enabled.get() and not tab.monitor
    tab.open_game("rdr2.exe")
    assert not tab.options.shortcuts_check.grid_info()
    assert tab.options.radial_check.grid_info()


def test_rdr2_last_position_after_focus_loss(tab, monkeypatch):
    """Replay the profile without a game, screen access or a connected controller."""
    from pathlib import Path
    from PIL import Image

    images = Path(__file__).resolve().parents[1] / "training/red_dead_redemption_2/screenshots"
    tab.open_game("rdr2.exe")
    assert tab.switch.cget("text") == tab.SWITCH_LABEL
    assert tab.options.wheel_icons.get()
    tab.options.icon_switch.invoke()
    assert not tab.load("rdr2.exe").feedback.radial.icons
    assert "wheel position" in tab.switch.cget("text").lower()
    assert "red" in tab.options.wheel_hint.cget("text").lower()
    left = images / "rmenu04-001.jpg"
    assert not tab.enabled.get() and not tab.monitor
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "rdr2.exe")
    tab.switch.invoke()
    tab.tick("rdr2.exe", True)
    assert tab.monitor is not None
    with Image.open(left) as image:
        opened = image.crop((105, 0, 375, 270))
    closed = Image.new("RGB", opened.size)
    frames = iter([opened, opened, closed, closed])
    monkeypatch.setattr("src.detection.hud_capture.grab_game", lambda *args, **kwargs: next(frames))
    for i in range(4):
        tab.monitor.sample(None, i * .08)
        tab.tick("rdr2.exe", True)
        assert tab.engine._item is None
    assert "Last wheel position: left" in tab.live.get()
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "settings.exe")
    tab.tick("rdr2.exe", True)
    assert "Last wheel position: left" in tab.live.get()
    assert tab.monitor.manager.output().wheel_selection is None
    tab.options.radial_check.invoke()
    assert not tab.enabled.get() and not tab.monitor


@pytest.mark.parametrize("bluetooth,offset", [(False, 1), (True, 3)])
def test_rdr2_pistol_reaches_dualsense_report_after_closure(tab, monkeypatch, bluetooth, offset):
    from test_wheel_marker import square
    from src.controller.output import OFF_LEFT_TRIGGER, OFF_RIGHT_TRIGGER, TRIGGER_LEN

    written = []
    tab.engine._device = SimpleNamespace(write=written.append)
    tab.engine.set_profile("off", *tab.effects["off"])
    tab.open_game("rdr2.exe")
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "rdr2.exe")
    tab.switch.invoke()
    tab.tick("rdr2.exe", True)
    opened, closed = square("wheel-i001.jpg"), square("ppr003-005.jpg")
    for i, frame in enumerate((opened, opened, closed, closed)):
        monkeypatch.setattr("src.detection.hud_capture.grab_game", lambda *a, **k: frame)
        tab.monitor.sample(None, i * .08)
        tab.tick("rdr2.exe", True)
        tab.engine._send_output(bluetooth)
        assert len(written) == (1 if i < 3 else 2)
        effects = tuple(written[-1][offset + pos:offset + pos + TRIGGER_LEN]
                        for pos in (OFF_LEFT_TRIGGER, OFF_RIGHT_TRIGGER))
        assert effects == tab.effects["off" if i < 3 else "gun_semi"]
    assert "gun_semi" in tab.live.get()


def test_rdr2_final_icon_switches_both_trigger_effects_after_closure(tab, monkeypatch):
    from test_wheel_marker import square

    tab.open_game("rdr2.exe")
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "rdr2.exe")
    tab.switch.invoke()
    tab.tick("rdr2.exe", True)
    closed = square("ppr003-005.jpg")
    previous = None
    for name, preset in [("wheel-l036.jpg", "gun_old"), ("wheel-m105.jpg", "bow"),
                         ("rmenu04-001.jpg", "gun_heavy")]:
        # All three are in the same sector. The physical output must follow the graphic.
        opened = square(name)
        for i, frame in enumerate((opened, opened, closed, closed, closed)):
            monkeypatch.setattr("src.detection.hud_capture.grab_game", lambda *a, **k: frame)
            tab.monitor.sample(None, i * .08)
            tab.tick("rdr2.exe", True)
            assert tab.engine._item == (previous if i < 3 else tab.effects[preset])
        assert preset in tab.live.get()
        assert "Last wheel position: left" in tab.live.get()
        assert tab.engine._item != previous
        previous = tab.engine._item
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "settings.exe")
    tab.tick("rdr2.exe", True)
    assert tab.engine._item is None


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


def test_007_chase_keeps_racing_through_weaker_car_views(tab, monkeypatch):
    """Replay the 007 profile with HUD and the optional X rule both enabled."""
    from pathlib import Path
    from PIL import Image
    from src.detection.dynamic import bounds

    exe = "007firstlight.exe"
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    tab.open_game(exe)
    tab.options.controller_check.invoke()
    tab.switch.invoke()
    tab.tick(exe, True)
    root = Path(__file__).resolve().parents[1] / "training/007_first_light/hud/screenshots"

    def replay(screen, target, region=None, *, center=False):
        assert target == exe
        w, h = frame.size
        if center:
            assert region is None
            x = (w - h) // 2
            return frame.crop((x, 0, x + h, h))
        x, y, width, height = bounds((0, 0, w, h), region)
        return frame.crop((x, y, x + width, y + height))

    monkeypatch.setattr("src.detection.hud_capture.grab_game", replay)
    # The 007 classifier scores qd10-069 between its hold and entry thresholds.
    for now, name, driving in [
        (0, "qd10-069", False), (.4, "qd10-069", False),
        (.8, "rk10-020", False), (1.2, "qd10-068", True),
        (1.8, "qd10-069", True), (2.4, "qd10-069", True),
        (3.0, "qd10-080", True), (3.6, "qd10-080", False),
    ]:
        with Image.open(root / f"{name}.jpg") as source:
            frame = source.convert("RGB")
        tab.monitor.sample(None, now)
        tab.tick(exe, True)
        assert (tab.engine._item == tab.effects["racing"]) == driving, (now, tab.live.get())
        assert (tab.engine._melee is None) == driving


def test_builtin_hud_can_be_paused_without_deleting_icons_or_bindings(tab, monkeypatch):
    exe = "007firstlight.exe"
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    tab.open_game(exe)
    panel = tab.options
    assert panel.driving.get() and not panel.controller.get() and panel.hud.get()
    panel.controller_check.invoke()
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


def test_visual_options_are_primary_and_controller_rules_are_optional(tab):
    tab.open_game("example.exe")
    panel = tab.options
    assert tab.pages.select() == str(panel)
    assert tab.pages.tab(panel.buttons, "text") == "Button rules"
    assert not panel.radial_check.grid_info() and not panel.equipment_check.grid_info()
    assert not panel.controller.get() and not panel.driving.get()
    panel.driving_check.invoke()
    assert not tab.load("example.exe").feedback.drive_requires_pedal
    panel.pedal_check.invoke()
    assert tab.load("example.exe").feedback.drive_requires_pedal
    assert "pedal" in panel.summary.get().lower()
    assert not tab.load("other.exe").feedback.driving


def test_add_hud_location_and_restore_the_default_without_removing_icons(tab):
    tab.open_game("007firstlight.exe")
    editor = tab.configure_hud()
    assert len(editor.areas) == 1
    editor.name.set("Left")
    editor.add_area((.01, .73, .28, .23))
    assert len(editor.areas) == 2
    editor.save_button.invoke()
    loaded = tab.load("007firstlight.exe")
    assert [a.name for a in loaded.hud_areas] == ["HUD", "Left"]
    assert loaded.hud and loaded.uses_icons
    assert "2" in tab.options.regions_button.cget("text")
    tab.options.defaults_button.invoke()
    assert len(tab.load("007firstlight.exe").hud_areas) == 1


def test_automatic_item_sources_require_no_player_setup_and_follow_the_game(tab, tmp_path, monkeypatch):
    from test_radial import wheel
    from test_equipment import prop, AREA
    from PIL import Image

    # Install a game folder, just like a packaged profile. The player supplies no crops.
    folder = tmp_path / "installed"
    (folder / "visuals").mkdir(parents=True)
    for name, seed in (("scanner", 11), ("gloves", 22)):
        prop(seed).save(folder / f"visuals/{name}.png")
    source = folder / "profile.json"
    data = {"_exe": ["example.exe"], "detection": {
        "radial": {"enabled": True},
        "equipment": {"region": AREA, "samples": [
            {"name": "Scanner", "preset": "investigate", "image": "visuals/scanner.png"},
            {"name": "Gloves", "preset": "melee_hits", "image": "visuals/gloves.png"},
        ]},
    }}
    source.write_text(json.dumps(data))
    monkeypatch.setattr("src.ui.dynamic_tab.game_folders", lambda: {"installed": source})
    tab.refresh_games({"installed": data})
    tab.open_game("example.exe")
    panel = tab.options
    assert panel.radial.get() and panel.equipment.get() and not panel.controller.get()
    assert panel.radial_check.grid_info() and panel.equipment_check.grid_info()
    assert not tab.enabled.get() and not tab.pack_data.path.exists()
    assert not hasattr(panel, "equipment_button") and not hasattr(panel, "radial_button")
    tab.enabled.set(True)
    tab.toggle()
    assert not (tab.pack_data.folder / "visuals").exists()
    assert "equipment" not in json.loads(tab.pack_data.path.read_text())["detection"]
    tab.tick("example.exe", True)
    monitor = tab.monitor
    assert monitor.manager.available and not tab.engine._actions
    closed = Image.new("RGB", (240, 240))
    frames = {tuple(AREA): prop(11)}

    def grab(screen, exe, region=None, *, center=False):
        assert exe == "example.exe"
        return next(menu) if center else frames[tuple(region)]

    monkeypatch.setattr("src.detection.hud_capture.grab_game", grab)
    previous = None
    for use, (seed, effect, name) in enumerate(((11, "investigate", "Scanner"), (22, "melee_hits", "Gloves"))):
        frames[tuple(AREA)] = prop(seed)
        menu = iter([wheel(5), wheel(5), closed, closed, closed])
        for i in range(5):
            monitor.sample(None, use + i * .1)
            tab.tick("example.exe", True)
            if i < 4:
                assert tab.engine._item == previous
        previous = tab.effects[effect]
        assert tab.engine._item == previous and name in tab.live.get()
    assert not (tab.pack_data.folder / "visuals").exists()
    panel.equipment_check.invoke()
    assert not tab.load("example.exe").enabled and tab.monitor is None
    panel.defaults_button.invoke()
    assert panel.equipment.get() and panel.radial.get()
    assert json.loads(source.read_text()) == data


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


@pytest.fixture
def desktop(tk_window, tmp_path, monkeypatch):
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
        yield app.App(root, engine, True)
    finally:
        root.destroy()


def test_app_stops_automatic_capture_until_a_dualsense_is_ready(desktop):
    ui = desktop
    engine = ui.engine
    assert ui.game_rule("007firstlight.exe") == ("built-in", "007_first_light", True)
    assert ui.game_rule("rdr2.exe") == ("built-in", "red_dead_redemption_2", True)
    ui.editor.add_exe("example.exe")
    ui.editor.feedback_button.invoke()
    tab = ui.dynamic
    assert ui.screen == ui.management and tab.games.get() == "example.exe"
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


def test_home_follows_both_games_without_setup_or_saved_crops(desktop, monkeypatch):
    from pathlib import Path
    from PIL import Image
    from src.detection.dynamic import bounds
    from test_wheel_marker import square

    ui = desktop
    tab = ui.dynamic
    ui.root.update()
    assert ui.nb.winfo_reqheight() >= ui.home.winfo_reqheight() > 300
    assert [ui.nb.tab(t, "text") for t in ui.nb.tabs()] == ["Home", "Controls", "Gyro", "Settings"]
    assert ui.nb.select() == str(ui.home)
    ui.engine.set_xbox(False)
    ui.settings["xbox"] = False
    ui.engine._set(connected=True, xbox=True, model="dualsense", battery=85)
    front = "007firstlight.exe"
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: front)
    ui.q.put(("game", front))
    ui.tick()
    assert ui.engine.want_xbox and ui.engine.profile_name == "007_first_light"
    assert not ui.settings["xbox"] and "profile" not in ui.settings
    assert tab.monitor and tab.enabled.get()
    assert "85%" in ui.home.battery.cget("text")
    frame = Path(__file__).resolve().parents[1] / "training/007_first_light/hud/screenshots/qd03-106.jpg"
    with Image.open(frame) as source:
        x, y, w, h = bounds((0, 0, *source.size), tab.active_pack.region)
        hud = source.crop((x, y, x + w, y + h)).convert("RGB")
    for now in (1., 1.15):
        tab.monitor.manager.observe(hud, now)
        ui.tick()
    def fields():
        return {key: label.cget("text") for key, label in ui.home.values.items()}

    assert fields() == {"Game": "007 First Light", "Detection": "Automatic",
                        "Item": "Automatic", "Effect": "gun_auto",
                        "Match": f"{tab.decision.match_score:.0%}"}
    assert ui.engine._item == tab.effects["gun_auto"]
    with tab.monitor._lock:
        ui.tick()
        assert fields()["Effect"] == "gun_auto"  # capture is busy, keep the last complete result
    tab.monitor.manager.observe(Image.new("RGB", hud.size), 1.3)
    ui.tick()
    assert fields()["Match"] == "—" and fields()["Effect"] == "gun_auto"
    front = "explorer.exe"
    ui.tick()
    assert ui.engine._item is None and ui.engine.profile_name is None
    assert fields()["Item"] == "—" and fields()["Detection"].startswith("Paused")
    assert "gun_auto" in ui.home.note.cget("text")
    front = "007firstlight.exe"
    ui.tick()
    assert ui.engine.profile_name == "007_first_light" and fields()["Effect"] == "off"
    old = tab.monitor
    front = "rdr2.exe"
    ui.q.put(("game", front))
    ui.tick()
    assert old.done.is_set() and ui.engine.profile_name == "red_dead_redemption_2"
    opened, closed = square("wheel-i001.jpg"), square("ppr003-005.jpg")
    for i, frame in enumerate((opened, opened, closed, closed)):
        monkeypatch.setattr("src.detection.hud_capture.grab_game", lambda *a, **k: frame)
        tab.monitor.sample(None, i * .08)
        ui.tick()
        assert fields()["Effect"] == ("off" if i < 3 else "gun_semi")
    assert fields()["Match"] == "—" and ui.engine._item == tab.effects["gun_semi"]
    assert not list(tab.root.rglob("*"))
    ui.home.manage.invoke()
    assert ui.screen == ui.management and tab.games.get() == front and tab.enabled.get()
    tab.switch.invoke()
    ui.tick()
    assert not tab.monitor and not tab.load(front).enabled
    ui.on_game("unknown.exe")
    ui.tick()
    assert not ui.engine.profile_name and not ui.engine._item and not tab.active_pack
    assert fields()["Game"] == "Waiting for a supported game"
    ui.on_game(front)
    ui.tick()
    assert not tab.monitor and not tab.enabled.get()


def test_home_respects_manual_rules_and_advanced_preview(desktop, monkeypatch):
    ui = desktop
    exe = "007firstlight.exe"
    monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: exe)
    ui.engine._set(connected=True, xbox=True, model="dualsense")
    ui.settings["games"] = {exe: {"profile": None, "xbox": True}}
    ui.on_game(exe)
    ui.tick()
    assert not ui.engine.profile_name and not ui.dynamic.monitor
    ui.forget_game()
    ui.tick()
    assert ui.dynamic.monitor and ui.dynamic.enabled.get()
    ui.home.advanced.invoke()
    assert ui.screen == ui.advanced
    ui.var_autogame.set(False)
    ui.save_autogame()
    ui.tick()
    assert not ui.dynamic.monitor and not ui.dynamic.enabled.get()
    ui.tools.select(ui.editor)
    ui.editor.var_live.set(True)
    ui.editor.apply_preview()
    assert ui.engine._preview
    ui.show_screen(ui.nb)
    assert not ui.engine._preview and ui.nb.select() == str(ui.home)
