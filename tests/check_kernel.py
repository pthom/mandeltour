"""Checks the C++ kernels of an installed wheel: they load, and draw a small Mandelbrot set right. No window.

    python tests/check_kernel.py
"""
import ctypes
import sys
from importlib.resources import files

import numpy as np

WIDTH, HEIGHT, MAX_ITER = 64, 48, 100
D, I, PTR = ctypes.c_double, ctypes.c_int, ctypes.c_void_p


def main() -> None:
    tour = files("mandeltour") / "tour"
    name = "mandel_kernels_prebuilt" + (".dll" if sys.platform == "win32" else ".so")
    kernels = ctypes.CDLL(str(tour / name))
    pixel = 3.0 / WIDTH
    x0, y0 = -2.25 + pixel / 2, HEIGHT / 2 * pixel - pixel / 2  # the center of the top left pixel
    count = np.zeros((HEIGHT, WIDTH), dtype=np.int32)
    size2 = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
    kernels.mandel_double(D(x0), D(y0), D(pixel), WIDTH, HEIGHT, 0, HEIGHT, MAX_ITER,
                          count.ctypes.data_as(PTR), size2.ctypes.data_as(PTR))
    in_set = (count == MAX_ITER).mean()
    print(f"mandel_double: {in_set:.0%} of the pixels in the set, corner {count[0, 0]} iterations")
    assert 0.1 < in_set < 0.4 and count[0, 0] < 5, "not a Mandelbrot set"
    print("OK")


if __name__ == "__main__":
    main()
