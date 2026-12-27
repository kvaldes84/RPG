"""Build Myriam's first full-volume 3D proportion blockout in Blender 5.3.

All visible forms are custom lofted/swept meshes or authored curves. No scaled
primitive objects are used as character geometry. This is a proportion/design
blockout only; it is not the final sculpt, retopology, rig, textures, or animation.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

INK = (0.055, 0.025, 0.035, 1.0)
COLORS = {
    "skin": (0.91, 0.72, 0.62, 1.0),
    "skin_shadow": (0.68, 0.43, 0.37, 1.0),
    "hair": (0.43, 0.045, 0.035, 1.0),
    "hair_dark": (0.19, 0.025, 0.025, 1.0),
    "hair_gold": (0.92, 0.52, 0.12, 1.0),
    "horn": (0.30, 0.035, 0.055, 1.0),
    "horn_gold": (0.78, 0.48, 0.20, 1.0),
    "crimson": (0.52, 0.035, 0.045, 1.0),
    "crimson_dark": (0.27, 0.018, 0.035, 1.0),
    "cream": (0.91, 0.85, 0.72, 1.0),
    "gold": (0.83, 0.52, 0.15, 1.0),
    "orange": (0.65, 0.20, 0.075, 1.0),
    "leather": (0.30, 0.15, 0.075, 1.0),
    "boot": (0.12, 0.065, 0.045, 1.0),
    "copper": (0.56, 0.27, 0.15, 1.0),
    "steel": (0.43, 0.46, 0.49, 1.0),
    "white": (0.97, 0.92, 0.82, 1.0),
    "amber": (0.72, 0.30, 0.045, 1.0),
    "pupil": (0.075, 0.025, 0.018, 1.0),
    "rose": (0.62, 0.30, 0.34, 1.0),
    "blush": (0.72, 0.34, 0.34, 1.0),
}

def _collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError(f"Missing production collection: {name}")
    return collection


def _material(name, color, metallic=0.0, roughness=0.72):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _materials():
    mats = {}
    for key, color in COLORS.items():
        metal = 0.72 if key in {"gold", "copper", "steel"} else 0.0
        rough = 0.28 if metal else 0.78
        mats[key] = _material("MAT_Blockout_" + key.upper(), color, metal, rough)
    mats["ink"] = _material("MAT_Blockout_INK", INK, 0.0, 0.9)
    return mats


def _finish_mesh(mesh):
    mesh.validate(clean_customdata=True)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if bm.faces:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True


def _mesh_object(name, vertices, faces, collection, material, root):
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    _finish_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = root
    if material:
        obj.data.materials.append(material)
    obj["myriam_geometry_method"] = "custom_surface_mesh"
    obj["myriam_stage"] = "blockout"
    return obj


def _loft_z(name, rings, segments, collection, material, root, pleats=0):
    """Create a closed, quad-dominant surface from authored Z-axis profiles.

    Ring tuple: (z, center_x, center_y, radius_x, radius_y[, pleat_amount]).
    """
    vertices, faces = [], []
    for ring in rings:
        z, cx, cy, rx, ry = ring[:5]
        amount = ring[5] if len(ring) > 5 else 0.0
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            wave = 1.0 + amount * math.cos(pleats * angle) if pleats else 1.0
            vertices.append((
                cx + rx * wave * math.cos(angle),
                cy + ry * wave * math.sin(angle),
                z,
            ))
    for r in range(len(rings) - 1):
        for i in range(segments):
            a = r * segments + i
            b = r * segments + (i + 1) % segments
            c = (r + 1) * segments + (i + 1) % segments
            d = (r + 1) * segments + i
            faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(segments))))
    top = (len(rings) - 1) * segments
    faces.append(tuple(top + i for i in range(segments)))
    return _mesh_object(name, vertices, faces, collection, material, root)


def _sweep(name, points, radii, collection, material, root, segments=14):
    """Create a tapered organic mesh along an authored centerline."""
    points = [Vector(p) for p in points]
    vertices, faces = [], []
    for i, center in enumerate(points):
        if i == 0:
            tangent = (points[1] - points[0]).normalized()
        elif i == len(points) - 1:
            tangent = (points[-1] - points[-2]).normalized()
        else:
            tangent = (points[i + 1] - points[i - 1]).normalized()
        reference = Vector((0.0, 1.0, 0.0))
        if abs(tangent.dot(reference)) > 0.92:
            reference = Vector((1.0, 0.0, 0.0))
        axis_u = tangent.cross(reference).normalized()
        axis_v = tangent.cross(axis_u).normalized()
        rx, ry = radii[i]
        for j in range(segments):
            angle = (2.0 * math.pi * j) / segments
            pos = center + axis_u * (rx * math.cos(angle)) + axis_v * (ry * math.sin(angle))
            vertices.append(tuple(pos))
    for r in range(len(points) - 1):
        for i in range(segments):
            a = r * segments + i
            b = r * segments + (i + 1) % segments
            c = (r + 1) * segments + (i + 1) % segments
            d = (r + 1) * segments + i
            faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(segments))))
    top = (len(points) - 1) * segments
    faces.append(tuple(top + i for i in range(segments)))
    return _mesh_object(name, vertices, faces, collection, material, root)


def _curve(name, points, collection, material, root, radius=0.003):
    data = bpy.data.curves.new(name + "_CURVE", type="CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = radius
    data.bevel_resolution = 4
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent = root
    if material:
        data.materials.append(material)
    obj["myriam_geometry_method"] = "authored_beveled_curve"
    obj["myriam_stage"] = "blockout"
    return obj


def _front_disc(name, center, rx, rz, depth, collection, material, root, rings=5, segments=24):
    """A convex, closed disc facing the character's -Y front."""
    cx, cy, cz = center
    vertices = [(cx, cy - depth, cz)]
    for r in range(1, rings + 1):
        scale = r / rings
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            x = rx * scale * math.cos(a)
            z = rz * scale * math.sin(a)
            y = cy - depth * (1.0 - scale * scale) * 0.85
            vertices.append((cx + x, y, cz + z))
    faces = []
    for i in range(segments):
        faces.append((0, 1 + i, 1 + (i + 1) % segments))
    for r in range(rings - 1):
        start_a = 1 + r * segments
        start_b = start_a + segments
        for i in range(segments):
            a = start_a + i
            b = start_a + (i + 1) % segments
            c = start_b + (i + 1) % segments
            d = start_b + i
            faces.append((a, d, c, b))
    back_center = len(vertices)
    vertices.append((cx, cy + 0.004, cz))
    outer = 1 + (rings - 1) * segments
    for i in range(segments):
        faces.append((back_center, outer + (i + 1) % segments, outer + i))
    return _mesh_object(name, vertices, faces, collection, material, root)


