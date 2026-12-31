<img src="app/Resources/AppIcon-1024.png" alt="Mesh Mix-S2C logo" width="128" align="right">

# Mesh Mix-S2C (formerly Manifold Mesh Mix)

> **Mesh Mix-S2C 2.0 is out: Manifold Mesh Mix and [stl2curves](https://github.com/Duvdivan/stl2curves) are now one converter.**
> The two projects were built separately and turned out to be good at different things. Manifold Mesh Mix had the desktop apps, the mesh check and repair, smooth surfaces for organic shapes and scans, and the check of every result against the mesh. stl2curves, by Duvdivan, had very precise detection of holes, fillets and screw threads, and spots parts that were scaled or drawn in inches so it can snap them back to round sizes. In 2.0 they are one engine: stl2curves finds the features and Manifold Mesh Mix builds and checks the solid.
>
> The project lives in the shared GitHub organization [Mesh-Mix-S2C](https://github.com/Mesh-Mix-S2C), run by both authors, Tuna-The-First and Duvdivan, and stays free and open source (AGPL-3.0).
>
> **Already have Manifold Mesh Mix 1.6?** Click the update button in the app: it finds 2.0 by itself, because GitHub forwards the old address to this one. Your settings carry over.

An app for **macOS, Windows and Linux** that turns 3D-printing meshes (**STL, 3MF, OBJ, PLY**) into **editable STEP files** you can open in Fusion, SolidWorks, FreeCAD or Onshape. The STEP files are made of real CAD surfaces: flat faces, holes and cylinders, cones, spheres, fillets, gear teeth and smooth freeform surfaces. You can select, measure and edit them like a part you modelled yourself.

It's made for real-world files, including messy ones: CAD exports, coarse OpenSCAD models, noisy 3D scans, sculpts and slicer projects. Every mesh is checked and repaired first. Every result is compared with the mesh it came from, so a wrinkled, dented or patchwork shape is never saved when a closer one can be made. Every STEP file is opened again and checked after it is saved.

<a href="https://buymeacoffee.com/tunathefirst"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=TunaTheFirst&button_colour=5F7FFF&font_colour=ffffff&font_family=Poppins&outline_colour=000000&coffee_colour=FFDD00" alt="Buy Me a Coffee" height="40"></a>

## What's new in 3.0

The engine now tries to rebuild the surfaces the designer drew, at the sizes and angles they drew them, instead of anything that merely fits the mesh.

- **Closer to the original design.** Measured on 20 parts drawn at random from the ABC dataset, each compared with the designer's own STEP file:

  | | 2.0.1 | 3.0.0 |
  |---|---|---|
  | Designer surfaces matched exactly (of 634) | 503 | 608 |
  | Surfaces the designer never drew | 204 | 162 |
  | Faces | 2,253 | 1,424 |
  | Freeform faces | 699 | 153 |
  | Edits that work in Fusion, 19 of the parts | 3,277 of 3,729 | 3,469 of 3,719 |

  On 97 real-world parts, 94 come out good, against 88 for 2.0.1. Good means a valid closed solid, its volume within 1% of the mesh's, and 99% of the surface within 0.1 mm both ways.
- **Screw threads read from their own motion.** A thread, worm, spring or helical gear is found by the screw motion its surface follows, and each flank is built as one face at the thread's lead.
- **Exact sizes and angles.** A chamfer drawn at 45° comes back at 45°, and radii and cylinders take the designer's values where the mesh supports them.
- **Whole extrusions** are read as one profile pulled along a line.
- **Freeform only where it's needed.** A freeform area no longer turns the rest of the part into freeform patches.
- **Faults are recorded.** When a face fails, the good faces are kept, and a `.faults.json` file next to the STEP says which face failed and why.
- **A result that strays is marked.** A file with a face more than 0.25 mm off the mesh, or whose mesh repair moved the surface that far, is still saved, with a warning that names the face or the repair. 2.0.1 called some of these files good.

The [3.0.0 release notes](.github/release-notes/v3.0.0.md) have the rest, with the known problems.

## What's new in 2.0

Measured on our test set of 150 real parts (CAD exports, community prints, coarse OpenSCAD models, scans and slicer projects), with each STEP file read back and judged strictly: **144 of 150 come out good** (a valid closed solid, its volume within 1% of the mesh's, and 99% of the surface within 0.1 mm both ways). On the parts both engines were run on, 2.0 fixes 18 of the 22 that 1.6.0 got wrong and uses **31% fewer faces** on the ones both get right. A USB plug's M12 thread went from 1,341 faces to 45; a worm gear from 358 to 23.

- **Screw threads, holes, radii and fillets** are rebuilt as true threads, cylinders and rounded faces at their designed sizes, including parts drawn in inches or scaled in a slicer.
- **Every file type** (STL, OBJ, PLY, 3MF plates and 3MF projects split into parts) goes through the new engine with Auto and CAD. Smooth and Precise work as in 1.6.
- **Themes:** Dark (the default), Light, Original (1.6's look) or Match system, with an accent colour, under the **gear button** at the top of the file list.
- **Add Files remembers the folder** you last picked from, and the update window has a **Credits** page.

The [2.0.0 release notes](.github/release-notes/v2.0.0.md) have the details, the known problems and how the project was made.

## What came in 1.6

1.6 rebuilds the CAD side of the converter. In 1.5.1, mechanical parts often came out as hundreds or thousands of small freeform patches, sometimes crumpled or with flaps. In 1.6 they come out as the few clean faces a CAD program would make. In each picture below, every face has its own color: fewer, larger colors mean a cleaner, more editable part.

![A printed hub: 1.5.1 made 2,243 crumpled patches, 1.6.0 makes 214 clean CAD faces](docs/images/compare_rim.png)
*A printed hub (a user's problem file). 1.5.1 gave up on CAD and saved 2,243 smooth patches that crumple around the holes. 1.6.0 saves 214 CAD faces, all within 0.08 mm of the mesh.*

![A curved mount: 2,156 patches in 1.5.1, 182 faces in 1.6.0](docs/images/compare_mount.png)
*A headrest mount made in OpenSCAD (a user's problem file): 2,156 patches in 1.5.1, 182 faces in 1.6.0. The bent arm is a few large faces instead of a patchwork.*

![A noisy scanned plate: 443 patches in 1.5.1, 13 faces in 1.6.0](docs/images/compare_scan_plate_noisy.png)
*A noisy scan of a flat plate with holes (test model). 1.5.1 followed the noise and left a lumpy surface, worst around the counterbore. 1.6.0 sees through the noise: 13 faces with the counterbore as true flat faces and cylinders.*

![A bevel gear: 662 patches in 1.5.1, 5 faces in 1.6.0](docs/images/compare_cad_bevel_gear.png)
*A bevel gear (test model): 662 strips in 1.5.1, 5 faces in 1.6.0. The tapered teeth are swept faces instead of strips.*

![A cam with a rounded edge: 55 faces in 1.5.1, 8 in 1.6.0](docs/images/compare_cad_cam_fillet.png)
*A cam with a fillet along its curved outline (test model): 55 pieces in 1.5.1, 8 in 1.6.0. The fillet follows the curve in a few long faces instead of many small pieces.*

![A tractor tire: 1,186 faces in 1.5.1, 610 in 1.6.0](docs/images/compare_tire.png)
*A tractor tire (a user's problem file): 1,186 faces in 1.5.1, 610 in 1.6.0, with straight borders between the tread faces.*

**The big changes** (the [release notes](.github/release-notes/v1.6.0.md) explain each one in detail):

- **Every conversion is checked against the mesh, not just for validity.** The app measures how far the result is from the mesh everywhere, both ways, and which way the surface faces. Different kinds of meshes get their own rules: a clean CAD export, a coarse OpenSCAD model and a noisy scan aren't judged the same way. When a result only just passes, a finer second check decides, and the other method is tried too so the closer result is kept. The app says when it does this, so you know why a file takes longer.
- **New kinds of CAD faces: swept surfaces and fillets.** Straight and helical gear teeth, tapered bevel-gear teeth, worm threads, tire treads and bent arms become one swept face each instead of hundreds of patches. Fillets along curved edges become one face that follows the curve.
- **Clean borders between faces.** Faces used to meet along saw-tooth borders that followed the mesh's triangles, which left jagged edges, folded faces and thin slivers. Borders are now straightened and smoothed, and leftover slivers are joined to their neighbours.
- **Much better with bad meshes.** Noisy scans keep their real flat faces instead of falling apart into thousands of pieces. Coarse exports (few, long triangles) are judged by their own faceting. Hole fills in the mesh check never cut through the part. Parts that touch along an edge each stay closed.
- **Files that are right in every program.** Every face is written to STEP, read back and checked before the file is saved. Faces that would break in the saved file (STEP doesn't keep everything OpenCASCADE keeps in memory) are built again.
- **Two versions when no method fits.** If no method follows the mesh everywhere, the app keeps both the closest result and a valid one, and you pick (**Closest to the mesh** or the other version).
- **Better preview and progress.** Faces OpenCASCADE can't mesh are no longer missing from the STEP preview. The queue shows each step of a conversion, such as a second check or another method being tried. Long lists of touching parts in 3MF projects are cut short so the buttons stay on screen.

## Download

Get the newest version from the [Releases page](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases/latest):

| System | File | Notes |
|---|---|---|
| **macOS** 14+ (Apple silicon) | `MeshMix-S2C-<version>-macOS-arm64.zip` | Unzip and drag **Mesh Mix-S2C** into Applications. The app isn't notarized, so the first time, right-click it and choose **Open**. |
| **Windows** 10/11 (64-bit) | `MeshMix-S2C-<version>-Windows-x64-Setup.exe` | Installs just for your user account (no administrator password). Windows SmartScreen may warn about an unknown publisher the first time: click **More info → Run anyway**. |
| **Linux** (x86-64; Ubuntu 22.04, Fedora 36, Debian 12 or newer) | `MeshMix-S2C-<version>-Linux-x86_64.AppImage` | Make it executable (`chmod +x`, or Properties → Permissions) and double-click it. If it doesn't start, install `libfuse2` (Ubuntu: `sudo apt install libfuse2`). **File → Add to Applications Menu** puts it in your app menu and in "Open With" for meshes. |

### Updates

Every version can update itself. Click the **⬇ button** next to the app name (or **Check for Updates…** in the menu or in Settings, the gear button). The app looks up the newest release on GitHub, downloads the file for your system, checks it against the release's checksums, installs it and opens again. A few seconds after opening, the app also checks once by itself and shows **Version X is available** under the app name; it never installs anything without a click (turn the check off in Settings).

- **Windows:** the installer runs silently and the app restarts.
- **Linux:** the AppImage replaces itself (the folder it is in must be writable) and restarts.
- **macOS:** the app replaces itself in its folder (normally Applications) and restarts. If macOS asks, allow Mesh Mix-S2C under **System Settings → Privacy & Security → App Management**.

## Using it

1. Open **Mesh Mix-S2C** (Applications on the Mac, the Start menu on Windows, the AppImage on Linux).
2. Drop files or whole folders onto the window, or click the drop area to browse. You can also right-click a file and choose **Open With → Mesh Mix-S2C** (Finder on the Mac, Explorer on Windows).
3. Pick a **preset**: **CAD**, which the app starts with, for mechanical parts, or **Smooth** for sculpted shapes and scans. When a file on CAD looks like a sculpture or a rough scan, the app says so and offers Smooth for that one file. With **Smooth**, also set how much surface detail to keep with the **Speed ↔ Quality** slider.
4. Press **Convert** (⌘↩ on the Mac, Ctrl+Enter on Windows/Linux). The STEP files stay inside the app until you export them; nothing is saved into your folders yet.
5. Click a file in the queue to compare the **Mesh** and **STEP** views. The STEP view shows the body the way a CAD program does; the **Colors** button above it (Windows and Linux; on the Mac the palette button gives every face its own color) colors the faces instead: **By kind of surface** (flat, cylinder, cone, sphere, torus, fillet, thread or helix, turned, extruded, freeform), with a legend that counts the faces of each kind, or **Every face its own**, so you can see how the surfaces were split up. The kinds are read from the saved faces themselves: *turned* is a profile turned round an axis, *extruded* a drawn outline pulled straight up, and *freeform* everything that is none of the others.
6. Press an **Export** button (⌘E / Ctrl+E for the file you see, ⇧⌘E / Ctrl+Shift+E for all of them). The export window shows the file names, where they go (by default a **STEP Files** folder next to each original) and whether existing files are replaced. If replace is off and a file with the same name is already there, the app asks whether to replace it or save under a new name.
7. A green **File checked** badge means the saved STEP file was read back and is a valid solid with the mesh's volume, and that its surface follows the mesh (hover over the badge to see how closely, for example "99.9% of the surface is within 0.13 mm of the mesh"). Otherwise the app lists each problem it found in plain words (for example gaps in the surface, a part that isn't a closed solid, or a volume that doesn't match the mesh), or shows **Doesn't match the mesh everywhere** when no method followed the mesh closely enough. Hover over that badge for the reason where the engine gives one, for example which face stands off the mesh, where and how far. In that case the app keeps two versions, the one closest to the mesh and a valid one, and shows **Two versions were made** above the preview: the one you pick is shown and exported.
   **Automatic repair.** If reading the file back finds small errors (faces whose edges don't line up, small gaps, a solid whose surfaces cross), the app repairs the file the way CAD programs like Fusion do when they import one, and checks it again. Then the badge says **Repaired automatically**, so the file is clean in every program, not just in CAD programs that heal files themselves. The repair only runs when there is a problem, and a repaired version is kept only if it reads back better with the same shape and volume. If a part still has errors the repair can't fix, the app converts just that part again another way: smooth surfaces instead of CAD faces, CAD faces instead of smooth surfaces for mechanical parts, or denser smooth surfaces for organic ones. It uses the new version only if that checks out clean. It tells you when it did. Problems in the mesh itself (holes, missing pieces) can't be repaired this way and are still listed.

### Mesh check

Every file is checked when you add it, and again right before it's converted. The check looks for the problems that make 3D-printing meshes hard to turn into solids, fixes what it can, then checks the fixed mesh again from scratch. While a file is read, the queue and the preview show the step it is on (for example "Looking for hidden internal walls" or "Filling holes"), with a progress bar. The **Mesh** view shows the result above the file name (**Mesh is clean**, **Mesh fixed**, **Your choice needed** or **Mesh has problems**) and lists each problem in plain words with what was done about it.

| Problem | What the app does |
|---|---|
| Triangles with broken coordinates, squashed flat, or duplicated | Removes them. |
| Paper-thin walls hidden inside a part (left where shapes were glued together, for example by slicer tools that merge parts into one mesh) | Removes them, so the outer surface is one clean piece. |
| Tiny cracks between edges that should be joined | Joins them. |
| Triangles facing the wrong way, or whole parts inside out | Turns them around. |
| Points where the surface touches itself at a single corner | Separates them. |
| Holes and tangled edges (an edge shared by 3 or more triangles) | Fills and untangles them. Big holes are filled with a simple surface, and the app says so. |
| The surface passing through itself | Repairs it only where that doesn't change the shape: every repaired spot is compared with the original solid, and spots where material would be added or removed are put back. What's left is listed. |
| Pieces that overlap each other | Asks you: they stay separate solids unless you click **Merge Overlapping Pieces**, which joins them. If no sound part comes of the joined mesh, they stay separate solids and the app says so. |
| A surface with no thickness, or holes too big to fill | Converts it as a surface instead of a solid, and tells you. |
| A very small model, up to 10 units across (STL, OBJ, PLY) | Asks once which unit it was made in: millimeters, inches or meters. **Change Unit…** in the Mesh view changes the answer. A 3MF file states its own unit. For files that are all in another unit, set **Advanced → Units**. The unit is a label on the STEP file: the faces are the same whatever it is. |
| A model that's huge | Notes its size. |

**Save Fixed Mesh…** saves the checked and fixed mesh as an STL or 3MF (one object per part), for example to print it from your slicer. Nothing in your original file changes.

### When something goes wrong

If a conversion fails, the app says what went wrong and **why**, in plain words (for example that the file itself is the problem, or that the computer ran out of memory). **Save Report…** (for every file, in its right-click menu and in the Convert menu) writes a small text file to send with a bug report ([open an issue](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/issues) and attach it). It has the app and system versions, your settings, the mesh check, the error and its technical details, and the log. It doesn't have the mesh itself, and the file's folder and your user name are removed from it.

### Presets

| Preset | Best for | What you get |
|---|---|---|
| **CAD** (the app starts with it) | Mechanical parts, brackets, enclosures, wheels | Planes, holes, cylinders, cones, fillets (tori) and spheres as exact CAD faces you can select, measure and edit. Anything else becomes fitted NURBS. |
| **Smooth** | Sculpts, figurines, organic shapes, scans | Smooth NURBS surfaces fitted to the mesh. Flat areas, such as the foot of a figure, and clear round ones come out as true CAD faces. |

On the command line, `--preset auto` (the default there) picks one of the two for each part.

### 3MF projects (Bambu Studio, OrcaSlicer, Snapmaker Orca, PrusaSlicer)

The app reads the actual parts from slicer project files:
- **Modifiers and support blockers/enforcers are skipped.** Only real printable parts are converted.
- **Copies on the plate are converted once**, in their original orientation and position (the same coordinates as the STL they came from). Scaling you applied in the slicer is kept.
- **Split to parts (on by default):** every part becomes its own STEP file, named *Project - Part.step*, like "Split to parts" in the slicer. The preview shows one tab per part, so you can look at each part's mesh and STEP separately. Turn it off (the **Split to parts** button above the preview, or **Split 3MF projects into parts** in the settings) to get one STEP file with all parts as named bodies.
- To keep the plate arrangement instead, set **Advanced → 3MF projects → Whole build plate** (this keeps all parts in one file).
- **Parts that touch each other** (a two-color print, a soft liner in a hard mount) are found when the file is read, and the app asks: **Split to Parts** keeps them apart, **Merge Into One** joins them into one solid with an exact union (no leftover walls where they touched). **Merge Touching Parts** in the Mesh view changes it later.

### Speed ↔ Quality

Higher quality gives smooth surfaces more detail, but takes longer.

**Only with Smooth.** CAD takes the quality from each file's size, and the slider is hidden for it: there it only loosened how far the CAD faces may stray from the mesh, and results depended on exactly where it sat. The quality by size: under 50,000 triangles 90%, up to 300,000 80%, up to 1 million 70%, up to 3 million 60%, and 50% above that, because small meshes are quick while very big ones would take hours.

**Best quality keeps fine detail.** In the *Best quality* part of the slider (85% and up), organic shapes get more surfaces the denser the mesh is, so sculpted texture like cracks, scales and tool marks survives. At the far right the surfaces stay within a few hundredths of a millimeter of a typical sculpt. Dense meshes then make much bigger STEP files and take a lot longer: a 2-million-triangle bust took about 20 minutes and made a 130 MB file, instead of about 8 minutes and 25 MB. When that's about to happen, a warning under the slider gives the expected file size. It needs a few GB of memory. A **Smooth surface limit** (Advanced) turns it off.

### Fusion add-in (Mac and Windows)

**Fusion add-in**, under **Advanced** in the column on the right, installs a *Mesh to Curved Solid* command into Autodesk Fusion. It converts mesh bodies inside Fusion with this app's engine and puts the solid where the mesh is. Press **Install**: Fusion picks it up at its next start, or at once from *Utilities → Add-Ins → Scripts and Add-Ins*. When a newer app brings a newer add-in, the row says *Update available*; it isn't replaced until you press **Update**. **Remove** deletes only the add-in's own folder; press it before you uninstall the app, or the add-in stays in Fusion. Nothing is installed unless you press a button, and no Autodesk App Store is involved. The command shows up under *Insert*, *Utilities → Add-Ins* and next to Fusion's own *Convert Mesh*.

### FreeCAD add-on

Adds a *Mesh to Curved Solid* command to FreeCAD's Part and Mesh workbenches (FreeCAD 1.0 or later). It converts the selected meshes, or mesh files, with this app's engine and puts each solid where its mesh is. The app must stay installed; nothing is installed into FreeCAD's Python.

**Windows and Linux:** open **Advanced** in the column on the right and press **Install** beside **FreeCAD add-on**, then restart FreeCAD. *Update* and *Remove* are in the same place; press *Remove* before you uninstall the app, or the add-on stays in FreeCAD. (A Flatpak or Snap FreeCAD can't use it.)

**On a Mac, or by hand:**

1. Find the add-on's folder, `MeshMixS2C`. On a Mac, right-click *Mesh Mix-S2C* in Applications → **Show Package Contents** → `Contents/Resources/freecad_addon`. Elsewhere, take `freecad_addon/MeshMixS2C` from this repository.
2. In FreeCAD, open **View → Panels → Python console**, type `App.getUserAppDataDir()` and press Enter. It names FreeCAD's own folder.
3. In that folder, open `Mod`, or make it if it isn't there.
4. Copy `MeshMixS2C` into `Mod`, in place of an older one.
5. Restart FreeCAD.

### Themes

The gear button at the top of the file list opens Settings, where you can pick Dark (the default), Light, Original (1.6.0's look) or Match system, and an accent color. **Reverse scroll to zoom**, under **Controls** there, makes scrolling up zoom out, as in Fusion.

## Building from source

**Getting the code:** download only the latest version, not the whole history:

```
git clone --depth 1 https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C
```

The current files are about 6 MB. The full history is about 120 MB, because it still contains large test files that were removed later, so a plain `git clone` downloads far more than you need. If you only want to use the app, download it from the [Releases page](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases/latest) instead; no cloning needed.

All three versions share the conversion engine in `engine/`. The version number lives in `VERSION`.

### macOS

Needs macOS 14 or newer on Apple silicon, the Xcode command line tools and Python 3.14.

```
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
./build.sh            # builds dist/Mesh Mix-S2C.app (Swift app + bundled engine)
./build.sh --install  # also copies it to /Applications
./build.sh --zip      # also makes the release download
```

### Windows and Linux

One Qt (PySide6) app in `desktop/` builds both. Needs Python 3.14; Windows also needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the installer.

```
python3.14 -m venv .venv                       # Windows: py -3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt -r desktop/requirements.txt
.venv/bin/python desktop/build.py               # Windows: .venv\Scripts\python desktop\build.py
```

This builds `dist-desktop/ManifoldMeshMix/` (the app with its engine; hidden names like this one stay as they were so settings and updates carry over) and the installer (Windows) or AppImage (Linux). To run the app straight from the source code: `.venv/bin/python -m mmm_app` inside `desktop/`.

### Releases

Pushing a tag such as `v2.0.1` (matching `VERSION`), or running the workflow with **publish** ticked on `main`, makes GitHub Actions build and test all three versions and publish a release with their downloads and `SHA256SUMS.txt`, which the apps' updaters use. Every push runs the same builds and tests (`.github/workflows/build.yml`).

### Where things are

- `engine/mmm/` and `engine/mms2c/`: the Python conversion engine (OpenCASCADE via OCP): Manifold Mesh Mix's, and what came from stl2curves together with the merged pipeline (`engine/mms2c/merged.py`). Run it directly with `.venv/bin/python engine/mmm_engine.py convert part.stl --preset auto`.
- `app/Sources/`: the SwiftUI Mac app. `app/Tests/update_test.py` tests its self-update.
- `fusion_addin/MeshMixS2C/`: the Autodesk Fusion add-in (MIT), bundled in the Mac and Windows apps, which can install it (`app/Sources/FusionAddin.swift`, `desktop/mmm_app/fusion_addin.py`).
- `desktop/mmm_app/`: the Windows/Linux app; `desktop/packaging/`: its installer and AppImage files; `desktop/tests/`: unit tests, the scripted self-test checker and update tests.
- `freecad_addon/MeshMixS2C/`: the FreeCAD add-on, which runs the installed app's engine; the Windows/Linux app installs it (`desktop/mmm_app/freecad_addon.py`).
- `tests/`: test-model generator (`make_models.py`, creates `tests/models/`), test suite (`run_suite.py`, with `render.py` for its pictures), `measure_detail.py`, which measures how closely a STEP file follows its mesh, the engine's unit tests (`tests/engine/`) and a smoke test of the merged engine (`smoke_merged.py`).
- `tools/`: the icon and logo makers, and `tools/diagnostics/`, one-off scripts kept from past investigations.

### How the engine works (short version)

- **Merged engine** (`engine/mms2c/merged.py`), for Auto and CAD: stl2curves' front end mends the mesh and finds screw threads, fillets, radii at their design size, freeform patches and pipes along curved edges. A thread whose numbers read clean (axis, lead, profile, ends) is taken out of the mesh, the rest of the part is converted without it, and the thread is put back into the finished solid from its numbers: one face for each piece of its profile, checked against the mesh (`engine/mms2c/placed.py`). Everything else found becomes a region with a locked surface in the segmentation below, which covers what's left; then the steps below carry on. Before faces are built, surfaces are settled with each other (`engine/mmm/regular.py`: directions that agree made one, levels shared, fillets and cones made to touch their neighbours exactly), and pieces of one surface are pooled back into it (`cad.py`, `_pool_pieces`). The descriptions below come from Manifold Mesh Mix's engine (`engine/mmm/`), which also does Smooth alone.
- **Mesh check** (`engine/mmm/meshcheck.py`): runs on every part before converting. Each problem has its own detector (zero-volume pieces and coincident opposite sheets for internal walls, union-find over corner fans for pinched points, a uniform grid with exact triangle–triangle tests for self-intersections, Manifold booleans for overlapping pieces) and is fixed in an order where each fix makes the next one easier. MeshFix repairs crossing surfaces, but its result is compared with the original patch by patch, using winding numbers to tell inside from outside, and only kept where no material is added or removed. A second pass (`verify_bodies`) checks the fixed mesh again without fixing anything; the engine's `fix` command saves the fixed mesh.

- **CAD:** the mesh is segmented by region growing with robust, area-weighted fits of planes, cylinders, cones, spheres and tori. Simpler surface types are preferred, and fits are checked between mesh vertices, not just at them, within the mesh's own faceting (measured from its curved areas; shallow creases don't count). Coarse cylinders made of a few long facets (typical of OpenSCAD) are recognised from the edges that run along them.
  - **Swept surfaces** (`engine/mmm/sweep.py`): leftover areas are tested for a motion that leaves them unchanged: a straight pull (extrusions, straight gear teeth), a turn about an axis, a screw motion (helical teeth, worm threads, treads) or a screw that also shrinks (tapered bevel-gear teeth). The motion comes from the surface normals, which are all square to it (Pottmann & Randrup); the profile is then fitted once and swept. **Fillets along curved edges** (`engine/mmm/fillet.py`) become one pipe surface around the measured spine instead of the many small tori and cylinders the segmenter cuts them into. A new surface is only kept where it is no worse than what it replaces.
  - **Clean borders:** jagged borders between regions are straightened by a minimum cut through the triangles that fit both surfaces, then smoothed; slivers left behind join their neighbours, and a border move that would leave a strip narrower than two tolerances is skipped. Edge curves are checked so they never fold back.
  - What's left is split into height-field patches and fitted with trimmed B-splines. Edges are fitted curves shared by both faces; wrap-around faces get proper seams and poles. Before the shape is accepted, its faces are written to STEP and read back, and faces that come back broken are built again.
- **Smooth:** a quick look finds flats and whole cylinders, cones, spheres and rings, and builds them as such (`engine/mmm/quicksweep.py`, `smoothborder.py`). The rest is covered by smooth patches that end at them: first a net with few irregular points is tried (`engine/mmm/calmnet.py`), so that a sculpture comes out in a few large faces where its shape allows it; else a quad remesh (Instant Meshes, with a decimate → Manifold-clean → quad-split fallback), then Catmull–Clark-style bicubic patches (Loop–Schaefer ACC) least-squares fitted to the mesh. Regular patch areas are then merged into large B-spline faces.
- **Shape check against the mesh** (`engine/mmm/fidelity.py`): every result is tessellated again (finer than the fit tolerance) and compared with the mesh both ways: exact point-to-triangle distances from evenly spread points on the mesh to the shape (missing material, dents) and from the shape to the mesh (bulges, flaps), plus the direction the surface faces at each point (wrinkles keep close to the mesh but tilt it). A result follows the mesh when 99% of its surface is within 3 tolerances, 99.9% within 8, and almost none faces the wrong way. Each kind of mesh has its own rules, picked by measuring the mesh (`mesh_kind`): **clean** meshes are judged as they are; **coarse** ones (an OpenSCAD 16-sided circle) get a tolerance as large as their own faceting; **scans** get a tolerance as large as their noise, and only whole patches facing the wrong way count, not single noisy points. Each verdict has a certainty: near a limit, or with a spot further off than the mesh's coarseness explains, a finer second check decides, and Auto tries the other method too and keeps the closer result. The CAD builder uses the same measure face by face: a face that strays is fitted again as a freeform face, and a freeform face that still strays becomes flat faces made from its own triangles. The pipeline uses it to choose between methods: one that follows the mesh beats one that is merely valid, and when nothing smooth follows a small mesh (up to 20,000 triangles), it is saved with flat faces exactly like the mesh.
- Every result is checked with OpenCASCADE's shape analyzer before it's written, and the saved file is read back and checked again. When that finds problems, `engine/mmm/repair.py` opens the saved file and saves it again (as a CAD program would), then tries shape healing and sewing, keeping each step only if the file reads back better with the same volume. If problems remain, the broken parts are converted again another way (`convert_alt` in `pipeline.py`). The STEP file also stores each edge's 2D curve on its faces, so CAD programs rebuild every face exactly as it was checked (the test suite reads each file back and compares volumes).

## Support the project

Mesh Mix-S2C is free. If it saves you time, you can [buy us a coffee](https://buymeacoffee.com/tunathefirst): it helps pay for the AI credits that go into building and improving it. **Help → Support the Project** in the app opens the same page.

Supporters are thanked on the app's **Credits** page (the Credits button in the Software Update window). If you'd like your name there, write the name you want shown in your donation message; otherwise you're listed as an anonymous supporter.

## License

Copyright © 2026 Tuna-The-First, Duvdivan and Claude (Anthropic's AI assistant).

Mesh Mix-S2C is free and open-source software, licensed under the **GNU Affero General Public License v3.0** (AGPL-3.0). See [LICENSE](LICENSE) for the full text.

In short: you may use, study, change and share it. If you give the app (or a changed version of it) to others, or run a changed version for others over a network, you must make its source code available to them under the same license. It comes with no warranty.

It bundles other open-source software; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The Fusion add-in in [`fusion_addin/MeshMixS2C/`](fusion_addin/MeshMixS2C/) is licensed separately under the **MIT licence** ([its LICENSE](fusion_addin/MeshMixS2C/LICENSE)): it only starts the app's engine as a separate program and holds none of its code. See [NOTICE.md](NOTICE.md).

