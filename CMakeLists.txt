# Top-level CMakeLists for evogym-py313.
#
# The actual C++ source lives in evogym/simulator/. We declare a sub-build
# there that produces the simulator_cpp Python module. This file is invoked
# both by scikit-build-core (when the user opts in via scikit-build-core
# directly) and by setup.py (which calls `cmake` manually) when the
# EVOGYM_BUILD_CPP environment variable is set.
cmake_minimum_required(VERSION 3.18)

project(evogym_py313 LANGUAGES CXX)

# Only build if the user explicitly opted in. Build is OPT-IN because:
#  * the C++ extension pulls in glfw/glew and OpenGL system libraries that
#    may not be present on every machine;
#  * the Python-only API (EvoWorld, sample_robot, etc.) works fine without it.
if(NOT DEFINED EVOGYM_BUILD_CPP)
    set(EVOGYM_BUILD_CPP OFF CACHE BOOL "Build the C++ simulator extension")
endif()

if(NOT EVOGYM_BUILD_CPP)
    message(STATUS "evogym-py313: skipping C++ simulator build (set -DEVOGYM_BUILD_CPP=ON to enable)")
    return()
endif()

# Modern C++17 (the upstream C++ still compiles fine on 17).
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# Make the produced Python extension resolve sibling .so files
# (libGLEW.so.2.2, etc.) from its own install/load directory.
# `$ORIGIN` is the dynamic-linker token for the directory containing
# the binary being loaded, so it works regardless of where the user
# installs the package. We set both BUILD_RPATH (used during the
# local build) and INSTALL_RPATH (used for installed artifacts),
# and force BUILD_WITH_INSTALL_RPATH so the build-tree binary
# embeds the same rpath as the install-tree one.
set(CMAKE_INSTALL_RPATH "$ORIGIN")
set(CMAKE_BUILD_RPATH "$ORIGIN")
set(CMAKE_BUILD_WITH_INSTALL_RPATH TRUE)
set(CMAKE_SKIP_BUILD_RPATH FALSE)

include(FetchContent)

# ---- pybind11 (config mode, comes from the active Python environment) ----
set(PYBIND11_FINDPYTHON ON)
find_package(pybind11 CONFIG REQUIRED)

# ---- Eigen (header-only; always fetched because there's no reliable
#      system package on every distro, and the upstream fork dropped the
#      vendored copy) ----
FetchContent_Declare(
    eigen
    URL https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.gz
    URL_HASH SHA256=8586084f71f9bde545ee7fa6d00288b264a2b7ac3607b974e54d13e7162c1c72
)
FetchContent_MakeAvailable(eigen)

# ---- GLEW (OpenGL Extension Wrangler) ----
# find_package(GLEW) succeeds when glew-devel (Fedora) / libglew-dev
# (Debian) is installed; otherwise we fetch & build it from source.
set(_EVOGYM_GLEW_OK FALSE)
find_package(GLEW QUIET)
if(GLEW_FOUND AND TARGET GLEW::GLEW)
    # System GLEW is usable. Provide a `glew` alias for the sub-project.
    if(NOT TARGET glew)
        add_library(glew ALIAS GLEW::GLEW)
    endif()
    set(_EVOGYM_GLEW_OK TRUE)
endif()

if(NOT _EVOGYM_GLEW_OK)
    message(STATUS "evogym-py313: GLEW not usable; fetching glew 2.2.0")
    set(GLEW_BUILD_DOCS OFF CACHE BOOL "" FORCE)
    set(BUILD_UTILS OFF CACHE BOOL "" FORCE)
    # GLEW's CMakeLists.txt lives under build/cmake/ inside the tarball.
    FetchContent_Declare(
        glew
        URL https://github.com/nigels-com/glew/releases/download/glew-2.2.0/glew-2.2.0.tgz
        URL_HASH SHA256=d4fc82893cfb00109578d0a1a2337fb8ca335b3ceccf97b97e5cc7f08e4353e1
        SOURCE_SUBDIR build/cmake
    )
    FetchContent_MakeAvailable(glew)
    # glew's CMakeLists only sets INTERFACE include dirs inside its
    # install block, which is skipped for in-source builds.  Set them
    # explicitly so the sub-project can pick up GL/glew.h.
    foreach(t glew glew_s)
        if(TARGET ${t})
            target_include_directories(${t}
                SYSTEM INTERFACE
                    "$<BUILD_INTERFACE:${glew_SOURCE_DIR}/include>"
            )
        endif()
    endforeach()
    if(NOT TARGET glew AND TARGET glew_s)
        add_library(glew ALIAS glew_s)
    endif()
