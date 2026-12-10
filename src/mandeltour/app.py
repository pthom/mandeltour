"""mandeltour: the guided tour of the Mandelbrot set of Dear ImGui Bundle, on the desktop.

The tour's files are in tour/, copied from the bundle (tour/SYNCED_FROM tells its commit): this file only runs them.
"""
import ctypes
import json
import sys
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).parent
TOUR = HERE / "tour"
DOCK_ICON = HERE / "assets" / "dock_icon.png"  # macOS: with the margin of Apple's grid (make_icon.py)
PYPI_URL = "https://pypi.org/pypi/mandeltour/json"  # its latest version: a newer one is told at the window's corner
INI_FILENAME = "mandeltour.ini"  # the window's settings, in the user's settings folder
MY_PLACES_FILENAME = "mandeltour_my_places.json"  # the places the user adds, in the same folder

sys.path.insert(0, str(TOUR))  # the tour imports its modules by their names: mandel_webgl...
import mandelbrot_engines as tour  # noqa: E402
from imgui_bundle import ImVec2, hello_imgui, imgui, immapp  # noqa: E402
from mandeltour.fit_window import fit_window  # noqa: E402


class NewerVersion:
    """The check for a newer mandeltour on PyPI, in the background. Silent when PyPI does not answer."""
    download: immapp.Download | None = None
    text = ""  # "mandeltour 0.2.0 is out: uvx mandeltour@latest", once known


def as_numbers(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split(".") if part.isdigit())


def follow_newer_version() -> None:
    if NewerVersion.download is None or not NewerVersion.download.done:
        return
    if not NewerVersion.download.error:
        try:
            latest = str(json.loads(NewerVersion.download.data)["info"]["version"])
            if as_numbers(latest) > as_numbers(version("mandeltour")):
                NewerVersion.text = f"mandeltour {latest} is out: uvx mandeltour@latest"
                print(NewerVersion.text, flush=True)
        except (ValueError, KeyError, TypeError):
            pass
    NewerVersion.download = None


def newer_version_note() -> None:
    """At the window's top right corner, above the tour (its player's bar is at the bottom)"""
    if not NewerVersion.text:
        return
    viewport = imgui.get_main_viewport()
    corner = ImVec2(viewport.work_pos.x + viewport.work_size.x, viewport.work_pos.y)
    imgui.set_next_window_pos(corner, imgui.Cond_.always, ImVec2(1.0, 0.0))
    flags = (imgui.WindowFlags_.no_decoration | imgui.WindowFlags_.always_auto_resize
             | imgui.WindowFlags_.no_focus_on_appearing | imgui.WindowFlags_.no_nav)
    imgui.begin("##newer version", None, flags)
    imgui.text(NewerVersion.text)
    imgui.end()


def gui() -> None:
    fit_window()  # a window bigger than the screen opens maximized
    if NewerVersion.download is None and not NewerVersion.text:
        NewerVersion.download = immapp.start_download(PYPI_URL)
    tour.gui()
    follow_newer_version()
    newer_version_note()


def keep_my_places_in_user_folder() -> None:
    """The tour keeps the places the user adds beside its file: in a package, that is site-packages, which an
    upgrade replaces. They go to the user's settings folder instead."""
    folder = Path(hello_imgui.ini_folder_location(hello_imgui.IniFolderType.app_user_config_folder))
    tour.MY_PLACES_FILE = folder / MY_PLACES_FILENAME
    tour.load_places()


def set_macos_dock_icon() -> None:
    """macOS: the icon in the Dock and in Cmd-Tab. A window has no icon of its own there, so hello_imgui's icon.png
    shows nowhere: AppKit gets DOCK_ICON here, through the Objective-C runtime."""
    objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
    ctypes.cdll.LoadLibrary("/System/Library/Frameworks/AppKit.framework/AppKit")
    objc.objc_getClass.restype = objc.sel_registerName.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = objc.sel_registerName.argtypes = [ctypes.c_char_p]

    def send(receiver: int, selector: bytes, argument: int | bytes | None = None) -> int:
        argument_type = ctypes.c_char_p if isinstance(argument, bytes) else ctypes.c_void_p
        objc.objc_msgSend.restype = ctypes.c_void_p
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + ([argument_type] if argument else [])
        arguments = [argument] if argument else []
        return objc.objc_msgSend(receiver, objc.sel_registerName(selector), *arguments)  # type: ignore[no-any-return]

    path = send(objc.objc_getClass(b"NSString"), b"stringWithUTF8String:", str(DOCK_ICON).encode())
    image = send(send(objc.objc_getClass(b"NSImage"), b"alloc"), b"initWithContentsOfFile:", path)
    application = send(objc.objc_getClass(b"NSApplication"), b"sharedApplication")
    if image:
        send(application, b"setApplicationIconImage:", image)


def main() -> None:
    """The tour's own main() (tour/mandelbrot_engines.py: keep them alike at each sync), with mandeltour's settings
    folder and icons"""
    keep_my_places_in_user_folder()
    hello_imgui.add_assets_search_path(str(HERE / "assets"))  # its app_settings/icon.png: the window's icon
    params = hello_imgui.RunnerParams()
    params.callbacks.show_gui = gui
    params.callbacks.default_icon_font = hello_imgui.DefaultIconFont.font_awesome6
    params.callbacks.setup_imgui_style = tour.tuned_theme
    if sys.platform == "darwin":
        params.callbacks.post_init = set_macos_dock_icon
    params.app_window_params.window_title = "A guided tour of the Mandelbrot set"
    params.app_window_params.window_geometry.size = (1500, 900)
    params.app_window_params.window_geometry.position_mode = hello_imgui.WindowPositionMode.monitor_center
    params.app_window_params.restore_previous_geometry = True  # the last size and place, in the ini
    params.ini_folder_type = hello_imgui.IniFolderType.app_user_config_folder  # never where the command was typed
    params.ini_filename = INI_FILENAME
    immapp.run(params, immapp.AddOnsParams(with_markdown=True, with_latex=True))


if __name__ == "__main__":
    main()
