# New 2026-12-23: the engine's copies of the frozen profile tools.
"""The frozen tools for reading a swept face's section. Each
 file is a copy of one frozen file, named with its sha at its top:

  section_v1         the face's corners grouped into feet, ordered, and split into lines, circles and free pieces
  fit_v1             a free piece's G1 cubic Hermite, each chord's sag held within its allowance
  allowance_v2       each chord's sag allowance by the kind of chord (edge, free, face)
  between_chords_v3  how far a fitted profile strays from the mesh between the corners it threads
  xwall              the extruded-wall reading, which the rule reader needs; three import lines changed
  rule               rule_v1's rule_of_mesh: the mesher's deflection and angle read from the file's even circle arcs

They are never edited here: a change is a new frozen version, copied again. turned_profile.py builds on them."""