endif()

# ---- GLFW (windowing / input) ----
# find_package(glfw3) can be unreliable: some distros ship a config
# package that points at a missing library file. Probe for an actual
# library file before trusting the config package. If neither is
# available, fall back to FetchContent.
#
# By default glfw picks X11 on Linux, which requires the libXinerama,
# libXcursor, libXi, libxkb development headers.  Many minimal distros
# lack them, so we force OSMesa (headless) when fetching -- the
# simulator only needs headless GL context creation.
set(_EVOGYM_GLFW_OK FALSE)
find_library(_EVOGYM_GLFW_LIB NAMES glfw3 glfw)
if(_EVOGYM_GLFW_LIB)
    find_package(glfw3 QUIET)
    if(TARGET glfw)
        set(_EVOGYM_GLFW_OK TRUE)
    elseif(TARGET glfw::glfw3)
        if(NOT TARGET glfw)
            add_library(glfw ALIAS glfw::glfw3)
        endif()
        set(_EVOGYM_GLFW_OK TRUE)
    endif()
endif()

if(NOT _EVOGYM_GLFW_OK)
    message(STATUS "evogym-py313: glfw3 not usable; fetching glfw 3.3.8")
    # Force find_package off in case a broken config is lurking.
    set(CMAKE_DISABLE_FIND_PACKAGE_glfw3 TRUE)
    set(GLFW_BUILD_DOCS OFF CACHE BOOL "" FORCE)
    set(GLFW_BUILD_TESTS OFF CACHE BOOL "" FORCE)
    set(GLFW_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
    set(GLFW_INSTALL OFF CACHE BOOL "" FORCE)
    # Force OSMesa (headless) backend on Linux so we don't depend on the
    # full set of X11 development headers.
    if(UNIX AND NOT APPLE)
        set(GLFW_USE_OSMESA ON CACHE BOOL "" FORCE)
    endif()
    FetchContent_Declare(
        glfw
        URL https://github.com/glfw/glfw/releases/download/3.3.8/glfw-3.3.8.zip
        URL_HASH SHA256=4d025083cc4a3dd1f91ab9b9ba4f5807193823e565a5bcf4be202669d9911ea6
    )
    FetchContent_MakeAvailable(glfw)
    # glfw ships its public headers under include/GLFW/ (i.e. glfw3.h is at
    # include/GLFW/glfw3.h) but the upstream EvoGym C++ source uses the
    # un-prefixed spelling `#include "glfw3.h"`.  Add the inner GLFW/
    # directory as a SYSTEM include so both spellings work.
    if(TARGET glfw)
        target_include_directories(glfw
            SYSTEM INTERFACE
                "$<BUILD_INTERFACE:${glfw_SOURCE_DIR}/include/GLFW>"
        )
    endif()
endif()

# Hand off to the existing simulator CMake project. The upstream tree at
# evogym/simulator/CMakeLists.txt expects vendored externals; we override
# the relevant paths here so the user does NOT need a git submodule clone.
set(SIM_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/evogym/simulator)

# Tell the sub-project that Eigen is available globally instead of vendored.
set(EXTERNAL_HEADER ${eigen_SOURCE_DIR} CACHE PATH "Path to Eigen headers")

# The sub-project also expects glfw/glew. We let the system find them, but
# if they're missing we already populated the targets via FetchContent above.
set(EVOGYM_USE_VENDORED_LIBS OFF CACHE BOOL "" FORCE)
add_subdirectory(${SIM_ROOT})

# Ensure the produced .so lands next to the Python package.
set_target_properties(simulator_cpp PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/evogym"
)
