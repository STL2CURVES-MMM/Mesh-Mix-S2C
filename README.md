<img src="app/Resources/AppIcon-1024.png" alt="Mesh Mix-S2C logo" width="128" align="right">

# Mesh Mix-S2C

**Turns 3D-printing meshes (STL, 3MF, OBJ, PLY) into STEP files you can edit in CAD.** A free, open-source app for Windows, macOS and Linux.

A mesh is only a skin of small flat triangles. Mesh Mix-S2C works out which flat faces, holes, fillets and threads the triangles stand for, and builds a solid from those. Open it in Fusion, SolidWorks, FreeCAD or Onshape, and you can select, measure and change its faces.

![A flange and a bolt, each as a mesh of triangles and as the STEP file made from it, with flat faces, cylinders, a cone, fillets and a thread in different colors](docs/images/mesh_to_step.png)
*Two of our own test parts, converted with 5.0. Each color is one kind of surface.*

<a href="https://buymeacoffee.com/tunathefirst"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=TunaTheFirst&button_colour=5F7FFF&font_colour=ffffff&font_family=Poppins&outline_colour=000000&coffee_colour=FFDD00" alt="Buy Me a Coffee" height="40"></a>

## What it does

- **Rebuilds the surfaces the designer drew.** Flat faces, cylinders, cones, spheres, fillets and screw threads come back as true CAD faces, at their designed sizes where the mesh shows them. What is none of these becomes smooth freeform faces.
- **Repairs the mesh first,** and lists what it fixed.
- **Checks every result.** The saved STEP file is opened again and compared with the mesh. If it doesn't match everywhere, the app says so, and often why.
- **Reads slicer projects** from Bambu Studio, OrcaSlicer, Snapmaker Orca and PrusaSlicer. Each part becomes its own STEP file.
- **Works inside Fusion and FreeCAD,** with two plug-ins that come with the app.
- **Keeps your files on your computer.** The app goes online only for updates, and you can turn off the automatic check.

## Install

Get the newest version from the [Releases page](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases/latest):

| System | File | The first time |
|---|---|---|
| **Windows** 10/11 (64-bit) | `MeshMix-S2C-<version>-Windows-x64-Setup.exe` | It installs for your user account only, without an administrator password. If SmartScreen warns, click **More info → Run anyway**. |
| **macOS** 14 or later (Apple silicon) | `MeshMix-S2C-<version>-macOS-arm64.zip` | Unzip it and drag the app into Applications. The app isn't notarized. On macOS 14, right-click it and choose **Open**. On macOS 15 or later, try to open it once, then choose **System Settings → Privacy & Security → Open Anyway**. |
| **Linux** (x86-64; Ubuntu 22.04, Fedora 36, Debian 12 or newer) | `MeshMix-S2C-<version>-Linux-x86_64.AppImage` | Make it executable (`chmod +x`) and double-click it. If it doesn't start, install `libfuse2`. |

**If your Windows 11 PC has Smart App Control on,** Windows blocks the installer, because it isn't signed yet. **Run anyway** doesn't appear there, and Windows has no exception for a single app. We're working on signing the installer, but can't promise a date. The Mac and Linux versions aren't affected.

We haven't tried the Mac steps on macOS 14 or 15, because the Mac we test on runs macOS 27. If yours behaves differently, please [tell us](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/issues).

From 2.0.1 on, the app finds new versions by itself and installs them when you click **⬇** next to its name. If you have an older version, or Manifold Mesh Mix, download the newest one here.

## Use it

1. Drop files or folders onto the window.
2. Choose **CAD** for parts or **Smooth** for figures and sculptures.
3. Press **Convert**, then click a file to compare its **Mesh** and **STEP** views.
4. Press **Export**. Until then, nothing is written to your folders.

