"""Automatic driving decisions without a desktop, driver or network."""

import numpy as np
from PIL import Image

from src.detection.driving import CarDetector, DrivingState, in_driving_view


def test_camera_geometry_rejects_closeups_traffic_and_off_center_cars():
    assert in_driving_view(.20, .55, .72, .95)
    assert in_driving_view(.14, .43, .88, .91)
    assert not in_driving_view(.12, .34, .94, .96)
    assert not in_driving_view(.4, .55, .55, .68)
    assert not in_driving_view(.02, .44, .47, .89)
    assert not in_driving_view(.0, .5, .77, .99)


def test_pedal_and_consecutive_frames_then_coast_exit_and_focus_reset():
    state = DrivingState()
    assert not state.due(0, False)
    assert state.due(0, True)
    state.observe(.69, 0)
    assert not state.active and not state.due(.05, True)
    assert not state.due(.5, False)
    assert state.due(1, True)
    state.observe(.6, 1)
    assert not state.active
    assert state.due(1.5, True)
    state.observe(.55, 1.5)
    assert state.active
    assert state.due(2.2, False)
    state.observe(.65, 2.2)
    assert state.active
    state.observe(0, 2.8)
    assert state.active
    state.observe(0, 3.5)
    assert not state.active
    state.observe(.8, 4)
    state.observe(.8, 4.5)
    assert state.active
    state.reset()
    assert not state.active and not state.due(5, False)


def test_bundled_model_is_loadable_and_blank_scene_is_not_driving():
    model = CarDetector()
    assert model.score(Image.fromarray(np.zeros((400, 400, 3), dtype=np.uint8))) == 0
