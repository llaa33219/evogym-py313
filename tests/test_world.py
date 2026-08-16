"""Tests for EvoWorld / WorldObject (Python-only)."""
from __future__ import annotations

import io
import sys

import numpy as np

from evogym import EvoWorld, sample_robot


def test_default_world_is_1x1():
    world = EvoWorld()
    assert world.grid.shape == (1, 1)


def test_explicit_grid_size():
    world = EvoWorld((4, 3))
    assert world.grid.shape == (3, 4)
    assert (world.grid == 0).all()


def test_add_from_array():
    world = EvoWorld((5, 5))
    body, conn = sample_robot((5, 5))
    world.add_from_array("robot", body, 1, 1, conn)
    assert "robot" in world.objects
    assert world.objects["robot"].name == "robot"


def test_pretty_print_runs(capsys):
    world = EvoWorld((5, 5))
    body, conn = sample_robot((5, 5))
    world.add_from_array("robot", body, 1, 1, conn)
    world.pretty_print()
    captured = capsys.readouterr()
    assert len(captured.out) > 0
