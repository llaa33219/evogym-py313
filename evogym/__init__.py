"""EvoGym: Evolution Gym simulator and Python API.

This is the ``evogym-py313`` fork which supports Python 3.10-3.13, numpy 2.x
and modern gymnasium.  The C++ simulator extension (``simulator_cpp``) is
OPTIONAL: importing :mod:`evogym` always succeeds, but constructing
:class:`evogym.EvoSim` / :class:`evogym.EvoViewer` raises a clear error if
the extension was not built.  See :func:`evogym.cpp_available` to detect
this at runtime.
"""
from evogym.world import EvoWorld, WorldObject
from evogym.sim import EvoSim, cpp_available
from evogym.viewer import EvoViewer
from evogym.utils import *

__version__ = "0.1.0"
__all__ = [
    "EvoWorld",
    "WorldObject",
    "EvoSim",
    "EvoViewer",
    "cpp_available",
    "__version__",
]
