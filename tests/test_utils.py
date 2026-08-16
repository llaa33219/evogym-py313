"""Tests for evogym.utils (Python-only, no C++ needed)."""
from __future__ import annotations

import numpy as np
import pytest

from evogym import (
    BASELINE_ENV_NAMES,
    VOXEL_TYPES,
    draw,
    get_full_connectivity,
    get_uniform,
    has_actuator,
    hashable,
    is_connected,
    sample_robot,
)


def test_voxel_types_keys():
    assert set(VOXEL_TYPES.keys()) == {
        "EMPTY", "RIGID", "SOFT", "H_ACT", "V_ACT", "FIXED",
    }


def test_baseline_env_names_nonempty():
    assert isinstance(BASELINE_ENV_NAMES, tuple | list)
    assert len(BASELINE_ENV_NAMES) > 0
    assert "Walker-v0" in BASELINE_ENV_NAMES


def test_get_uniform_shape_and_sum():
    arr = get_uniform(5)
    assert arr.shape == (5,)
    assert np.isclose(arr.sum(), 1.0)


def test_draw_returns_index():
    arr = get_uniform(4)
    idx = draw(arr)
    assert 0 <= idx < 4


def test_sample_robot_returns_valid_robot():
    body, conn = sample_robot((5, 5))
    assert body.shape == (5, 5)
    assert is_connected(body)
    assert has_actuator(body)
    assert conn.shape[0] == 2


def test_is_connected_empty_returns_false():
    body = np.zeros((3, 3), dtype=int)
    assert is_connected(body) is False


def test_is_connected_3x3_block():
    body = np.ones((3, 3), dtype=int)
    assert is_connected(body) is True


def test_has_actuator():
    body_no_act = np.ones((3, 3), dtype=int)
    assert has_actuator(body_no_act) is False
    body_with_act = body_no_act.copy()
    body_with_act[1, 1] = VOXEL_TYPES["H_ACT"]
    assert has_actuator(body_with_act) is True


def test_get_full_connectivity_shape():
    body = np.array([
        [1, 1, 0],
        [1, 1, 0],
        [0, 0, 0],
    ])
    conn = get_full_connectivity(body)
    assert conn.shape[0] == 2


def test_hashable_returns_string():
    body = np.array([[0, 1], [1, 0]])
    s = hashable(body)
    assert isinstance(s, str)
    assert len(s) == 4