**In Fusion** (Windows and Mac) **or FreeCAD** (1.0 or later): install the plug-in under **Advanced** in the app. It adds the command *Mesh to Curved Solid*, which puts the solid where the mesh is. In FreeCAD, you find it in every workbench: the button with the ball in the toolbars, or **Tools → Mesh to Curved Solid**. The app has to stay installed. For FreeCAD on a Mac, you [copy one folder by hand](docs/USING.md#freecad-add-on).

[The guide](docs/USING.md) explains every setting, the mesh check and 3MF projects.

## What it can't do yet

- **Give back the design's history.** You get a solid with true faces, not the sketches and steps it was drawn with.
- **Turn 3D scans into clean CAD parts.** Of the few real scans we tried, most came out badly.
- **Make detailed sculptures easy to edit.** Feathers, scales and fine folds come out in hundreds or thousands of small faces. Use Smooth for them: with CAD they can take hours.
- **Read every thread.** Crossing threads, very short ones and threads that another feature cuts into are built from the mesh, with many small faces.
- **Find the surfaces in every file.** A few parts still come out as many flat faces: fewer than 1 in 100 of our test conversions. An OBJ or a text STL with few decimals is more likely to. If that happens, export the part as a binary STL and convert that.
- **Know the unit of an STL, OBJ or PLY file.** These files don't say it. The app takes millimeters unless you set another unit, and asks when a part is very small.
- **Promise a perfect result.** Look at a part before you rely on it, above all inside one with closed hollows: they can be filled by mistake, and the app doesn't notice.

The [release notes](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases/latest) list every known problem.

## How the engine has changed

We converted the same 20 parts with each engine since 2.0 and compared every result with the designer's own STEP file. The parts were drawn at random from the ABC dataset, a public collection of CAD models. Their designers drew 634 surfaces.

| Version | What was new in the engine | Designer's surfaces matched exactly | Surfaces the designer never drew |
|---|---|---|---|
| **1.0 to 1.6**, October 2026 | Manifold Mesh Mix, by TUNA-THE-FIRST. From 1.6 on, it compares every result with the mesh. | not measured | not measured |
| **2.0**, November 2026 | Joined with [stl2curves](https://github.com/Duvdivan/stl2curves), by Duvdivan, which finds holes, fillets and threads at their designed sizes. | 503 of 634 | 204 |
| **3.0**, December 2026 | Looks for the surfaces the designer drew, not just any that fit the mesh. | 608 of 634 | 162 |
| **5.0**, January 2027 | Builds clean threads from their measured pitch and profile. More of its limits come from the mesh itself. | 620 of 634 | 131 |

Most of the gain from 3.0 to 5.0 is on one part, and 20 parts can't speak for every file. Between 3.0 and 5.0 there were dozens of internal versions that were never released. That is why the public numbers skip 4.

## Something went wrong?

Right-click the file, choose **Save Report…** and attach the report to a [new issue](https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/issues). It holds your settings and the engine's log, not the mesh. Attach the mesh too if you can share it.

## The project

Mesh Mix-S2C is made by [TUNA-THE-FIRST](https://github.com/TUNA-THE-FIRST), [Duvdivan](https://github.com/Duvdivan) and Claude, Anthropic's AI assistant. To build the app yourself or see how the engine works, read [Building Mesh Mix-S2C](docs/BUILDING.md).

It's free. If it saves you time, you can [buy us a coffee](https://buymeacoffee.com/tunathefirst): it helps pay for the AI credits that go into building it. Supporters are thanked on the app's **Credits** page. If you'd like your name there, write it in your donation message.

## License

Copyright © 2026 Tuna-The-First, Duvdivan and Claude (Anthropic's AI assistant).

Free and open-source software under the **GNU Affero General Public License v3.0** ([LICENSE](LICENSE)). You may use, study, change and share it. If you give the app or a changed version to others, or let others use a changed version over a network, you must offer them its source code under the same license. It comes with no warranty.

The [Fusion add-in](fusion_addin/MeshMixS2C/) is under the MIT license. [NOTICE.md](NOTICE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) name the other software in the app.
