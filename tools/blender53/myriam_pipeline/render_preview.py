"""Render four CPU-only review angles from a saved Myriam blockout."""
import argparse
from pathlib import Path
import sys

import bpy


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 60
    scene.render.image_settings.file_format = "PNG"

    views = (
        ("CAM_FRONT", output),
        ("CAM_SIDE", output.with_name(output.stem + "_Side" + output.suffix)),
        ("CAM_BACK", output.with_name(output.stem + "_Back" + output.suffix)),
        ("CAM_THREE_QUARTER", output.with_name(output.stem + "_ThreeQuarter" + output.suffix)),
    )
    for camera_name, path in views:
        camera = bpy.data.objects.get(camera_name)
        if camera is None:
            raise RuntimeError(f"Missing review camera: {camera_name}")
        scene.camera = camera
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file():
            raise RuntimeError(f"Cycles did not produce preview image: {path}")
        print("MYRIAM_BLOCKOUT_PREVIEW", camera_name, path)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
