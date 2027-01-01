# Licence and origins of Mesh Mix-S2C

Mesh Mix-S2C merges two programs into one. **As a whole it is licensed under the GNU
Affero General Public License, version 3** (the text is in `LICENSE`). If you give it, or
a changed version of it, to anyone, or let others use a changed version over a network,
you must offer them its complete source under the same licence.

It is made of:

- **Manifold Mesh Mix**, Copyright (c) 2026 Tuna-The-First and Claude (Anthropic's AI
  assistant), AGPL-3.0: the apps (`app/`, `desktop/`) and the conversion engine in
  `engine/mmm/`, taken as published at https://github.com/TUNA-THE-FIRST/Manifold-Mesh-Mix
  (this repository continues it). Files of `engine/mmm/` that the merge changed say so at
  their top: what changed, and when. The files added to `engine/mmm/` since were written
  for the merged engine. The software it depends on is listed in
  `THIRD_PARTY_NOTICES.md`.
- **stl2curves**, Copyright (c) 2026 Duvdivan, published under the MIT licence
  (https://github.com/Duvdivan/stl2curves; its text is below, and still applies to the
  parts of this repository that come from there as published). Of
  `engine/mms2c/`, the files that were there when the merged engine was brought in (see
  below) come from stl2curves, except `merged.py` and `judge.py`. Those two, and every
  file added since, were written for the merged engine. The package was called `stl2curves` there and
  was renamed `mms2c` here (its settings `STL2CURVES_*` became `MM_S2C_*`); the merged
  engine as a whole was brought in from the organization's merge repository at its commit
  ade0b31 (2026-10-31).

- **The Fusion add-in** (`fusion_addin/MeshMixS2C/`), Copyright (c) 2026 Duvdivan
  and Tuna-The-First, is licensed under the **MIT licence** (its text is in
  `fusion_addin/MeshMixS2C/LICENSE`), not the AGPL. It holds no engine code: it only starts
  the installed app's conversion engine as a separate program, so the engine's AGPL doesn't
  reach it. The Mac and Windows apps bundle a copy and can install it into Fusion (Advanced,
  in the column on the right).
  It was written in the organization's merge repository and brought in from there on
  2026-12-07, with its button icons added.

- **The FreeCAD add-on** (`freecad_addon/MeshMixS2C/`), Copyright (c) 2026 Duvdivan, AGPL-3.0
  like the rest. It holds no engine code: it starts the installed app's conversion engine as a
  separate program. The Windows and Linux apps bundle a copy and can install it into FreeCAD
  (Advanced, in the column on the right). It was written in the organization's merge repository and brought in
  from there on 2026-12-29, with File units added.

## The MIT licence of stl2curves

MIT License

Copyright (c) 2026 Duvdivan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
