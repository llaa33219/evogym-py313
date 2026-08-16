"""Test that gymnasium env construction yields a clear error when C++ is missing.

These tests are meaningful only when the C++ simulator extension was NOT
built.  When the extension IS available, the env constructs normally and
the error path is skipped -- see ``test_gymnasium_reset.py``.
"""
from __future__ import annotations

import pytest

import evogym
import evogym.envs
from evogym import sample_robot


@pytest.mark.skipif(
    evogym.cpp_available(),
    reason="C++ extension is available; this test only runs in Python-only mode",
)
def test_gym_make_raises_clear_error_when_cpp_missing():
    import gymnasium as gym

    body, _ = sample_robot((5, 5))
    with pytest.raises(RuntimeError) as exc_info:
        gym.make("Walker-v0", body=body)
    msg = str(exc_info.value)
    # The message must mention the C++ build / simulator so users can find
    # the install instructions.
    assert "C++" in msg or "simulator" in msg.lower()
    assert "cmake" in msg.lower() or "install" in msg.lower()


@pytest.mark.skipif(
    evogym.cpp_available(),
    reason="C++ extension is available; this test only runs in Python-only mode",
)
def test_evosim_raises_clear_error():
    from evogym import EvoSim, EvoWorld

    world = EvoWorld((5, 5))
    body, conn = sample_robot((5, 5))
    world.add_from_array("robot", body, 1, 1, conn)
    with pytest.raises(RuntimeError) as exc_info:
        EvoSim(world)
    assert "C++" in str(exc_info.value)
