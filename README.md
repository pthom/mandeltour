# mandeltour

A guided tour of the Mandelbrot set, down to a zoom of 10^28, with a story at each view.

The Sun King tour plays when the app opens. Zoom and drag to explore on your own, or pick another tour.

## Run it

With [uv](https://docs.astral.sh/uv/):

```
uvx mandeltour
```

uv downloads Python and the package, then opens the app.

Without uv: `pip install mandeltour`, then `mandeltour`.

## In a browser

The same program runs in a browser, on [Pyodide](https://pyodide.org): [the tour on its own page](https://imgui-bundle.pages.dev/mandeltour/). There, the GPU draws the tour at 60 frames per second. On the desktop, the CPU draws it, with C++ on all the cores.

## Hack it

```
git clone https://github.com/pthom/mandeltour
cd mandeltour
uv run mandeltour
```

Edit the files, then run it again. A C++ compiler is needed: the C++ strategies compile `mandel_kernels.cpp` at the first run.

The code, in `src/mandeltour/tour/`:

- `mandelbrot_engines.py`: the tour: its interface, the tours and their texts, the four strategies, and their explanations.
- `mandel_kernels.cpp`: the C++ loops, plain and with perturbation (the deep zoom).

The browser's own files are there too: `mandel_webgl.py` (the tour on the GPU, with WebGL), `mandel_web_workers.py` and `mandel_workers.js` (all the cores, as Web Workers).

`src/mandeltour/app.py` only runs the tour.

## Where it comes from

The tour is part of [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle), and is written there. This package holds a copy of its files (`src/mandeltour/tour/`, with the bundle's commit in `SYNCED_FROM`), and the C++ kernels compiled for each platform.
