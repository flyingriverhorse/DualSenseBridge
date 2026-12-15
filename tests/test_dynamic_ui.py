"""Exercise the actual Tk tab on Windows without accessing user settings or hardware."""

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows desktop smoke test")


def test_learn_and_switch(tk_window, tmp_path, monkeypatch):
    import tkinter as tk
    from PIL import Image, ImageDraw
    from src.games.bridge_profiles import read_profiles
    from src.ui.dynamic_tab import DynamicTab
    from src.controller.engine import Engine
    from src.detection.hud_capture import Monitor
    from src.controller.output import effect_from_dict

    root = tk.Toplevel(tk_window)
    root.withdraw()
    try:
        engine = Engine()
        engine.set_xbox(True)
        engine._pad = object()
        engine.set_profile("base", b"a", b"b")
        profiles = read_profiles()
        profiles = {k: v for k, v in profiles.items() if k.startswith("_") or k in ("off", "007_first_light")}
        profiles["my_007"] = {"_user": True, "_exe": ["007firstlight.exe"]}
        tab = DynamicTab(root, engine, profiles, tmp_path)
        tab.pack()
        assert tab.games.get() == "007firstlight.exe" and tab.pack_data.hud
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
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "sample.exe")
        tab.enabled.set(True)
        tab.toggle()
        tab.tick("sample.exe", True)
        monitor = tab.monitor
        assert monitor is not None, tab.live.get()
        for i, preset in enumerate(("bow", "light_all")):
            crop = frames[i].crop((10, 10, 30, 30))
            monitor.manager.observe(crop, i)
            monitor.manager.observe(crop, i + .15)
            tab.tick("sample.exe", True)
            assert engine._triggers(5)[1] == effect_from_dict(profiles["_presets"][preset]["R2"])
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "other.exe")
        tab.tick("sample.exe", True)
        assert engine._item is None and "background" in tab.live.get()
        assert "Last match" in tab.live.get() and "light_all" in tab.live.get()
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "sample.exe")
        monitor.manager.observe(None, 2)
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
        # Exercise the actual dropdown and checkbox, even before an icon is learned.
        tab.games.set("007firstlight.exe")
        tab.games.event_generate("<<ComboboxSelected>>")
        root.update()
        from tkinter import ttk
        switch = next(widget for box in tab.winfo_children() for widget in box.winfo_children()
                      if isinstance(widget, ttk.Checkbutton) and widget.cget("text").startswith("Switch triggers"))
        assert not switch.instate(["selected"])
        tab.name.set("SB-10 SMG")
        tab.suggest_preset()
        assert tab.preset.get() == "gun_auto"
        assert "automatic" in tab.guide.cget("text").lower()
        switch.invoke()
        root.update()
        assert switch.instate(["selected"]), tab.note.get()
        assert tab.load("007firstlight.exe").enabled
        tab.open_game("sample.exe")
        tab.open_game("007firstlight.exe")
        assert switch.instate(["selected"])
        tab.tick("007firstlight.exe", True)
        assert tab.monitor is not None
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "007firstlight.exe")
        tab.tick("007firstlight.exe", True)
        assert engine._melee is None and engine._item == tab.effects["off"]
        tab.options.controller_check.invoke()
        tab.tick("007firstlight.exe", True)
        assert engine._melee == (tab.effects["melee_hits"], tab.effects["melee_swing"])
        assert engine._item == tab.effects["off"]
        tab.monitor.manager.result = ({"name": "Sample", "preset": "gun_auto"}, "Sample")
        tab.tick("007firstlight.exe", True)
        assert engine._item == tab.effects["gun_auto"]
        tab.monitor.manager.driving.observe(.62, 1)
        tab.monitor.manager.driving.observe(.65, 1.4)
        tab.tick("007firstlight.exe", True, pedal=True)
        assert engine._item == tab.effects["racing"] and engine._melee is None
        assert tab.monitor.pedal and "Driving" in tab.live.get()
        tab.monitor.manager.driving.observe(0, 2.6)
        tab.tick("007firstlight.exe", True)
        assert engine._item == tab.effects["gun_auto"] and engine._melee is not None
        tab.monitor.manager.driving.observe(.62, 3)
        tab.monitor.manager.driving.observe(.65, 3.4)
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "other.exe")
        tab.tick("007firstlight.exe", True)
        assert engine._item is None and engine._melee is None
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "007firstlight.exe")
        tab.monitor.manager.observe(None, 4)
        assert not tab.monitor.manager.driving.active
        tab.monitor.manager.result = ({"name": "Sample", "preset": "gun_auto"}, "Sample")
        tab.tick("007firstlight.exe", True)
        assert engine._item == tab.effects["gun_auto"]
        switch.invoke()
        assert tab.monitor is None
        assert engine._melee is None
        assert not tab.load("007firstlight.exe").enabled
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "other.exe")
        tab.countdown(0)
        assert tab.pending is not None and "Waiting" in tab.note.get()
        tab.cancel()
        assert tab.pending is None
        captures = []
        monkeypatch.setattr("src.ui.dynamic_tab.foreground_exe", lambda: "007firstlight.exe")
        monkeypatch.setattr(tab, "capture", lambda: captures.append("ready"))
        tab.countdown(0)
        assert captures == ["ready"]
    finally:
        root.destroy()
