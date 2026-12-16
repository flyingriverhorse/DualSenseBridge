"""Automatic driving decisions without a desktop, driver or network."""

import numpy as np
from PIL import Image
import pytest

from src.detection.driving import CarDetector, ChaseModel, DrivingState, in_driving_view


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


def test_chase_classifier_normalizes_rgb_and_rejects_bad_outputs(monkeypatch, tmp_path):
    class Net:
        def setInput(self, view):
            assert view.shape == (1, 1, 96, 96) and view.dtype == np.float32
            assert abs(view.mean()) < .001 and view.min() >= -3 and view.max() <= 3
            assert view[0, 0, 0, 0] > view[0, 0, -1, 0]

        def forward(self):
            return self.logits

    net = Net()
    monkeypatch.setattr("cv2.dnn.readNetFromONNX", lambda _: net)
    detector = ChaseModel(tmp_path / "chase.onnx")
    frame = Image.new("RGB", (192, 192), "red")
    frame.paste("blue", (0, 96, 192, 192))
    net.logits = np.array([[990., 1000.]])
    assert detector.score(frame) > .995
    for bad in ([1., 2., 3.], [1., np.nan]):
        net.logits = np.array(bad)
        with pytest.raises(ValueError):
            detector.score(frame)


def test_chase_classifier_requires_two_high_confidence_views():
    state = DrivingState(enter_score=.995, keep_score=.65)
    for now in (0., .3, .6):
        state.observe(.99, now)
        assert not state.active
    state.observe(.999, .9)
    assert not state.active
    state.observe(.999, 1.2)
    state.observe(.70, 1.8)
    state.observe(.70, 2.4)
    assert state.active
    state.observe(.60, 3.)
    state.observe(.60, 3.6)
    assert not state.active


def test_weak_view_can_sustain_but_never_start_driving():
    state = DrivingState()
    for now in (0, .4):
        state.observe(.34, now)
    assert not state.active
    state.observe(.60, .8)
    assert not state.active
    state.observe(.60, 1.2)
    for now in (1.8, 2.4, 3.0):
        state.observe(.34, now)
        assert state.active
    state.observe(0, 3.6)
    assert state.active and state.due(3.8, False)
    state.observe(0, 4.2)
    assert not state.active
    state.observe(.34, 4.6)
    assert not state.active
    state.observe(.60, 5.)
    state.observe(.60, 5.4)
    assert state.active
    state.observe(.34, 7.)
    assert not state.active
