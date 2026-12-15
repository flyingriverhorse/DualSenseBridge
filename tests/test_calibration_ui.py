"""Verify game setup without access to the user's live desktop or controller."""

import sys
from types import SimpleNamespace

import pytest
from PIL import Image

from test_equipment import prop
from test_radial import wheel, HIGHLIGHT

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


def test_reference_click_rotation_and_test_frame_never_change_the_stored_pixels(tab):
    editor = tab.configure_visual("radial")
    editor.count.set(6)
    editor.resize()
    editor.angle.set("30")
    ref = wheel(1, count=6, offset=30)
    editor.use_crop(ref, (.1, .1, .8, .8))
    editor.sample(SimpleNamespace(x=210, y=120))
    assert editor.color.get() == HIGHLIGHT
    assert editor.rows.selection() == ("1",)
    editor.preset.set("light_all")
    editor.assign()
    sample = Image.new("RGB", (300, 300))
    sample.paste(wheel(5, count=6, offset=30), (30, 30))
    editor.test_frame(sample)
    assert editor.rows.selection() == ("5",)
    assert editor.status.get().startswith("Slot 6")
    assert not tab.pack_data.path.exists()
    editor.save_button.invoke()
    pack = tab.load("adventure.exe")
    config = pack.feedback.radial
    assert config.slots == (None, "light_all", None, None, None, None)
    assert config.first_angle == 30
    assert pack.visual(config.reference).tobytes() == ref.tobytes()


def test_require_confirmation_needs_a_source_and_never_leaks_an_unsaved_crop(tab):
    editor = tab.configure_visual("radial")
    editor.use_crop(wheel(0), (.1, .1, .8, .8))
    editor.save_button.invoke()
    assert "assign" in editor.status.get()
    editor.slots[0] = "off"
    editor.require_match.set(True)
    editor.save_button.invoke()
    assert "confirm" in editor.status.get()
    assert not tab.pack_data.path.exists() and not tab.pack_data.pending_visuals
    editor.destroy()


def test_preview_reuses_the_region_and_discarding_an_example_leaves_only_saved_files(tab):
    editor = tab.configure_visual("equipment")
    editor.name.set("Scanner")
    region = (0., 0., 1., 1.)
    editor.use_crop(Image.new("RGB", (200, 200)), region)
    editor.add_button.invoke()
    assert not editor.samples and "detail" in editor.status.get()
    editor.use_crop(prop(12), region)
    editor.add_button.invoke()
    editor.use_frame(prop(15))
    editor.name.set("Other")
    editor.add_button.invoke()
    editor.remove()
    editor.test_frame(prop(12, shift=4))
    assert "Scanner" in editor.status.get()
    editor.save()
    assert len(list((tab.pack_data.folder / "visuals").glob("*.png"))) == 1
    editor = tab.configure_visual("equipment")
    editor.remove()
    editor.save_button.invoke()
    assert not tab.load("adventure.exe").feedback.equipment.configured
    assert not list((tab.pack_data.folder / "visuals").glob("*.png"))


def test_destroy_cancels_the_scheduled_capture(tab):
    editor = tab.configure_visual("equipment")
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


def test_closed_radial_dialog_releases_color_and_angle_listeners(tab):
    """No Tcl trace may keep the full game tab and captured reference alive."""
    import gc
    import weakref

    editor = tab.configure_visual("radial")
    editor.use_crop(wheel(3), (.1, .1, .8, .8))
    ref = weakref.ref(editor)
    assert editor.angle.trace_info() and editor.color.trace_info()
    editor.destroy()
    assert not editor.angle.trace_info() and not editor.color.trace_info()
    del editor
    gc.collect()
    assert ref() is None
