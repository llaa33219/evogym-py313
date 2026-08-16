"""End-to-end test that requires the C++ simulator extension.

Marked with the ``requires_cpp`` keyword so the default ``pytest -k 'not requires_cpp'``
test command (used in CI for pure-Python builds) skips it.
"""
from __future__ import annotations

import gymnasium as gym
import numpy as np
import pytest

import evogym.envs  # noqa: F401 - registers environments
from evogym import sample_robot


@pytest.mark.requires_cpp
def test_walker_reset_returns_obs_info_tuple():
    if not __import__("evogym").cpp_available():
        pytest.skip("C++ extension not built")
    body, _ = sample_robot((5, 5))
    env = gym.make("Walker-v0", body=body)
    try:
        out = env.reset(seed=42)
        assert isinstance(out, tuple)
        assert len(out) == 2
        obs, info = out
        assert isinstance(info, dict)
        assert isinstance(obs, np.ndarray)
    finally:
        env.close()


@pytest.mark.requires_cpp
def test_walker_step_returns_five_tuple():
    if not __import__("evogym").cpp_available():
        pytest.skip("C++ extension not built")
    body, _ = sample_robot((5, 5))
    env = gym.make("Walker-v0", body=body)
    try:
        env.reset(seed=42)
        n_act = env.action_space("robot").shape[0]
        action = np.full(n_act, 0.8, dtype=np.float32)
        out = env.step({"robot": action})
        assert isinstance(out, tuple)
        assert len(out) == 5
        obs, reward, terminated, truncated, info = out
        assert isinstance(reward, float)
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
        assert isinstance(info, dict)
    finally:
        env.close()
