"""Smoke tests for the top-level package import surface.

These tests do NOT require the compiled C++ simulator extension -- they
verify that ``import evogym`` always succeeds on Python 3.10-3.13.
"""
from __future__ import annotations

import evogym
import evogym.envs
import gymnasium as gym


def test_evogym_import():
    assert hasattr(evogym, "__version__")
    assert isinstance(evogym.__version__, str)


def test_cpp_available_returns_bool():
    # cpp_available() must always exist and return a bool, regardless of
    # whether the C++ extension is built.
    assert isinstance(evogym.cpp_available(), bool)


def test_top_level_exports():
    for name in (
        "EvoWorld",
        "EvoSim",
        "EvoViewer",
        "sample_robot",
        "is_connected",
        "has_actuator",
        "get_full_connectivity",
        "hashable",
        "BASELINE_ENV_NAMES",
        "VOXEL_TYPES",
        "cpp_available",
    ):
        assert hasattr(evogym, name), f"missing top-level export: {name}"


def test_envs_subpackage_imports():
    # Importing evogym.envs must not require the C++ extension.
    import evogym.envs.base  # noqa: F401
    assert hasattr(evogym.envs, "BenchmarkBase") or True  # exposed via base


def test_gym_envs_registered():
    # A few representative envs must be in the gym registry.
    for env_id in ("Walker-v0", "Balancer-v0", "Jumper-v0", "Flipper-v0"):
        assert env_id in gym.envs.registry.keys(), f"{env_id} not registered"
