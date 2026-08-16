"""Setup script for evogym-py313.

This script is invoked by both ``pip install`` and ``uv pip install``.  It
honors the ``EVOGYM_BUILD_CPP`` environment variable: when it is set to a
truthy value (``1``, ``true``, ``on``, ``yes``), it runs CMake to compile
the optional C++ simulator extension and copies the resulting ``.so`` into
``evogym/`` so it is importable as ``evogym.simulator_cpp``.

When ``EVOGYM_BUILD_CPP`` is unset or any build step fails, the install
continues without the C++ extension and prints a clear warning.  This keeps
the pure-Python install path working on every machine, regardless of
whether CMake/g++/OpenGL system headers are available.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py as _build_py


PROJECT_ROOT = Path(__file__).resolve().parent


def _env_truthy(name: str) -> bool:
    """Return True iff the named env var is set to a truthy string."""
    value = os.environ.get(name, "").strip().lower()
    return value in {"1", "true", "on", "yes"}


def _have(name: str) -> bool:
    """Return True iff the named executable is on PATH."""
    return shutil.which(name) is not None


def _importable(name: str) -> bool:
    """Return True iff the named Python module is importable."""
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def _log(msg: str) -> None:
    """Print a status line so it surfaces even without ``-v``.

    The message is printed to *both* stdout and stderr (and flushed
    immediately) so it appears in uv/pip's terse output even when the
    user did not pass ``--verbose``.
    """
    line = f"[evogym setup.py] {msg}"
    print(line, file=sys.stdout, flush=True)
    print(line, file=sys.stderr, flush=True)


def _find_python_root() -> str | None:
    """Return a usable ``Python_ROOT`` for CMake, or None if not findable.

    CMake's ``find_package(Python)`` requires ``Python.h`` and a matching
    ``libpython``; on bare-bones distros (or when the system ``python3.13``
    package does not ship ``-devel``) those files are missing.  We try, in
    order:

    1. The current interpreter's ``sys.base_prefix``.
    2. Each ancestor of the interpreter's binary directory.
    3. Standalone uv-managed Python installs under ``~/.local/share/uv/python``.

    The first candidate whose layout matches the running interpreter's
    ``sys.version_info`` is returned.
    """
    target_version = f"python{sys.version_info.major}.{sys.version_info.minor}"

    candidates: list[str] = []
    base_prefix = sys.base_prefix
    if base_prefix:
        candidates.append(base_prefix)

    sys_exec = sys.executable
    if sys_exec:
        exe_dir = Path(sys_exec).resolve().parent
        for ancestor in (exe_dir, exe_dir.parent, exe_dir.parent.parent):
            ancestor_str = str(ancestor)
            if ancestor_str not in candidates:
                candidates.append(ancestor_str)

    uv_root = Path.home() / ".local" / "share" / "uv" / "python"
    if uv_root.is_dir():
        for child in sorted(uv_root.iterdir()):
            if child.name.startswith("cpython-"):
                child_str = str(child)
                if child_str not in candidates:
                    candidates.append(child_str)

    # Prefer candidates whose version-specific include dir exists.  The
    # bare ``base_prefix`` often points at the host's /usr tree which is
    # missing the -devel files; the uv installs are more reliable.
    candidates.sort(
        key=lambda c: 0
        if (Path(c) / "include" / target_version / "Python.h").exists()
        else 1
    )

    for cand in candidates:
        cand_path = Path(cand)
        inc = cand_path / "include" / target_version / "Python.h"
        if not inc.exists():
            continue
        for lib in cand_path.glob(f"lib/libpython{sys.version_info.major}.{sys.version_info.minor}*"):
            return str(cand_path)
        for lib in cand_path.glob("lib/libpython*"):
            return str(cand_path)
    return None


def _build_cpp_extension(build_dir: Path):
    """Run the CMake build; return the path to the produced .so or None.

    A return value of ``None`` indicates the build was skipped (either
    because a build dep was missing or because CMake itself failed).  A
    clear warning is emitted in every such case.
    """
    if not (_have("cmake") and _have("g++")):
        warnings.warn(
            "EVOGYM_BUILD_CPP is set but CMake/g++ are not on PATH; "
            "skipping the C++ build.",
            stacklevel=2,
        )
        return None

    if not _importable("pybind11"):
        warnings.warn(
            "EVOGYM_BUILD_CPP is set but the 'pybind11' Python package is "
            "not importable in the current environment; skipping the C++ "
            "build.  Install pybind11 (e.g. `uv pip install pybind11`) and "
            "reinstall to retry.",
            stacklevel=2,
        )
        return None

    try:
        import pybind11  # type: ignore
        pybind11_dir = Path(pybind11.get_cmake_dir())
    except Exception as exc:  # pragma: no cover - defensive
        warnings.warn(
            f"EVOGYM_BUILD_CPP: could not determine pybind11 CMake dir "
            f"({exc!r}); skipping the C++ build.",
            stacklevel=2,
        )
        return None

    python_root = _find_python_root()
    if python_root is None:
        warnings.warn(
            "EVOGYM_BUILD_CPP: could not locate Python development files "
            "(Python.h, libpython) matching the active interpreter "
            f"(python{sys.version_info.major}.{sys.version_info.minor}). "
            "On Fedora install `python3.X-devel`, on Debian/Ubuntu install "
            "`libpython3.X-dev`, or download a matching interpreter via "
            "`uv python install " + str(sys.version_info.major) + "." + str(sys.version_info.minor) + "`. "
            "After installing the headers, reinstall this package to retry.",
            stacklevel=2,
        )
        return None

    # Wipe any stale build dir to avoid mixing incompatible state.
    # NOTE: do NOT delete the build dir at the end of the build -- it
    # contains the bundled GLEW/glfw .so files we copy into the package
    # on every reinstall.  Removing it would force a re-fetch from
    # GitHub on every rebuild.
    if build_dir.exists() and not (build_dir / "_deps").exists():
        # Only wipe when there's no usable _deps cache (e.g. a partial
        # prior configure that produced nothing useful).  When _deps
        # exists, leave the dir in place so subsequent builds can
        # reuse the fetched sources and the built GLEW/glfw artifacts.
        shutil.rmtree(build_dir)

    configure = [
        "cmake",
        "-S", str(PROJECT_ROOT),
        "-B", str(build_dir),
        "-DCMAKE_BUILD_TYPE=Release",
        "-DEVOGYM_BUILD_CPP=ON",
        f"-Dpybind11_DIR={pybind11_dir}",
        f"-DPython_ROOT={python_root}",
        "-DPYBIND11_FINDPYTHON=ON",
    ]
    _log(f"configuring C++ build: {' '.join(configure)}")
    try:
        subprocess.run(configure, check=True, cwd=PROJECT_ROOT)
    except subprocess.CalledProcessError as exc:
        warnings.warn(
            f"EVOGYM_BUILD_CPP: CMake configure failed (exit {exc.returncode}). "
            "Skipping the C++ build.  Common causes: missing OpenGL/X11 "
            "development headers (libGLU-devel, libXrandr-devel, "
            "libXinerama-devel, libXcursor-devel, libXi-devel, glfw-devel, "
            "glew-devel).  Install them and reinstall to retry.",
            stacklevel=2,
        )
        return None

    build = ["cmake", "--build", str(build_dir), "--config", "Release"]
    _log(f"building C++ extension: {' '.join(build)}")
    try:
        subprocess.run(build, check=True, cwd=PROJECT_ROOT)
    except subprocess.CalledProcessError as exc:
        warnings.warn(
            f"EVOGYM_BUILD_CPP: CMake build failed (exit {exc.returncode}). "
            "Skipping the C++ build.",
            stacklevel=2,
        )
        return None

    sim_dir = build_dir / "evogym"
    if not sim_dir.exists():
        warnings.warn(
            f"EVOGYM_BUILD_CPP: expected build artifact at {sim_dir} but it "
            "was not produced.  Skipping the C++ build.",
            stacklevel=2,
        )
        return None

    sos = sorted(sim_dir.glob("simulator_cpp*.so"))
    if not sos:
        warnings.warn(
            f"EVOGYM_BUILD_CPP: no simulator_cpp*.so found in {sim_dir}. "
            "Skipping the C++ build.",
            stacklevel=2,
        )
        return None

    return sos[0]


def _bundle_runtime_libs(build_dir: Path, target_dir: Path) -> list[Path]:
    """Copy bundled shared libraries next to the produced .so.

    The C++ build pulls in ``libGLEW.so.2.2`` (and ``libglfw.so.3`` when
    the glfw shared library is available).  Both are produced by
    CMake's FetchContent into ``build/simulator_cpp/_deps/``.  After we
    copy ``simulator_cpp*.so`` into ``evogym/`` we also copy any
    dependency ``.so`` files we find so the package is self-contained
    (the extension's RPATH is set to ``$ORIGIN`` at build time).

    Returns the list of files copied.  Empty list on failure or when
    no libs are found.
    """
    copied: list[Path] = []
    if not build_dir.exists():
        return copied

    # Discover every .so* artifact under the build tree.  We use the
    # exact filename the loader's DT_NEEDED entry asks for so version
    # symlinks (e.g. ``libGLEW.so.2.2 -> libGLEW.so.2.2.0``) are also
    # captured.  The simulator_cpp.so itself lives under build_dir/evogym
    # and is excluded explicitly.
    candidates = sorted(
        p for p in build_dir.rglob("*.so*")
        if p.is_file() and p.suffix != ".cpp"
    )
    # Drop anything that isn't a real shared library (e.g. text files
    # named *.so* under config dirs).  We check via the SONAME/NEEDED
    # markers — but reading ELF for every candidate is overkill.  Instead
    # restrict to well-known dirs and accept anything that matches the
    # libs we know about.
    interesting: list[Path] = []
    for cand in candidates:
        name = cand.name
        if name.startswith("libGLEW") or name.startswith("libglfw"):
            interesting.append(cand)

    for src in interesting:
        dst = target_dir / src.name
        # For versioned files (.so.2.2.0) we copy the real file as-is
        # AND also place a copy under the SONAME name if the SONAME
        # differs from the filename.  This way the dynamic loader
        # resolves DT_NEEDED ``libGLEW.so.2.2`` either way.
        try:
            # follow_symlinks=False preserves the symlink chain
            # produced by the GLEW/glfw build (libGLEW.so ->
            # libGLEW.so.2.2 -> libGLEW.so.2.2.0) instead of
            # duplicating the same file content twice.
            shutil.copy2(src, dst, follow_symlinks=False)
            copied.append(dst)
        except OSError as exc:
            warnings.warn(
                f"EVOGYM_BUILD_CPP: could not copy bundled library "
                f"{src} -> {dst}: {exc!r}",
                stacklevel=2,
            )
            continue

        # If the file is the real versioned file (e.g. libGLEW.so.2.2.0)
        # we ALSO want a sibling named after the SONAME (libGLEW.so.2.2)
        # so the loader's DT_NEEDED lookup always finds it.  Detect by
        # checking whether the file's SONAME differs from its filename.
        if dst.exists():
            soname = _read_soname(dst)
            if soname and soname != dst.name:
                soname_dst = target_dir / soname
                if not soname_dst.exists():
                    try:
                        # Symlink first; fall back to copy.
                        os.symlink(dst.name, soname_dst)
                        copied.append(soname_dst)
                    except OSError:
                        try:
                            shutil.copy2(dst, soname_dst)
                            copied.append(soname_dst)
                        except OSError as exc:
                            warnings.warn(
                                f"EVOGYM_BUILD_CPP: could not create "
                                f"soname sibling {soname_dst}: {exc!r}",
                                stacklevel=2,
                            )
    return copied


def _read_soname(path: Path) -> str | None:
    """Return the SONAME embedded in ``path`` (an ELF shared object).

    Uses ``objdump -p`` because we don't want to depend on readelf
    being installed.  Returns ``None`` if the SONAME can't be found.
    """
    try:
        out = subprocess.run(
            ["objdump", "-p", str(path)],
            check=True, capture_output=True, text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in out.splitlines():
        # GNU objdump prints: "  SONAME               libGLEW.so.2.2"
        if "SONAME" in line:
            parts = line.split()
            if len(parts) >= 2:
                return parts[-1]
    return None


class _BuildPy(_build_py):
    """Custom ``build_py`` that copies the built .so into the package tree."""

    def run(self) -> None:  # type: ignore[override]
        # Call the base implementation first so setuptools does its normal
        # file-copying work.  The C++ build is layered on top.
        super().run()

        if not _env_truthy("EVOGYM_BUILD_CPP"):
            # User explicitly opted out of the C++ build.  Remove any
            # stale .so left over from a previous EVOGYM_BUILD_CPP=ON run
            # so the package really is pure-Python.
            pkg_dir = PROJECT_ROOT / "evogym"
            for stale in pkg_dir.glob("simulator_cpp*.so"):
                stale.unlink()
                _log(f"removed stale {stale.name}")
            return

        _log("EVOGYM_BUILD_CPP is set; attempting the C++ build")
        build_dir = PROJECT_ROOT / "build" / "simulator_cpp"
        so_src = _build_cpp_extension(build_dir)
        if so_src is None:
            return

        # Copy the .so into evogym/ in the source tree so
        # setuptools' find_packages() picks the .so up as a module of evogym.
        target_dir = PROJECT_ROOT / "evogym"
        target_dir.mkdir(parents=True, exist_ok=True)
        so_dst = target_dir / so_src.name
        shutil.copy2(so_src, so_dst)
        _log(f"copied {so_src.name} into {target_dir}")

        # If a previous build left an older artifact, clean it up so we
        # don't ship stale binaries alongside fresh ones.
        for stale in target_dir.glob("simulator_cpp*.so"):
            if stale != so_dst:
                stale.unlink()

        # Bundle any .so files FetchContent produced into the package
        # directory so the extension is self-contained.  The build dir
        # is intentionally NOT cleaned up: it must survive across
        # reinstalls so a follow-up build can re-locate the bundled
        # libs (and so a user who deletes evogym/libGLEW*.so can
        # reinstall to get them back).  CMake's $ORIGIN rpath (set in
        # the top-level CMakeLists.txt) makes the loader find sibling
        # .so files at import time.
        bundled = _bundle_runtime_libs(build_dir, target_dir)
        if bundled:
            names = ", ".join(p.name for p in bundled)
            _log(f"bundled runtime libs into {target_dir}: {names}")
        else:
            warnings.warn(
                "EVOGYM_BUILD_CPP: no bundled GLEW/glfw .so files found "
                f"under {build_dir}. The extension may fail to import "
                "with libGLEW.so.2.2: cannot open shared object file "
                "unless libGLEW is installed system-wide.  Delete "
                "build/ and reinstall to force re-fetch.",
                stacklevel=2,
            )


# Register the custom build_py so it gets called by setuptools' build flow.
# Note: in editable installs, setuptools >=64 wraps custom build_py in a
# try/except and emits a deprecation warning rather than calling us.  In
# practice the custom command still runs in the standard build path used
# by `pip install .` (non-editable) and `pip install -e .` for older
# setuptools versions.
CMDCLASS = {"build_py": _BuildPy}


setup(cmdclass=CMDCLASS)
