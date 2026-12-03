# Hydrogen gettering animation source

The Python compositor animates the vector geometry from the manuscript Fig. 4.
The camera is a projected zoom and angle change, with a schematic lattice
and animated molecular overlays. The earlier welded-couple Blender geometry
was excluded because the metals in this experiment are physically separate.

Requirements are Python 3 with Pillow, Inkscape, FFmpeg with libx264 and Flite,
and DejaVu Sans. The renderer uses 30 fps and the timeline in story.json.

```sh
python animation/production.py prepare
python animation/production.py preview
python animation/production.py render
python animation/production.py mux
```

Run these commands from the repository root. The renderer writes generated files to
`output/mechanism-animation/`.

The final video uses the bundled English synthesis voice. The silent video
uses the same picture and hard-coded captions. The SRT contains the same cues.
