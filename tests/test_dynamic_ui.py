"""Exercise the actual Tk tab on Windows without accessing user settings or hardware."""

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows desktop smoke test")


def test_learn_and_switch(tmp_path, monkeypatch):
    import tkinter as tk
    from PIL import Image, ImageDraw
    from bridge_profiles import read_profiles
    from dynamic_tab import DynamicTab
    from engine import Engine
    from hud_capture import Monitor
    from output import effect_from_dict

    root = tk.Tk()
    root.withdraw()
    try:
        engine = Engine()
        engine.set_xbox(True)
        engine._pad = object()
        engine.set_profile("base", b"a", b"b")
        profiles = read_profiles()
        tab = DynamicTab(root, engine, profiles, tmp_path)
        tab.pack()
        tab.open_game("sample.exe")
        frames = []
        for name, preset, rect in [("A", "bow", (16, 11, 23, 28)),
                                   ("B", "light_all", (11, 16, 28, 23))]:
            frame = Image.new("RGB", (200, 100))
            ImageDraw.Draw(frame).rectangle(rect, fill="white")
            frames.append(frame)
            tab.use_frame(frame, (.05, .1, .1, .2))
            tab.name.set(name)
            tab.preset.set(preset)
            tab.learn()
        assert len(tab.pack_data.items) == 2, tab.note.get()
        monkeypatch.setattr(Monitor, "start", lambda self: None)
        tab.enabled.set(True)
        tab.toggle()
        tab.tick("sample.exe", True)
        monitor = tab.monitor
        assert monitor is not None, tab.live.get()
        for i, preset in enumerate(("bow", "light_all")):
            crop = frames[i].crop((10, 10, 30, 30))
            monitor.observe(crop, i)
            monitor.observe(crop, i + .15)
            tab.tick("sample.exe", True)
            assert engine._triggers(5)[1] == effect_from_dict(profiles["_presets"][preset]["R2"])
        monitor.observe(None, 2)
        tab.tick("sample.exe", True)
        assert "Last" in tab.live.get() and "light_all" in tab.live.get()
        assert engine._triggers(5)[1] == b"b"
        tab.tick("other.exe", True)
        assert monitor.done.is_set() and engine._triggers(5)[1] == b"b"
        tab.tick("sample.exe", True)
        tab.tick("sample.exe", False)
        assert tab.monitor is None
        tab.open_game("sample.exe")
        assert len(tab.pack_data.items) == 2
        tab.stop()
    finally:
        root.destroy()