def _almond_eye(name, cx, cy, cz, width, height, collection, material, root):
    nx, nz = 16, 8
    vertices, faces = [], []
    layer_size = (nx + 1) * (nz + 1)
    for back in (False, True):
        for ix in range(nx + 1):
            u = -1.0 + 2.0 * ix / nx
            edge = math.sqrt(max(0.0, 1.0 - u * u))
            for iz in range(nz + 1):
                v = -1.0 + 2.0 * iz / nz
                z = cz + height * edge * v
                bulge = (1.0 - u * u) * (1.0 - v * v)
                y = cy + 0.004 if back else cy - 0.009 * bulge
                vertices.append((cx + width * u, y, z))
    for layer in (0, 1):
        offset = layer * layer_size
        for ix in range(nx):
            for iz in range(nz):
                a = offset + ix * (nz + 1) + iz
                b = offset + (ix + 1) * (nz + 1) + iz
                c = offset + (ix + 1) * (nz + 1) + iz + 1
                d = offset + ix * (nz + 1) + iz + 1
                faces.append((a, b, c, d) if layer == 0 else (d, c, b, a))
    for ix in range(nx):
        for iz in (0, nz):
            a = ix * (nz + 1) + iz
            b = (ix + 1) * (nz + 1) + iz
            faces.append((a, b, b + layer_size, a + layer_size))
    for iz in range(nz):
        for ix in (0, nx):
            a = ix * (nz + 1) + iz
            b = ix * (nz + 1) + iz + 1
            faces.append((a, b, b + layer_size, a + layer_size))
    return _mesh_object(name, vertices, faces, collection, material, root)


