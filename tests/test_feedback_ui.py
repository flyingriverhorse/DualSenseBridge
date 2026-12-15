"""Exercise per-game automatic feedback in real, hidden Windows Tk widgets."""

from dataclasses import replace
import json
import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Uses Windows Tk widgets")


@pytest.fixture(scope="module")
def window():
    """Keep Tk's interpreter on the main thread and isolate each test in its own tab."""
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def tab(window, tmp_path, monkeypatch):
    from bridge_profiles import read_profiles
    from dynamic_tab import DynamicTab
    from engine import Engine
    from hud_capture import Monitor

    engine = Engine()
    engine.set_profile("base", b"left", b"right")
    engine._pad = SimpleNamespace(report=SimpleNamespace(wButtons=0, bLeftTrigger=0, bRightTrigger=0))
    monkeypatch.setattr(Monitor, "start", lambda self: None)
    monkeypatch.setattr("dynamic_tab.foreground_exe", lambda: "example.exe")
    widget = DynamicTab(window, engine, read_profiles(), tmp_path)
    widget.pack()
    try:
        yield widget
    finally:
        widget.stop()
        widget.destroy()


def test_controller_only_enables_without_capture_and_restores_base(tab, monkeypatch):
    from mapping import XBOX

    monkeypatch.setattr("dynamic_tab.Monitor", lambda *_: pytest.fail("Started screen capture"))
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
    monkeypatch.setattr("dynamic_tab.foreground_exe", lambda: "other.exe")
    tab.tick("example.exe", True)
    assert engine._melee is None and engine._triggers(1.46)[:2] == (b"left", b"right")
    monkeypatch.setattr("dynamic_tab.foreground_exe", lambda: "example.exe")
    tab.tick("example.exe", True)
    assert engine._melee
    tab.tick("example.exe", False)
    assert engine._melee is None
    tab.tick("example.exe", True)
    tab.tick("new.exe", True)
    assert engine._melee is None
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
    assert tab.monitor and tab.monitor.detector is None
    assert tab.engine._melee and tab.engine._item is None
    tab.monitor.driving.observe(.8, 1)
    tab.monitor.driving.observe(.8, 1.4)
    tab.tick("example.exe", True, pedal=True)
    assert tab.engine._item == tab.effects["driving_rough"] and tab.engine._melee is None
    monkeypatch.setattr("dynamic_tab.foreground_exe", lambda: "desktop.exe")
    tab.tick("example.exe", True)
    assert tab.engine._item is None and not tab.monitor.driving.active
    monkeypatch.setattr("dynamic_tab.foreground_exe", lambda: "example.exe")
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
