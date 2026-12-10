"""A window bigger than its screen's work area opens maximized, with its title bar visible.

hello_imgui (in imgui-bundle 1.93.101) fits only the window's content to the screen: its title bar can end above the
screen. Call fit_window() from gui(): before the window shows, a window too big gets a size that fits (for "Restore
down"), then it is maximized once shown. It talks to the GLFW library that hello_imgui uses (a shared library in the
imgui-bundle wheel).
"""
import ctypes
import os

from imgui_bundle import hello_imgui, imgui

FRAME_TO_CHECK = 3  # after hello_imgui's resize for the DPI (frame 2), before it shows the window (frame 4)
FRAME_TO_MAXIMIZE = 5  # once shown: Windows keeps the size it had then for "Restore down"
RESTORED_SIZE_RATIO = 0.8  # "Restore down" gives a window this part of the work area, centered
GLFW_PLATFORM_WAYLAND = 0x00060003  # Wayland gives no window position: the title bar test is skipped there

_glfw = ctypes.CDLL(os.environ["PYGLFW_LIBRARY"])  # set by `import imgui_bundle`
_glfw.glfwGetMonitors.restype = ctypes.POINTER(ctypes.c_void_p)
_glfw.glfwGetMonitors.argtypes = [ctypes.POINTER(ctypes.c_int)]
for _name in ("glfwGetMonitorWorkarea", "glfwGetWindowFrameSize"):
    getattr(_glfw, _name).argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_int)] * 4
for _name in ("glfwGetWindowPos", "glfwGetWindowSize"):
    getattr(_glfw, _name).argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_int)] * 2
for _name in ("glfwSetWindowPos", "glfwSetWindowSize"):
    getattr(_glfw, _name).argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
_glfw.glfwMaximizeWindow.argtypes = [ctypes.c_void_p]
_glfw.glfwGetPlatform.restype = ctypes.c_int


class _State:
    maximize_when_shown = False


def _ints(function, *arguments) -> list[int]:  # type: ignore[no-untyped-def]
    """Calls a GLFW getter whose last arguments are int pointers, and returns their values"""
    n = len(function.argtypes) - len(arguments)
    values = [ctypes.c_int() for _ in range(n)]
    function(*arguments, *map(ctypes.byref, values))
    return [v.value for v in values]


def _work_area_under(x: int, y: int) -> list[int]:
    """The work area (x, y, w, h) of the monitor under this point, else of the primary monitor"""
    count = ctypes.c_int()
    monitors = _glfw.glfwGetMonitors(ctypes.byref(count))
    areas = [_ints(_glfw.glfwGetMonitorWorkarea, monitors[i]) for i in range(count.value)]
    for ax, ay, aw, ah in areas:
        if ax <= x < ax + aw and ay <= y < ay + ah:
            return [ax, ay, aw, ah]
    return areas[0]


def fit_window() -> None:
    frame = imgui.get_frame_count()
    window = hello_imgui.get_glfw_window_address()  # type: ignore[attr-defined]  # missing from the 1.93.101 stubs
    if frame == FRAME_TO_MAXIMIZE and _State.maximize_when_shown:
        _glfw.glfwMaximizeWindow(window)
    if frame != FRAME_TO_CHECK:
        return
    x, y = _ints(_glfw.glfwGetWindowPos, window)
    width, height = _ints(_glfw.glfwGetWindowSize, window)
    left, top, right, bottom = _ints(_glfw.glfwGetWindowFrameSize, window)
    work_x, work_y, work_width, work_height = _work_area_under(x + width // 2, y + height // 2)
    too_wide = width + left + right > work_width
    too_tall = height + top + bottom > work_height
    title_bar_hidden = y - top < work_y and _glfw.glfwGetPlatform() != GLFW_PLATFORM_WAYLAND
    if too_wide or too_tall or title_bar_hidden:
        restored_width, restored_height = int(work_width * RESTORED_SIZE_RATIO), int(work_height * RESTORED_SIZE_RATIO)
        _glfw.glfwSetWindowSize(window, restored_width - left - right, restored_height - top - bottom)
        _glfw.glfwSetWindowPos(window, work_x + (work_width - restored_width) // 2 + left,
                               work_y + (work_height - restored_height) // 2 + top)
        _State.maximize_when_shown = True
