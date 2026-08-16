# CMake project for the EvoGym C++ simulator Python extension.
#
# This file replaces the upstream one which expected vendored externals
# (pybind11, glew, glfw, eigen, tenlib). In the fork we:
#   * use pip-installed pybind11 (passed in via PYBIND11_INCLUDE_DIRS /
#     pybind11_DIR by scikit-build-core),
#   * use Eigen fetched via FetchContent in the parent project,
#   * use system OpenGL/GLU/glfw/glew (installed via dnf / apt / brew).
#     If those are not available, the parent falls back to FetchContent for
#     them too, populating the `glew` and `glfw` targets before we get here.
cmake_minimum_required(VERSION 3.18)

project(simulator_cpp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_SUPPRESS_REGENERATION true)

# OpenGL is always required from the system (libGL / libGLU).
find_package(OpenGL REQUIRED)

# GLEW: prefer system package, otherwise rely on the parent to have
# populated a `glew` target via FetchContent.  We intentionally do NOT use
# REQUIRED so the parent gets a chance to provide the target.
find_package(GLEW QUIET)
if(NOT TARGET glew)
    if(GLEW_FOUND)
        # The system package provides its own target; map the conventional
        # name `glew` to whatever find_package produced.
        if(NOT TARGET GLEW::GLEW)
            add_library(GLEW::GLEW INTERFACE IMPORTED)
            set_target_properties(GLEW::GLEW PROPERTIES
                INTERFACE_INCLUDE_DIRECTORIES "${GLEW_INCLUDE_DIRS}")
            target_link_libraries(GLEW::GLEW INTERFACE "${GLEW_LIBRARIES}")
        endif()
        add_library(glew ALIAS GLEW::GLEW)
    else()
        message(FATAL_ERROR
            "GLEW not found and no `glew` target was provided by the parent.\n"
            "Install glew-devel (Fedora) / libglew-dev (Debian) / glew (brew),\n"
            "or rebuild with EVOGYM_BUILD_CPP=ON from the top-level project\n"
            "which will fall back to fetching GLEW.")
    endif()
endif()

# GLFW: prefer system package (glfw3), otherwise rely on the parent.
find_package(glfw3 QUIET)
if(NOT TARGET glfw)
    if(glfw3_FOUND AND TARGET glfw)
        # Nothing to do; find_package already created `glfw`.
    elseif(glfw3_FOUND)
        # Some distros expose glfw via `glfw::glfw3` instead of `glfw`.
        if(TARGET glfw::glfw3)
            add_library(glfw ALIAS glfw::glfw3)
        else()
            # Last-ditch fallback: synthesize an INTERFACE target from the
            # glfw3 variables CMake populated.
            find_library(GLFW_LIB NAMES glfw glfw3)
            if(NOT GLFW_LIB)
                message(FATAL_ERROR "glfw3 was found but the library path is unknown.")
            endif()
            add_library(glfw INTERFACE)
            target_link_libraries(glfw INTERFACE ${GLFW_LIB})
            target_include_directories(glfw INTERFACE ${GLFW_INCLUDE_DIRS})
        endif()
    else()
        message(FATAL_ERROR
            "glfw not found and no `glfw` target was provided by the parent.\n"
            "Install glfw-devel (Fedora) / libglfw3-dev (Debian) / glfw (brew),\n"
            "or rebuild with EVOGYM_BUILD_CPP=ON from the top-level project\n"
            "which will fall back to fetching GLFW.")
    endif()
endif()

# Tell source files where the project root is, mirroring upstream defines.
add_definitions(-DPROJECT_DIR="${CMAKE_SOURCE_DIR}")
add_definitions(-DGRAPHICS_CODEBASE_SOURCE_DIR="${CMAKE_CURRENT_LIST_DIR}")

# Upstream expects EXTERNAL_HEADER to point at Eigen headers.
if(NOT DEFINED EXTERNAL_HEADER)
    message(FATAL_ERROR
        "EXTERNAL_HEADER must point at the Eigen include directory. "
        "The top-level CMakeLists.txt sets this via FetchContent.")
endif()
include_directories(${EXTERNAL_HEADER})

# Silence noisy platform-specific warnings.
if(UNIX)
    add_definitions(-Wno-format)
endif()
add_definitions(-D_CRT_SECURE_NO_WARNINGS)

# Compile sources.
add_subdirectory(SimulatorCPP)
