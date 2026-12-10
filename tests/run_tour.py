"""Runs mandeltour: plays the tour, opens the explanations, the facts and the advanced panel, then quits. Checks that the
tour drew on the GPU, loaded the wheel's kernels, and keeps my places in the user's settings folder.

    uv run --python 3.13 --with dist/mandeltour-<version>-<tag>.whl python tests/run_tour.py

A fake PyPI answers with a newer version: the window then tells it.
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

os.environ.setdefault("HELLOIMGUI_TEST_HIDDEN_WINDOWS", "1")
from mandeltour import app  # noqa: E402
import mandelbrot_engines as tour  # noqa: E402  (app put the tour's folder on sys.path)
from imgui_bundle import hello_imgui  # noqa: E402

PLAY_SECONDS = 8.0  # the tour plays this long, then each panel shows for a second
PANELS = [lambda state: setattr(state, "notes_open", True),  # the explanations, beside the picture
          lambda state: setattr(state, "notes_open", False),
          lambda state: setattr(state, "facts_open", True),  # the facts, with their pictures
          lambda state: setattr(state, "facts_open", False),
          lambda state: setattr(state, "advanced_open", True)]


class FakePyPI(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        data = json.dumps({"info": {"version": "9.9.9"}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 (the base class's name)
        pass


class Test:
    started_at = 0.0
    panels_shown = 0
    frames = 0
    gpu_frames = 0  # the frames whose picture the GPU drew
    outcome: dict[str, Any] = {}


def gui() -> None:
    run_gui()
    Test.frames += 1
    now = time.time()
    if not Test.started_at:
        Test.started_at = now
    elapsed = now - Test.started_at
    state = tour.STATE
    assert state is not None  # created by the tour's first frame
    Test.gpu_frames += state.on_gpu
    if Test.panels_shown < len(PANELS) and elapsed > PLAY_SECONDS + Test.panels_shown:
        PANELS[Test.panels_shown](state)
        Test.panels_shown += 1
    elif elapsed > PLAY_SECONDS + len(PANELS) + 1:
        Test.outcome = {"frames": Test.frames, "gpu_frames": Test.gpu_frames, "engine": state.engine.name, "views_reached": state.stop,
                        "kernels": getattr(tour.KERNELS, "_name", None), "my_places": str(tour.MY_PLACES_FILE),
                        "newer_version": app.NewerVersion.text}
        hello_imgui.get_runner_params().app_shall_exit = True


server = ThreadingHTTPServer(("127.0.0.1", 0), FakePyPI)
threading.Thread(target=server.serve_forever, daemon=True).start()
app.PYPI_URL = f"http://127.0.0.1:{server.server_address[1]}/pypi/mandeltour/json"
run_gui, app.gui = app.gui, gui
app.INI_FILENAME = "mandeltour_test.ini"
app.main()
settings = Path(hello_imgui.ini_folder_location(hello_imgui.IniFolderType.app_user_config_folder))
(settings / app.INI_FILENAME).unlink(missing_ok=True)
print(json.dumps(Test.outcome, indent=1))
ok = ("mandel_kernels_prebuilt" in str(Test.outcome.get("kernels"))  # the wheel's kernels: nothing compiled
      and Test.outcome.get("gpu_frames", 0) > 0  # PyOpenGL and the shader work
      and (Test.outcome.get("views_reached") or 0) >= 1  # the tour played past its first view
      and Test.outcome.get("my_places", "").startswith(str(settings))
      and "9.9.9" in Test.outcome.get("newer_version", ""))
print("OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