def _extruded_front_shape(name, points_xz, center_y, thickness, collection, material, root):
    count = len(points_xz)
    vertices = [(x, center_y - thickness / 2, z) for x, z in points_xz]
    vertices += [(x, center_y + thickness / 2, z) for x, z in points_xz]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, j + count, i + count))
    return _mesh_object(name, vertices, faces, collection, material, root)


def build_blockout():
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError(f"Blender 5.3.x required; detected {bpy.app.version_string}")
    scene = bpy.context.scene
    if scene.get("myriam_model_status") != "not_started":
        raise RuntimeError("This source project is not a clean scaffold; refusing to overwrite a model.")
    root_collection = _collection("MYRIAM_3D")
    groups = {
        "body": _collection("01_BODY"),
        "face": _collection("02_FACE"),
        "hair": _collection("03_HAIR"),
        "clothes": _collection("04_CLOTHING"),
        "accessories": _collection("05_ACCESSORIES"),
    }
    mats = _materials()
    root = bpy.data.objects.new("MYRIAM_ROOT_BLOCKOUT", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.08
    root["myriam_character_id"] = "myriam-sheltear"
    root["myriam_stage"] = "full_3d_proportion_blockout"
    root_collection.objects.link(root)

    # Body foundation: custom lofts and sweeps, with deliberate anime proportions.
    _loft_z("Body_Torso_Pelvis_Blockout", [
        (0.70,0.0,0.0,0.135,0.082),
        (0.77,0.0,0.0,0.145,0.088),
        (0.85,0.0,0.0,0.125,0.077),
        (0.96,0.0,0.0,0.092,0.064),
        (1.06,0.0,0.0,0.112,0.073),
        (1.18,0.0,0.0,0.137,0.083),
        (1.27,0.0,0.0,0.145,0.082),
        (1.34,0.0,0.0,0.112,0.060),
    ], 32, groups["body"], mats["skin"], root)
    _sweep("Neck_Blockout", [(0,0,1.30),(0,0,1.37),(0,0,1.46)],
           [(0.048,0.045),(0.043,0.042),(0.045,0.044)], groups["body"], mats["skin"], root)
    # Long, lean legs with visible knee/ankle transitions.
    for side, label in [(-1,"L"),(1,"R")]:
        x = side * 0.078
        _sweep(f"Leg_{label}_Anatomy", [
            (x,0.0,0.76),(x*1.05,-0.002,0.60),(x*1.12,-0.008,0.43),
            (x*1.10,-0.012,0.28),(x*1.15,-0.018,0.11)
        ], [(0.070,0.073),(0.060,0.062),(0.047,0.050),(0.043,0.045),(0.035,0.038)],
           groups["body"], mats["skin"], root, 16)
        # Boot volume is modeled as a custom loft, not a primitive.
        _sweep(f"Boot_{label}_Shaft", [
            (x*1.15,0.0,0.22),(x*1.15,-0.008,0.16),(x*1.15,-0.015,0.11)
        ], [(0.037,0.038),(0.038,0.040),(0.035,0.037)],
           groups["body"], mats["boot"], root, 16)
        _sweep(f"Boot_{label}_Foot", [
            (x*1.15,-0.012,0.11),(x*1.15,-0.060,0.082),
            (x*1.15,-0.140,0.060),(x*1.15,-0.205,0.055)
        ], [(0.030,0.040),(0.030,0.048),(0.025,0.052),(0.018,0.040)],
           groups["body"], mats["boot"], root, 16)
        # Arms remain relaxed and slightly away from the waist.
        _sweep(f"Arm_{label}_Anatomy", [
            (side*0.145,0.0,1.29),(side*0.225,-0.005,1.18),
            (side*0.285,-0.025,1.06),(side*0.325,-0.045,0.93),
            (side*0.345,-0.06,0.84)
        ], [(0.052,0.052),(0.045,0.046),(0.037,0.038),(0.030,0.032),(0.027,0.029)],
           groups["body"], mats["skin"], root, 14)
        _sweep(f"Hand_{label}_Palm", [
            (side*0.345,-0.06,0.85),(side*0.355,-0.075,0.81),(side*0.36,-0.085,0.78)
        ], [(0.028,0.022),(0.031,0.020),(0.026,0.018)],
           groups["body"], mats["skin"], root, 12)
        for finger in range(4):
            fx = side*(0.342 + finger*0.012)
            z0 = 0.785 - abs(finger-1.5)*0.004
            _sweep(f"Hand_{label}_Finger_{finger+1}", [
                (fx,-0.088,z0),(fx+side*0.002,-0.092,z0-0.022),
                (fx+side*0.003,-0.09,z0-0.043)
            ], [(0.007,0.007),(0.006,0.006),(0.004,0.004)],
               groups["body"], mats["skin"], root, 8)

    # Head is a custom profiled volume with a tapered jaw and cheek width.
    _loft_z("Head_Sculpt_Blockout", [
        (1.445,0.0,0.002,0.025,0.030),
        (1.470,0.0,-0.002,0.055,0.052),
        (1.510,0.0,-0.003,0.080,0.070),
        (1.560,0.0,0.0,0.100,0.082),
        (1.620,0.0,0.004,0.103,0.085),
        (1.675,0.0,0.006,0.090,0.075),
        (1.715,0.0,0.006,0.055,0.050),
        (1.740,0.0,0.006,0.012,0.014),
    ], 40, groups["face"], mats["skin"], root)
    # Pointed ears, custom tapered surfaces.
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Ear_{label}_Outer", [
            (side*0.080,0.0,1.585),(side*0.115,-0.005,1.59),(side*0.145,0.005,1.62)
        ], [(0.022,0.020),(0.016,0.013),(0.001,0.001)],
           groups["face"], mats["skin"], root, 12)
        # Large almond-shaped anime eyes, with layered iris and slit pupil.
        eye_x = side*0.050
        _almond_eye(f"Eye_{label}_White", eye_x, -0.070, 1.592, 0.042, 0.025,
                    groups["face"], mats["white"], root)
        _front_disc(f"Eye_{label}_Amber_Iris", (eye_x, -0.082, 1.592), 0.016, 0.019, 0.0035,
                    groups["face"], mats["amber"], root, 4, 24)
        _front_disc(f"Eye_{label}_Slit_Pupil", (eye_x, -0.087, 1.592), 0.0045, 0.014, 0.002,
                    groups["face"], mats["pupil"], root, 3, 16)
        _front_disc(f"Eye_{label}_Highlight", (eye_x-0.005, -0.091, 1.601), 0.004, 0.005, 0.0015,
                    groups["face"], mats["white"], root, 2, 12)
        _curve(f"Eye_{label}_Upper_Lid", [
            (eye_x-0.041,-0.079,1.590),(eye_x-0.020,-0.087,1.615),
            (eye_x+0.006,-0.087,1.618),(eye_x+0.040,-0.079,1.594)
        ], groups["face"], mats["hair_dark"], root, 0.0045)
        _curve(f"Eye_{label}_Lower_Lid", [
            (eye_x-0.037,-0.078,1.589),(eye_x,-0.082,1.570),
            (eye_x+0.036,-0.078,1.589)
        ], groups["face"], mats["skin_shadow"], root, 0.0025)
        _curve(f"Brow_{label}", [
            (eye_x-0.036,-0.074,1.642),(eye_x-0.006,-0.082,1.650),
            (eye_x+0.032,-0.075,1.640)
        ], groups["face"], mats["hair_dark"], root, 0.005)
    # Nose bridge and tip are a small authored wedge; mouth is a curved smirk.
    _extruded_front_shape("Nose_Bridge_Blockout", [
        (-0.005,1.565),(0.005,1.565),(0.007,1.548),(0.0,1.544),(-0.007,1.548)
    ], -0.086, 0.008, groups["face"], mats["skin_shadow"], root)
    _curve("Myriam_Smirk", [
        (-0.025,-0.087,1.526),(0.0,-0.093,1.520),(0.022,-0.090,1.530),
        (0.036,-0.084,1.540)
    ], groups["face"], mats["hair_dark"], root, 0.0025)
    _extruded_front_shape("Small_Fang", [
        (0.020,1.531),(0.028,1.532),(0.026,1.518)
    ], -0.091, 0.004, groups["face"], mats["white"], root)
    _front_disc("Beauty_Mark_Left", (-0.080,-0.082,1.565), 0.0025,0.0025,0.001,
                groups["face"], mats["hair_dark"], root, 2, 10)
    for side, label in [(-1,"L"),(1,"R")]:
        _front_disc(f"Cheek_Blush_{label}", (side*0.067,-0.080,1.552), 0.012,0.006,0.001,
                    groups["face"], mats["blush"], root, 2, 16)
    for i in range(5):
        _front_disc(f"Freckle_{i+1}", (-0.026+i*0.012,-0.082,1.558), 0.0018,0.0018,0.0008,
                    groups["face"], mats["skin_shadow"], root, 2, 8)

    # Hair cap and back bob mass: layered, volumetric forms.
    _loft_z("Hair_Cap_Blockout", [
        (1.625,0.0,0.012,0.105,0.085),(1.665,0.0,0.012,0.110,0.090),
        (1.705,0.0,0.014,0.090,0.080),(1.735,0.0,0.014,0.045,0.045)
    ], 40, groups["hair"], mats["hair"], root)
    _loft_z("Hair_Back_Bob_Mass", [
        (1.405,0.0,0.085,0.090,0.065),(1.455,0.0,0.085,0.105,0.075),
        (1.535,0.0,0.080,0.110,0.075),(1.625,0.0,0.075,0.105,0.070)
    ], 40, groups["hair"], mats["hair"], root)
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Hair_Face_Frame_{label}", [
            (side*0.085,-0.050,1.680),(side*0.098,-0.073,1.625),
            (side*0.105,-0.066,1.545),(side*0.112,-0.035,1.430)
        ], [(0.026,0.022),(0.025,0.020),(0.020,0.016),(0.001,0.002)],
           groups["hair"], mats["hair"], root, 12)
    # Distinct swept bangs and ahoge.
    for i in range(5):
        x = -0.080 + i*0.040
        _sweep(f"Hair_Bang_{i+1}", [
            (x*0.45,-0.060,1.735),(x,-0.086,1.695),
            (x*1.08,-0.103,1.655),(x*1.02,-0.098,1.610 + (i%2)*0.018)
        ], [(0.024,0.016),(0.022,0.014),(0.014,0.009),(0.001,0.001)],
           groups["hair"], mats["hair"], root, 12)
    _sweep("Hair_Ahoge", [
        (0.006,0.005,1.720),(0.020,0.018,1.765),(0.050,0.026,1.755)
    ], [(0.010,0.009),(0.008,0.007),(0.001,0.001)],
       groups["hair"], mats["hair"], root, 10)
    # Short high ponytail and gold-tipped end.
    _sweep("Ponytail_Main", [
        (0.025,0.072,1.690),(0.040,0.120,1.770),(0.100,0.180,1.740),
        (0.160,0.230,1.670),(0.180,0.260,1.600)
    ], [(0.040,0.035),(0.036,0.030),(0.030,0.026),(0.020,0.018),(0.003,0.003)],
       groups["hair"], mats["hair"], root, 14)
    _sweep("Ponytail_Gold_Tip", [
        (0.160,0.230,1.670),(0.185,0.270,1.625),(0.205,0.290,1.590)
    ], [(0.018,0.015),(0.012,0.010),(0.001,0.001)],
       groups["hair"], mats["hair_gold"], root, 12)
    # Garnet horns swept back (+Y), with gold tips.
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Horn_{label}_Garnet", [
            (side*0.070,0.030,1.700),(side*0.095,0.080,1.735),
            (side*0.118,0.135,1.785),(side*0.130,0.185,1.805)
        ], [(0.021,0.020),(0.018,0.016),(0.011,0.010),(0.002,0.002)],
           groups["hair"], mats["horn"], root, 12)
        _sweep(f"Horn_{label}_Gold_Tip", [
            (side*0.126,0.174,1.792),(side*0.138,0.212,1.824)
        ], [(0.009,0.008),(0.001,0.001)],
           groups["hair"], mats["horn_gold"], root, 10)
    # Dove-like hair clip, a custom extruded silhouette.
    _extruded_front_shape("Gold_Dove_Hair_Clip", [
        (-0.085,1.674),(-0.060,1.684),(-0.045,1.677),(-0.058,1.666),
        (-0.075,1.663),(-0.090,1.668)
    ], -0.087, 0.008, groups["hair"], mats["gold"], root)

    # Clothing: cream high-neck shirt, cropped crimson tunic, pleated wrap skirt.
    _loft_z("Cream_Inner_Shirt", [
        (0.990,0.0,0.0,0.100,0.068),(1.035,0.0,0.0,0.115,0.074),
        (1.205,0.0,0.0,0.140,0.085),(1.285,0.0,0.0,0.135,0.075),
        (1.345,0.0,0.0,0.060,0.052)
    ], 32, groups["clothes"], mats["cream"], root)
    _loft_z("Crimson_Cropped_Tunic", [
        (0.985,0.0,-0.004,0.108,0.072),(1.035,0.0,-0.004,0.125,0.080),
        (1.195,0.0,-0.002,0.150,0.088),(1.270,0.0,0.0,0.145,0.080)
    ], 32, groups["clothes"], mats["crimson"], root)
    # Tunic trim and high collar.
    _curve("Gold_V_Neck_Trim", [
        (-0.080,-0.086,1.285),(-0.045,-0.097,1.235),(0.0,-0.102,1.205),
        (0.045,-0.097,1.235),(0.080,-0.086,1.285)
    ], groups["clothes"], mats["gold"], root, 0.004)
    _sweep("Cream_High_Collar", [
        (0.0,0.0,1.315),(0.0,0.0,1.355),(0.0,0.0,1.390)
    ], [(0.052,0.052),(0.052,0.052),(0.049,0.049)],
       groups["clothes"], mats["cream"], root, 20)
    _curve("Tunic_Gold_Hem", [
        (-0.125,-0.035,0.985),(-0.070,-0.078,0.982),(0.0,-0.086,0.982),
        (0.070,-0.078,0.982),(0.125,-0.035,0.985)
    ], groups["clothes"], mats["gold"], root, 0.004)
    # Long cream sleeves, exposed hands.
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Shirt_Sleeve_{label}", [
            (side*0.145,0.0,1.285),(side*0.220,-0.008,1.185),
            (side*0.285,-0.030,1.060),(side*0.325,-0.052,0.930)
        ], [(0.058,0.056),(0.050,0.048),(0.040,0.039),(0.031,0.032)],
           groups["clothes"], mats["cream"], root, 14)
    # Hip belt and pleated short wrap skirt.
    _loft_z("Tan_Waist_Belt", [
        (0.925,0.0,0.0,0.139,0.086),(0.955,0.0,0.0,0.140,0.087)
    ], 40, groups["clothes"], mats["leather"], root)
    _front_disc("Gold_Belt_Buckle", (0.0,-0.091,0.940), 0.030,0.026,0.006,
                groups["clothes"], mats["gold"], root, 3, 24)
    _loft_z("Crimson_Pleated_Wrap_Skirt", [
        (0.650,0.0,0.0,0.175,0.108,0.135),
        (0.700,0.0,0.0,0.160,0.098,0.125),
        (0.825,0.0,0.0,0.140,0.086,0.055),
        (0.900,0.0,0.0,0.138,0.084,0.020)
    ], 48, groups["clothes"], mats["crimson_dark"], root, pleats=9)
    _curve("Skirt_Gold_Hem_Front", [
        (-0.160,-0.075,0.662),(-0.090,-0.105,0.648),(0.0,-0.115,0.652),
        (0.090,-0.105,0.648),(0.160,-0.075,0.662)
    ], groups["clothes"], mats["gold"], root, 0.003)
    # Cream thigh-highs and crimson top bands.
    for side, label in [(-1,"L"),(1,"R")]:
        x = side*0.082
        _sweep(f"Thigh_High_{label}", [
            (x,0.0,0.645),(x*1.02,-0.004,0.56),(x*1.08,-0.008,0.40),
            (x*1.12,-0.014,0.25),(x*1.15,-0.018,0.13)
        ], [(0.061,0.064),(0.058,0.060),(0.050,0.052),(0.043,0.045),(0.035,0.038)],
           groups["clothes"], mats["cream"], root, 16)
        _curve(f"Stocking_Crimson_Band_{label}", [
            (x-0.052,-0.028,0.625),(x,-0.066,0.625),(x+0.052,-0.028,0.625)
        ], groups["clothes"], mats["crimson"], root, 0.004)

    # One-sided right pauldron, forearm bracers, scarf, tail, and paired daggers.
    right_x = -0.165
    _loft_z("Right_Burnt_Orange_Pauldron", [
        (1.235,right_x,0.0,0.035,0.042),(1.270,right_x,0.0,0.060,0.058),
        (1.315,right_x,0.0,0.065,0.060),(1.345,right_x,0.0,0.040,0.042)
    ], 28, groups["accessories"], mats["orange"], root)
    _curve("Pauldron_Gold_Edge", [
        (right_x-0.070,-0.035,1.305),(right_x,-0.085,1.345),
        (right_x+0.070,-0.035,1.305)
    ], groups["accessories"], mats["gold"], root, 0.004)
    _front_disc("Pauldron_Venus_Emblem", (right_x,-0.083,1.300), 0.020,0.020,0.004,
                groups["accessories"], mats["gold"], root, 3, 20)
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Forearm_Bracer_{label}", [
            (side*0.285,-0.030,1.055),(side*0.315,-0.045,0.990),
            (side*0.335,-0.055,0.925)
        ], [(0.043,0.041),(0.038,0.037),(0.032,0.032)],
           groups["accessories"], mats["orange"], root, 14)
    # Tail sweeps behind the body; the heart-spade tip is a true extruded mesh.
    _sweep("Demon_Tail", [
        (0.0,0.060,0.790),(0.025,0.145,0.730),(0.075,0.215,0.650),
        (0.110,0.250,0.560),(0.085,0.275,0.500)
    ], [(0.020,0.020),(0.018,0.018),(0.015,0.015),(0.012,0.012),(0.009,0.009)],
       groups["accessories"], mats["horn"], root, 12)
    _extruded_front_shape("Heart_Spade_Tail_Tip", [
        (0.070,0.510),(0.050,0.535),(0.075,0.565),(0.100,0.535),(0.090,0.500)
    ], 0.270, 0.010, groups["accessories"], mats["horn"], root)
    # Rear waist scarf and two long orange-gold tails.
    _sweep("Scarf_Knot", [(0.0,0.080,0.940),(0.0,0.105,0.925)],
           [(0.050,0.028),(0.045,0.025)], groups["accessories"], mats["gold"], root, 12)
    for side, label in [(-1,"L"),(1,"R")]:
        _sweep(f"Scarf_Tail_{label}", [
            (side*0.025,0.105,0.935),(side*0.055,0.150,0.830),
            (side*0.070,0.195,0.650),(side*0.060,0.235,0.555)
        ], [(0.028,0.018),(0.025,0.016),(0.018,0.013),(0.002,0.002)],
           groups["accessories"], mats["hair_gold"], root, 12)
    # Gold choker and rose-quartz pendant.
    _curve("Gold_Choker", [
        (-0.045,-0.020,1.405),(-0.035,-0.045,1.395),(0.0,-0.052,1.390),
        (0.035,-0.045,1.395),(0.045,-0.020,1.405)
    ], groups["accessories"], mats["gold"], root, 0.004)
    _curve("Pendant_Chain_Left", [(-0.018,-0.058,1.385),(-0.010,-0.070,1.340),(0.0,-0.075,1.300)],
           groups["accessories"], mats["gold"], root, 0.0025)
    _curve("Pendant_Chain_Right", [(0.018,-0.058,1.385),(0.010,-0.070,1.340),(0.0,-0.075,1.300)],
           groups["accessories"], mats["gold"], root, 0.0025)
    _front_disc("Rose_Quartz_Pendant", (0.0,-0.078,1.285), 0.018,0.024,0.005,
                groups["accessories"], mats["rose"], root, 3, 20)

    # Paired leaf-shaped daggers, sheaths and wing pommels.
    for side, label in [(-1,"L"),(1,"R")]:
        x = side*0.155
        _sweep(f"Dagger_{label}_Sheath", [
            (x,-0.025,0.855),(x+side*0.012,-0.045,0.790),(x+side*0.020,-0.055,0.725)
        ], [(0.020,0.018),(0.018,0.016),(0.012,0.012)],
           groups["accessories"], mats["leather"], root, 10)
        _extruded_front_shape(f"Dagger_{label}_Leaf_Blade", [
            (x-0.012,0.720),(x-0.020,0.665),(x,0.600),(x+0.020,0.665),(x+0.012,0.720)
        ], -0.060, 0.006, groups["accessories"], mats["copper"], root)
        _curve(f"Dagger_{label}_Gold_Grip", [
            (x,-0.065,0.735),(x,-0.067,0.765),(x,-0.060,0.795)
        ], groups["accessories"], mats["gold"], root, 0.005)

    # Stage metadata: normalized proportion study, not a canonical height.
    scene["myriam_model_status"] = "blockout"
    scene["myriam_blockout_stage"] = "M2_proportion_and_silhouette"
    scene["myriam_blockout_height_units"] = 1.78
    scene["myriam_scale_status"] = "unlocked_until_reference_measurement"
    scene["myriam_blockout_note"] = (
        "Full-volume custom mesh blockout. No primitive character assembly. "
        "Not final topology, UVs, textures, rig, animation, or approved scale."
    )
    root["myriam_model_status"] = "blockout"
    scene.camera = bpy.data.objects.get("CAM_FRONT")
    if scene.camera:
        scene.camera.data.ortho_scale = 2.20
    # Open the file in a colored front-camera view; users can orbit freely.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            try:
                space.shading.type = "SOLID"
                space.shading.color_type = "MATERIAL"
                space.shading.light = "STUDIO"
                space.shading.show_shadows = True
                space.shading.show_cavity = True
                if space.region_3d:
                    space.region_3d.view_perspective = "CAMERA"
            except (AttributeError, TypeError, ValueError):
                pass
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1600
    scene.render.resolution_percentage = 100
    return root


