# Hydrogen gettering in a Zr–2.5Nb / yttrium diffusion couple

Build the editable Blender scene, the 58-second animation, and the PowerPoint with embedded video. The scene shows the laser-welded couple, post-charge hydrides, dissolved hydrogen transport at 400 °C, and the schematic cooled distributions after 4, 8, 16, and 32 hours. The 0–6 mm distance starts at the weld on the Zr–2.5Nb side. The hydrogen motion and platelet placements are explanatory schematics.

## Build

Use Blender 4.3 or later, Python 3.10 or later, FFmpeg with libx264, and the DejaVu Sans Regular and Bold fonts. Add Blender and FFmpeg to your PATH. If the fonts are installed somewhere other than the default Debian/Ubuntu path, set `DEJAVU_FONT_DIR` to the folder containing `DejaVuSans.ttf` and `DejaVuSans-Bold.ttf`.

Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
blender --background --threads 4 --python-exit-code 1 --python scripts/build_scene.py
python scripts/build_presentation.py
blender --background output/diffusion-couple.blend --python-exit-code 1 --python scripts/check_scene.py
```

Open `output/hydrogen-gettering.pptx` in PowerPoint and start Slide Show mode. The first slide contains the complete film. The remaining seven slides contain the individual chapters. The `output/` folder also contains the full MP4, editable Blender scene, separate chapter clips, and still images.
