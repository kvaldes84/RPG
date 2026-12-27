"""Render four CPU-only review angles from a saved Myriam blockout."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--head-closeup", action="store_true")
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

    if args.head_closeup:
        # Dedicated square close-ups make face, hairline, horn, and ear work inspectable.
        original_resolution = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
        scene.render.resolution_x = 1024
        scene.render.resolution_y = 1024
        scene.render.resolution_percentage = 100
        target = Vector((0.0, -0.08, 1.245))
        head_views = (
            ("CAM_HEAD_FRONT", Vector((0.0, -0.90, 1.255)), output.with_name(output.stem + "_HeadFront" + output.suffix), 0.36),
            ("CAM_HEAD_THREE_QUARTER", Vector((0.30, -0.78, 1.31)), output.with_name(output.stem + "_HeadThreeQuarter" + output.suffix), 0.38),
        )
        temporary_cameras = []
        for name, location, path, ortho_scale in head_views:
            camera_data = bpy.data.cameras.new(name + "_Data")
            camera_data.type = "ORTHO"
            camera_data.ortho_scale = ortho_scale
            camera = bpy.data.objects.new(name, camera_data)
            scene.collection.objects.link(camera)
            camera.location = location
            camera.rotation_euler = (target - location).to_track_quat("-Z", "Y").to_euler()
            temporary_cameras.append(camera)
            scene.camera = camera
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            if not path.is_file():
                raise RuntimeError(f"Cycles did not produce head close-up: {path}")
            print("MYRIAM_HEAD_CLOSEUP_PREVIEW", name, path)
        for camera in temporary_cameras:
            camera_data = camera.data
            bpy.data.objects.remove(camera, do_unlink=True)
            bpy.data.cameras.remove(camera_data)
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = original_resolution
    

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
