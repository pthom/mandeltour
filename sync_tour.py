"""Copies the guided tour's files from Dear ImGui Bundle into src/mandeltour/tour/, at one commit of the bundle.

    python sync_tour.py [BUNDLE_FOLDER] [COMMIT]
    BUNDLE_FOLDER: a clone of imgui_bundle (default: ../../imgui_bundle, beside _Explorables)
    COMMIT: the bundle's commit to copy from (default: HEAD)

The tour is written in the bundle, where the playground runs it in a browser: never edit the copy. The commit it came
from goes to tour/SYNCED_FROM.
"""
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).parent
TOUR = HERE / "src" / "mandeltour" / "tour"
TOUR_IN_BUNDLE = "bindings/imgui_bundle/demos_python/playground/examples/explorables/mandeltour"
BROWSER_ONLY = {"manifest.json", "tour_kernels.wasm", "tour_kernels_standalone.wasm"}  # the playground's own files
AUTHOR_ONLY = {"promote_places.py", "promote_issue.py"}  # the author's tools, which edit tours.json in the bundle


def git(bundle: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(bundle), *args], check=True, capture_output=True).stdout


def main() -> None:
    bundle = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "imgui_bundle"
    commit = git(bundle, "rev-parse", sys.argv[2] if len(sys.argv) > 2 else "HEAD").decode().strip()
    archive = tarfile.open(fileobj=io.BytesIO(git(bundle, "archive", commit, TOUR_IN_BUNDLE)))
    shutil.rmtree(TOUR, ignore_errors=True)
    TOUR.mkdir(parents=True)
    for member in archive.getmembers():
        name = Path(member.name).name
        if member.isfile() and name not in BROWSER_ONLY | AUTHOR_ONLY:
            (TOUR / name).write_bytes(archive.extractfile(member).read())  # type: ignore[union-attr]
    (TOUR / "SYNCED_FROM").write_text(f"{commit}\n")
    on_remote = git(bundle, "branch", "-r", "--contains", commit).strip()
    print(f"Synced {len(list(TOUR.iterdir())) - 1} files from imgui_bundle {commit[:8]}")
    if not on_remote:
        print("Warning: that commit is on no remote branch: push the bundle before releasing.")


if __name__ == "__main__":
    main()
