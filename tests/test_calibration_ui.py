"""Verify game setup without access to the user's live desktop or controller."""

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Uses Windows Tk widgets")


@pytest.fixture
def tab(tk_window, tmp_path):
    from src.games.bridge_profiles import read_profiles
    from src.ui.dynamic_tab import DynamicTab

    widget = DynamicTab(tk_window, None, read_profiles(), tmp_path)
    widget.open_game("adventure.exe")
    try:
        yield widget
    finally:
        widget.destroy()


def test_only_available_sources_appear_for_the_bundled_game(tab):
    tab.open_game("007firstlight.exe")
    panel = tab.options
    assert panel.hud.get() and panel.driving.get()
    assert not panel.radial_check.grid_info() and not panel.equipment_check.grid_info()
    assert not panel.view_hint.grid_info() and not panel.wheel_hint.grid_info()
    assert "calibrat" not in panel.summary.get().lower()


def test_equipment_model_defaults_load_without_drawing_a_region_or_selecting_a_preset(tab, tmp_path):
    import json
    from test_equipment import MODEL_CONFIG

    source = tmp_path / "profile.json"
    config = {k: v for k, v in MODEL_CONFIG.items() if k != "enabled"}
    source.write_text(json.dumps({"detection": {"equipment": config}}))
    tab.sources["adventure.exe"] = source
    tab.open_game("adventure.exe")
    assert tab.options.equipment.get() and tab.options.equipment_check.grid_info()
    assert not tab.options.radial_check.grid_info()
    assert "Scanner" in tab.names["values"]
    tab.names.set("Scanner")
    tab.names.event_generate("<<ComboboxSelected>>")
    assert tab.preset.get() == "investigate"
    assert not tab.pack_data.path.exists()
    tab.open_game("other.exe")
    assert "Scanner" not in tab.names["values"] and not tab.options.equipment_check.grid_info()


def test_destroy_cancels_the_scheduled_capture(tab):
    tab.open_game("007firstlight.exe")
    editor = tab.configure_hud()
    editor.timer.invoke()
    pending = editor.pending
    assert pending in editor.tk.call("after", "info")
    editor.destroy()
    assert pending not in tab.tk.call("after", "info")


def test_no_input_is_required_by_the_default_visual_modes(tab):
    tab.open_game("007firstlight.exe")
    assert tab.options.driving.get() and not tab.options.controller.get() and not tab.options.pedal.get()
    tab.open_game("personal.exe")
    tab.options.driving_check.invoke()
    assert not tab.options.pedal.get()
    assert not tab.load("personal.exe").feedback.drive_requires_pedal


def test_closed_hud_dialog_releases_its_reference(tab):
    """Closing the optional HUD tools must release the captured game tab."""
    import gc
    import weakref

    tab.open_game("007firstlight.exe")
    editor = tab.configure_hud()
    ref = weakref.ref(editor)
    editor.destroy()
    del editor
    gc.collect()
    assert ref() is None
