"""The tour's main module, tour/mandeltour.py, loaded from its file under another name: its own name is the
package's, so `import mandeltour` would give this package"""
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

TOUR = Path(__file__).parent / "tour"
MODULE_NAME = "mandeltour_tour"


def load_tour() -> ModuleType:
    """The tour's module, loaded once. Its folder goes on sys.path: the tour imports its modules by their names
    (mandel_webgl, mandel_facts...)."""
    if MODULE_NAME in sys.modules:
        return sys.modules[MODULE_NAME]
    sys.path.insert(0, str(TOUR))
    spec = importlib.util.spec_from_file_location(MODULE_NAME, TOUR / "mandeltour.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = module  # before it runs: its dataclasses look their module up there
    spec.loader.exec_module(module)
    return module
