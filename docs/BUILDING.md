# Building Mesh Mix-S2C

For people who want to build the app or work on the engine. To only use it, start with the [README](../README.md).

**Getting the code:** download only the latest version, not the whole history:

```
git clone --depth 1 https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C
```

The current files are about 12 MB. The full history is about 120 MB, because it still contains large test files that were removed later, so a plain `git clone` downloads far more than you need. If you only want to use the app, download it from the [Releases page](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases/latest) instead; no cloning needed.

All three versions share the conversion engine in `engine/`. The version number lives in `VERSION`.

## macOS

Needs macOS 14 or newer on Apple silicon, the Xcode command line tools and Python 3.14.

```
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
./build.sh            # builds dist/Mesh Mix-S2C.app (Swift app + bundled engine)
./build.sh --install  # also copies it to /Applications
./build.sh --zip      # also makes the release download
```

## Windows and Linux

One Qt (PySide6) app in `desktop/` builds both. Needs Python 3.14; Windows also needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the installer.

```
python3.14 -m venv .venv                       # Windows: py -3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt -r desktop/requirements.txt
.venv/bin/python desktop/build.py               # Windows: .venv\Scripts\python desktop\build.py
```

This builds `dist-desktop/ManifoldMeshMix/` (the app with its engine; hidden names like this one stay as they were so settings and updates carry over) and the installer (Windows) or AppImage (Linux). To run the app straight from the source code: `.venv/bin/python -m mmm_app` inside `desktop/`.

## Releases

Pushing a tag such as `v2.0.1` (matching `VERSION`), or running the workflow with **publish** ticked on `main`, makes GitHub Actions build and test all three versions and publish a release with their downloads and `SHA256SUMS.txt`, which the apps' updaters use. Every push runs the same builds and tests (`.github/workflows/build.yml`).

## Where things are

- `engine/mmm/` and `engine/mms2c/`: the Python conversion engine (OpenCASCADE via OCP): Manifold Mesh Mix's, and what came from stl2curves together with the merged pipeline (`engine/mms2c/merged.py`). Run it directly with `.venv/bin/python engine/mmm_engine.py convert part.stl --preset auto`.
- `app/Sources/`: the SwiftUI Mac app. `app/Tests/update_test.py` tests its self-update.
- `fusion_addin/MeshMixS2C/`: the Autodesk Fusion add-in (MIT), bundled in the Mac and Windows apps, which can install it (`app/Sources/FusionAddin.swift`, `desktop/mmm_app/fusion_addin.py`).
- `desktop/mmm_app/`: the Windows/Linux app; `desktop/packaging/`: its installer and AppImage files; `desktop/tests/`: unit tests, the scripted self-test checker and update tests.
- `freecad_addon/MeshMixS2C/`: the FreeCAD add-on, which runs the installed app's engine; the Windows/Linux app installs it (`desktop/mmm_app/freecad_addon.py`).
- `tests/`: test-model generator (`make_models.py`, creates `tests/models/`), test suite (`run_suite.py`, with `render.py` for its pictures), `measure_detail.py`, which measures how closely a STEP file follows its mesh, the engine's unit tests (`tests/engine/`) and a smoke test of the merged engine (`smoke_merged.py`).
- `tools/`: the icon and logo makers, and `tools/diagnostics/`, one-off scripts kept from past investigations.

## How the engine works (short version)

- **Merged engine** (`engine/mms2c/merged.py`), for Auto and CAD: stl2curves' front end mends the mesh and finds screw threads, fillets, radii at their design size, freeform patches and pipes along curved edges. A thread whose numbers read clean (axis, lead, profile, ends) is taken out of the mesh, the rest of the part is converted without it, and the thread is put back into the finished solid from its numbers: one face for each piece of its profile, checked against the mesh (`engine/mms2c/placed.py`). Everything else found becomes a region with a locked surface in the segmentation below, which covers what's left; then the steps below carry on. Before faces are built, surfaces are settled with each other (`engine/mmm/regular.py`: directions that agree made one, levels shared, fillets and cones made to touch their neighbours exactly), and pieces of one surface are pooled back into it (`cad.py`, `_pool_pieces`). The descriptions below come from Manifold Mesh Mix's engine (`engine/mmm/`), which also does Smooth alone.
- **Mesh check** (`engine/mmm/meshcheck.py`): runs on every part before converting. Each problem has its own detector (zero-volume pieces and coincident opposite sheets for internal walls, union-find over corner fans for pinched points, a uniform grid with exact triangle–triangle tests for self-intersections, Manifold booleans for overlapping pieces) and is fixed in an order where each fix makes the next one easier. MeshFix repairs crossing surfaces, but its result is compared with the original patch by patch, using winding numbers to tell inside from outside, and only kept where no material is added or removed. A second pass (`verify_bodies`) checks the fixed mesh again without fixing anything; the engine's `fix` command saves the fixed mesh.

