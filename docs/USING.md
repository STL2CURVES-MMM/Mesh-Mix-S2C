# Using Mesh Mix-S2C

The [README](../README.md) has the short version: what the app does and how to install it.

## Step by step

1. Open **Mesh Mix-S2C** (Applications on the Mac, the Start menu on Windows, the AppImage on Linux).
2. Drop files or whole folders onto the window, or click the drop area to browse. You can also right-click a file and choose **Open With → Mesh Mix-S2C** (Finder on the Mac, Explorer on Windows).
3. Pick a **preset**: **CAD**, which the app starts with, for mechanical parts, or **Smooth** for sculpted shapes and scans. When a file on CAD looks like a sculpture or a rough scan, the app says so and offers Smooth for that one file. With **Smooth**, also set how much surface detail to keep with the **Speed ↔ Quality** slider.
4. Press **Convert** (⌘↩ on the Mac, Ctrl+Enter on Windows/Linux). The STEP files stay inside the app until you export them; nothing is saved into your folders yet.
5. Click a file in the queue to compare the **Mesh** and **STEP** views. The STEP view shows the body the way a CAD program does; the **Colors** button above it (Windows and Linux; on the Mac the palette button gives every face its own color) colors the faces instead: **By kind of surface** (flat, cylinder, cone, sphere, torus, fillet, thread or helix, turned, extruded, freeform), with a legend that counts the faces of each kind, or **Every face its own**, so you can see how the surfaces were split up. The kinds are read from the saved faces themselves: *turned* is a profile turned round an axis, *extruded* a drawn outline pulled straight up, and *freeform* everything that is none of the others.
6. Press an **Export** button (⌘E / Ctrl+E for the file you see, ⇧⌘E / Ctrl+Shift+E for all of them). The export window shows the file names, where they go (by default a **STEP Files** folder next to each original) and whether existing files are replaced. If replace is off and a file with the same name is already there, the app asks whether to replace it or save under a new name.
7. A green **File checked** badge means the saved STEP file was read back and is a valid solid with the mesh's volume, and that its surface follows the mesh (hover over the badge to see how closely, for example "99.9% of the surface is within 0.13 mm of the mesh"). Otherwise the app lists each problem it found in plain words (for example gaps in the surface, a part that isn't a closed solid, or a volume that doesn't match the mesh), or shows **Doesn't match the mesh everywhere** when no method followed the mesh closely enough. Hover over that badge for the reason where the engine gives one, for example which face stands off the mesh, where and how far. In that case the app keeps two versions, the one closest to the mesh and a valid one, and shows **Two versions were made** above the preview: the one you pick is shown and exported.
   **Automatic repair.** If reading the file back finds small errors (faces whose edges don't line up, small gaps, a solid whose surfaces cross), the app repairs the file and checks it again. Then the badge says **Repaired automatically**. The repair only runs when there is a problem, and a repaired version is kept only if it reads back better with the same shape and volume. If a part still has errors the repair can't fix, the app converts just that part again another way: smooth surfaces instead of CAD faces, CAD faces instead of smooth surfaces for mechanical parts, or denser smooth surfaces for organic ones. It uses the new version only if that checks out clean. It tells you when it did. Problems in the mesh itself (holes, missing pieces) can't be repaired this way and are still listed.

## Mesh check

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

## When something goes wrong

If a conversion fails, the app says what went wrong and **why**, in plain words (for example that the file itself is the problem, or that the computer ran out of memory). **Save Report…** (for every file, in its right-click menu and in the Convert menu) writes a small text file to send with a bug report ([open an issue](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/issues) and attach it). It has the app and system versions, your settings, the mesh check, the error and its technical details, and the log. It doesn't have the mesh itself, and the file's folder and your user name are removed from it.

## Presets

| Preset | Best for | What you get |
|---|---|---|
| **CAD** (the app starts with it) | Mechanical parts, brackets, enclosures, wheels | Planes, holes, cylinders, cones, fillets (tori) and spheres as exact CAD faces you can select, measure and edit. Anything else becomes fitted NURBS. |
| **Smooth** | Sculpts, figurines, organic shapes, scans | Smooth NURBS surfaces fitted to the mesh. Flat areas, such as the foot of a figure, and clear round ones come out as true CAD faces. |

On the command line, `--preset auto` (the default there) picks one of the two for each part.

## 3MF projects (Bambu Studio, OrcaSlicer, Snapmaker Orca, PrusaSlicer)

The app reads the actual parts from slicer project files:
- **Modifiers and support blockers/enforcers are skipped.** Only real printable parts are converted.
- **Copies on the plate are converted once**, in their original orientation and position (the same coordinates as the STL they came from). Scaling you applied in the slicer is kept.
- **Split to parts (on by default):** every part becomes its own STEP file, named *Project - Part.step*, like "Split to parts" in the slicer. The preview shows one tab per part, so you can look at each part's mesh and STEP separately. Turn it off (the **Split to parts** button above the preview, or **Split 3MF projects into parts** in the settings) to get one STEP file with all parts as named bodies.
- To keep the plate arrangement instead, set **Advanced → 3MF projects → Whole build plate** (this keeps all parts in one file).
- **Parts that touch each other** (a two-color print, a soft liner in a hard mount) are found when the file is read, and the app asks: **Split to Parts** keeps them apart, **Merge Into One** joins them into one solid with an exact union (no leftover walls where they touched). **Merge Touching Parts** in the Mesh view changes it later.

## Speed ↔ Quality

Higher quality gives smooth surfaces more detail, but takes longer.

**Only with Smooth.** CAD takes the quality from each file's size, and the slider is hidden for it: there it only loosened how far the CAD faces may stray from the mesh, and results depended on exactly where it sat. The quality by size: under 50,000 triangles 90%, up to 300,000 80%, up to 1 million 70%, up to 3 million 60%, and 50% above that, because small meshes are quick while very big ones would take hours.

**Best quality keeps fine detail.** In the *Best quality* part of the slider (85% and up), organic shapes get more surfaces the denser the mesh is, so sculpted texture like cracks, scales and tool marks survives. At the far right the surfaces stay within a few hundredths of a millimeter of a typical sculpt. Dense meshes then make much bigger STEP files and take a lot longer: a 2-million-triangle bust took about 20 minutes and made a 130 MB file, instead of about 8 minutes and 25 MB. When that's about to happen, a warning under the slider gives the expected file size. It needs a few GB of memory. A **Smooth surface limit** (Advanced) turns it off.

## Fusion add-in (Mac and Windows)

**Fusion add-in**, under **Advanced** in the column on the right, installs a *Mesh to Curved Solid* command into Autodesk Fusion. It converts mesh bodies inside Fusion with this app's engine and puts the solid where the mesh is. Press **Install**: Fusion picks it up at its next start, or at once from *Utilities → Add-Ins → Scripts and Add-Ins*. When a newer app brings a newer add-in, the row says *Update available*; it isn't replaced until you press **Update**. **Remove** deletes only the add-in's own folder; press it before you uninstall the app, or the add-in stays in Fusion. Nothing is installed unless you press a button, and no Autodesk App Store is involved. The command shows up under *Insert*, *Utilities → Add-Ins* and next to Fusion's own *Convert Mesh*.

## FreeCAD add-on

Adds a *Mesh to Curved Solid* command to FreeCAD (1.0 or later). You find it in every workbench: the button with the ball in the toolbars, or **Tools → Mesh to Curved Solid**. It converts the selected meshes, or mesh files, with this app's engine and puts each solid where its mesh is. The app must stay installed; nothing is installed into FreeCAD's Python.

**Windows and Linux:** open **Advanced** in the column on the right and press **Install** beside **FreeCAD add-on**, then restart FreeCAD. *Update* and *Remove* are in the same place; press *Remove* before you uninstall the app, or the add-on stays in FreeCAD. (A Flatpak or Snap FreeCAD can't use it.)

**On a Mac, or by hand:**

1. Find the add-on's folder, `MeshMixS2C`. On a Mac, right-click *Mesh Mix-S2C* in Applications → **Show Package Contents** → `Contents/Resources/freecad_addon`. Elsewhere, take `freecad_addon/MeshMixS2C` from this repository.
2. In FreeCAD, open **View → Panels → Python console**, type `App.getUserAppDataDir()` and press Enter. It names FreeCAD's own folder.
3. In that folder, open `Mod`, or make it if it isn't there.
4. Copy `MeshMixS2C` into `Mod`, in place of an older one.
5. Restart FreeCAD.

## Themes

The gear button at the top of the file list opens Settings, where you can pick Dark (the default), Light, Original (1.6.0's look) or Match system, and an accent color. **Reverse scroll to zoom**, under **Controls** there, makes scrolling up zoom out, as in Fusion.

## Updates

From 2.0.1 on, the app can update itself. Click the **⬇ button** next to the app name (or **Check for Updates…** in the menu or in Settings, the gear button). The app looks up the newest release on GitHub, downloads the file for your system, checks it against the release's checksums, installs it and opens again. A few seconds after opening, the app also checks once by itself and shows **Version X is available** under the app name; it never installs anything without a click (turn the check off in Settings).

- **Windows:** the installer runs silently and the app restarts.
- **Linux:** the AppImage replaces itself (the folder it is in must be writable) and restarts.
- **macOS:** the app replaces itself in its folder (normally Applications) and restarts. If macOS asks, allow Mesh Mix-S2C under **System Settings → Privacy & Security → App Management**.
