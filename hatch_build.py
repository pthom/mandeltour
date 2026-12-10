"""Builds the wheel with the tour's C++ kernels compiled for this platform: a visitor needs no compiler.

The kernels are loaded with ctypes, not imported: one wheel serves every Python version of a platform
(py3-none-<platform>).
The platform's tag comes from this Python, or from MANDELTOUR_PLATFORM_TAG (e.g. manylinux_2_28_x86_64, in CI).
"""
import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

MACOS_MIN = "14.0"  # as imgui-bundle's wheels: older macOS have no wheel of it anyway


def platform_tag() -> str:
    if os.environ.get("MANDELTOUR_PLATFORM_TAG"):
        return os.environ["MANDELTOUR_PLATFORM_TAG"]
    if sys.platform == "darwin":
        return f"macosx_{MACOS_MIN.replace('.', '_')}_{os.uname().machine}"
    return sysconfig.get_platform().replace("-", "_").replace(".", "_")


def compile_kernel(source: Path, folder: Path) -> Path:
    """The tour's commands (mandelbrot_engines.py, load_kernels()). On macOS, for the oldest system the wheel
    claims."""
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        library = folder / "mandel_kernels_prebuilt.dll"
        command = ["cl", "/O2", "/LD", "/nologo", "/std:c++20", str(source), f"/Fe{library}",
                   f"/Fo{folder / 'mandel_kernels.obj'}"]
    else:
        library = folder / "mandel_kernels_prebuilt.so"
        command = ["c++", "-O3", "-std=c++20", "-shared", "-fPIC", str(source), "-o", str(library)]
        if sys.platform == "darwin":
            command.insert(1, f"-mmacosx-version-min={MACOS_MIN}")
    subprocess.run(command, check=True)
    return library


class KernelBuildHook(BuildHookInterface):  # type: ignore[type-arg]
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        if self.target_name != "wheel":
            return
        root = Path(self.root)
        library = compile_kernel(root / "src/mandeltour/tour/mandel_kernels.cpp", root / "build" / "kernel")
        build_data["force_include"][str(library)] = f"mandeltour/tour/{library.name}"
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{platform_tag()}"