def validate_blockout_scene():
    scene = bpy.context.scene
    root = bpy.data.objects.get("MYRIAM_ROOT_BLOCKOUT")
    if root is None or root.get("myriam_model_status") != "blockout":
        raise RuntimeError("Missing Myriam full 3D blockout root.")
    meshes = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.parent == root]
    curves = [obj for obj in bpy.data.objects if obj.type == "CURVE" and obj.parent == root]
    if len(meshes) < 35:
        raise RuntimeError(f"Expected at least 35 authored mesh parts, found {len(meshes)}.")
    if len(curves) < 10:
        raise RuntimeError(f"Expected at least 10 authored detail curves, found {len(curves)}.")
    if scene.get("myriam_model_status") != "blockout":
        raise RuntimeError("Scene does not report blockout status.")
    if scene.get("myriam_scale_status") != "unlocked_until_reference_measurement":
        raise RuntimeError("Blockout must not claim a locked canonical scale.")
    if scene.camera != bpy.data.objects.get("CAM_FRONT"):
        raise RuntimeError("Saved blockout must open in the front review camera.")
    vertices = [v.co.z + obj.location.z for obj in meshes for v in obj.data.vertices]
    if not vertices or min(vertices) < -0.02 or max(vertices) < 1.75:
        raise RuntimeError("Blockout vertical proportions are outside the expected study range.")
    return {
        "mesh_parts": len(meshes),
        "curve_details": len(curves),
        "vertices": sum(len(obj.data.vertices) for obj in meshes),
        "faces": sum(len(obj.data.polygons) for obj in meshes),
        "height_units": round(max(vertices) - min(vertices), 3),
        "status": scene["myriam_model_status"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    output = Path(args.output).expanduser().resolve()
    if output.suffix.lower() != ".blend":
        raise ValueError("Blockout output must be a .blend file.")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing blockout: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    build_blockout()
    report = validate_blockout_scene()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), check_existing=False)
    print("MYRIAM_BLOCKOUT_RESULT", report)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