- **CAD:** the mesh is segmented by region growing with robust, area-weighted fits of planes, cylinders, cones, spheres and tori. Simpler surface types are preferred, and fits are checked between mesh vertices, not just at them, within the mesh's own faceting (measured from its curved areas; shallow creases don't count). Coarse cylinders made of a few long facets (typical of OpenSCAD) are recognised from the edges that run along them.
  - **Swept surfaces** (`engine/mmm/sweep.py`): leftover areas are tested for a motion that leaves them unchanged: a straight pull (extrusions, straight gear teeth), a turn about an axis, a screw motion (helical teeth, worm threads, treads) or a screw that also shrinks (tapered bevel-gear teeth). The motion comes from the surface normals, which are all square to it (Pottmann & Randrup); the profile is then fitted once and swept. **Fillets along curved edges** (`engine/mmm/fillet.py`) become one pipe surface around the measured spine instead of the many small tori and cylinders the segmenter cuts them into. A new surface is only kept where it is no worse than what it replaces.
  - **Clean borders:** jagged borders between regions are straightened by a minimum cut through the triangles that fit both surfaces, then smoothed; slivers left behind join their neighbours, and a border move that would leave a strip narrower than two tolerances is skipped. Edge curves are checked so they never fold back.
  - What's left is split into height-field patches and fitted with trimmed B-splines. Edges are fitted curves shared by both faces; wrap-around faces get proper seams and poles. Before the shape is accepted, its faces are written to STEP and read back, and faces that come back broken are built again.
- **Smooth:** a quick look finds flats and whole cylinders, cones, spheres and rings, and builds them as such (`engine/mmm/quicksweep.py`, `smoothborder.py`). The rest is covered by smooth patches that end at them: first a net with few irregular points is tried (`engine/mmm/calmnet.py`), so that a sculpture comes out in a few large faces where its shape allows it; else a quad remesh (Instant Meshes, with a decimate → Manifold-clean → quad-split fallback), then Catmull–Clark-style bicubic patches (Loop–Schaefer ACC) least-squares fitted to the mesh. Regular patch areas are then merged into large B-spline faces.
- **Shape check against the mesh** (`engine/mmm/fidelity.py`): every result is tessellated again (finer than the fit tolerance) and compared with the mesh both ways: exact point-to-triangle distances from evenly spread points on the mesh to the shape (missing material, dents) and from the shape to the mesh (bulges, flaps), plus the direction the surface faces at each point (wrinkles keep close to the mesh but tilt it). A result follows the mesh when 99% of its surface is within 3 tolerances, 99.9% within 8, and almost none faces the wrong way. Each kind of mesh has its own rules, picked by measuring the mesh (`mesh_kind`): **clean** meshes are judged as they are; **coarse** ones (an OpenSCAD 16-sided circle) get a tolerance as large as their own faceting; **scans** get a tolerance as large as their noise, and only whole patches facing the wrong way count, not single noisy points. Each verdict has a certainty: near a limit, or with a spot further off than the mesh's coarseness explains, a finer second check decides, and Auto tries the other method too and keeps the closer result. The CAD builder uses the same measure face by face: a face that strays is fitted again as a freeform face, and a freeform face that still strays becomes flat faces made from its own triangles. The pipeline uses it to choose between methods: one that follows the mesh beats one that is merely valid, and when nothing smooth follows a small mesh (up to 20,000 triangles), it is saved with flat faces exactly like the mesh.
- Every result is checked with OpenCASCADE's shape analyzer before it's written, and the saved file is read back and checked again. When that finds problems, `engine/mmm/repair.py` opens the saved file and saves it again (as a CAD program would), then tries shape healing and sewing, keeping each step only if the file reads back better with the same volume. If problems remain, the broken parts are converted again another way (`convert_alt` in `pipeline.py`). The STEP file also stores each edge's 2D curve on its faces, so CAD programs rebuild every face exactly as it was checked (the test suite reads each file back and compares volumes).
