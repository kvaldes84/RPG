"""Build Myriam's first fully-3D head feature pass in Blender 5.3."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def _material(name, color, roughness=0.42, metallic=0.0):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    if principled:
        principled.inputs["Base Color"].default_value = (*color, 1.0)
        principled.inputs["Roughness"].default_value = roughness
        principled.inputs["Metallic"].default_value = metallic
    return material


def _collection(root, name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
    if collection.name not in [child.name for child in root.children]:
        root.children.link(collection)
    return collection


def _link_object(collection, obj):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    collection.objects.link(obj)


def _set_mesh_origin(obj, anchor_world):
    anchor = Vector(anchor_world)
    for vertex in obj.data.vertices:
        vertex.co -= anchor
    obj.location = anchor


def _set_curve_origin(obj, anchor_world):
    anchor = Vector(anchor_world)
    for spline in obj.data.splines:
        for point in spline.points:
            point.co = (
                point.co.x - anchor.x,
                point.co.y - anchor.y,
                point.co.z - anchor.z,
                point.co.w,
            )
        for point in spline.bezier_points:
            point.co -= anchor
            point.handle_left -= anchor
            point.handle_right -= anchor
    obj.location = anchor


def _attach_to_bone(obj, armature, bone_name):
    """Attach a rigid feature through a one-bone armature skin, not fragile bone parenting."""
    if obj.type == "CURVE":
        for selected in list(bpy.context.selected_objects):
            selected.select_set(False)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        obj.select_set(False)
    bpy.context.view_layer.update()
    world_matrix = obj.matrix_world.copy()
    obj.parent = armature
    obj.parent_type = "OBJECT"
    bpy.context.view_layer.update()
    obj.matrix_world = world_matrix
    bpy.context.view_layer.update()
    if obj.type != "MESH":
        raise RuntimeError(f"{obj.name} must be mesh geometry before rig attachment.")
    group = obj.vertex_groups.new(name=bone_name)
    if obj.data.vertices:
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    modifier = obj.modifiers.new("Myriam_Head_Attachment", "ARMATURE")
    modifier.object = armature
    modifier.use_deform_preserve_volume = True


def _world_from_armature(armature, coordinates):
    return armature.matrix_world @ Vector(coordinates)


def _add_eye_bones(armature, mapping):
    nondeform = {item["name"]: item for item in mapping["nonDeformBones"]}
    bpy.context.view_layer.objects.active = armature
    armature.select_set(True)
    if armature.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        edit_bones = armature.data.edit_bones
        head_bone = edit_bones.get("head")
        if head_bone is None:
            raise RuntimeError("Body rig is missing the head bone.")
        for name in ("eye_l", "eye_r"):
            if edit_bones.get(name):
                edit_bones.remove(edit_bones[name])
            definition = nondeform[name]
            bone = edit_bones.new(name)
            bone.head = Vector(definition["placement"]["head"])
            bone.tail = Vector(definition["placement"]["tail"])
            bone.parent = head_bone
            bone.use_deform = False
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")


def _raycast_surface(body, origin_world, direction_world, align_normal_to_ray=True):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(depsgraph)
    origin_local = body.matrix_world.inverted() @ origin_world
    direction_local = body.matrix_world.inverted().to_3x3() @ direction_world
    direction_local.normalize()
    hit, location, normal, face_index = evaluated.ray_cast(origin_local, direction_local)
    if not hit:
        # The eye marker can sit just outside the surface after rest-space fitting.
        retry_origin = origin_world + direction_world.normalized() * -0.025
        origin_local = body.matrix_world.inverted() @ retry_origin
        hit, location, normal, face_index = evaluated.ray_cast(origin_local, direction_local)
    if not hit:
        raise RuntimeError("Could not raycast the face surface for a required facial feature.")
    world_location = body.matrix_world @ location
    normal_matrix = body.matrix_world.to_3x3().inverted().transposed()
    world_normal = (normal_matrix @ normal).normalized()
    if align_normal_to_ray and world_normal.dot(direction_world) < 0:
        world_normal.negate()
    return world_location, world_normal, face_index


def _surface_frame(normal):
    right = Vector((1.0, 0.0, 0.0))
    right = (right - normal * right.dot(normal)).normalized()
    up = normal.cross(right).normalized()
    if up.z < 0:
        up.negate()
        right.negate()
    return right, up


def _make_almond_eye(collection, armature, bone_name, center, normal, width, height, materials):
    right, up = _surface_frame(normal)
    sclera, iris, pupil, highlight, outline, skin, brow = materials
    vertices = []
    faces = []
    u_steps, v_steps = 28, 10
    for iu in range(u_steps + 1):
        u = iu / u_steps
        shape = math.sin(math.pi * u) ** 0.72
        upper = height * 0.56 * shape
        lower = -height * 0.44 * shape
        for iv in range(v_steps + 1):
            v = iv / v_steps
            x = (u - 0.5) * width
            z = lower + (upper - lower) * v
            bulge = 0.0015 * math.sin(math.pi * u) * math.sin(math.pi * v)
            point = center + right * x + up * z + normal * bulge
            vertices.append(tuple(point))
    row = v_steps + 1
    for iu in range(u_steps):
        for iv in range(v_steps):
            a = iu * row + iv
            b = (iu + 1) * row + iv
            faces.append((a, b, b + 1, a + 1))

    mesh = bpy.data.meshes.new(f"{bone_name}_Sclera_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(sclera)
    mesh.update()
    eye = bpy.data.objects.new(f"Myriam_{bone_name}_Sclera", mesh)
    collection.objects.link(eye)
    _set_mesh_origin(eye, center)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    solidify = eye.modifiers.new("Sclera_Thickness", "SOLIDIFY")
    solidify.thickness = 0.0010
    subdiv = eye.modifiers.new("Sclera_Smooth", "SUBSURF")
    subdiv.levels = 1
    _attach_to_bone(eye, armature, "head")

    def make_disc(label, disc_center, radius_x, radius_z, material, depth=0.0012, segments=40):
        verts = [tuple(disc_center + normal * depth)]
        rings = (0.52, 1.0)
        for ring in rings:
            for i in range(segments):
                angle = (2.0 * math.pi * i) / segments
                point = (
                    disc_center
                    + right * (math.cos(angle) * radius_x * ring)
                    + up * (math.sin(angle) * radius_z * ring)
                    + normal * (depth * (1.0 - ring * 0.35))
                )
                verts.append(tuple(point))
        polys = []
        for i in range(segments):
            polys.append((0, 1 + i, 1 + ((i + 1) % segments)))
        for i in range(segments):
            a = 1 + i
            b = 1 + ((i + 1) % segments)
            c = 1 + segments + ((i + 1) % segments)
            d = 1 + segments + i
            polys.append((a, d, c, b))
        data = bpy.data.meshes.new(f"{label}_Mesh")
        data.from_pydata(verts, [], polys)
        data.materials.append(material)
        data.update()
        obj = bpy.data.objects.new(label, data)
        collection.objects.link(obj)
        _set_mesh_origin(obj, disc_center)
        for poly in data.polygons:
            poly.use_smooth = True
        _attach_to_bone(obj, armature, "head")
        return obj

    # Large amber iris, vertical slit pupil, and restrained anime highlights.
    iris_center = center + up * (-0.0025) + normal * 0.0020
    make_disc(f"Myriam_{bone_name}_Iris", iris_center, 0.0095, 0.0090, iris, 0.0006)
    pupil_center = iris_center + normal * 0.001
    make_disc(f"Myriam_{bone_name}_SlitPupil", pupil_center, 0.0018, 0.0055, pupil, 0.0005)
    make_disc(
        f"Myriam_{bone_name}_Highlight_Main",
        iris_center + right * (-0.0045) + up * 0.006 + normal * 0.0015,
        0.0022, 0.0028, highlight, 0.0005, 28
    )
    make_disc(
        f"Myriam_{bone_name}_Highlight_Secondary",
        iris_center + right * 0.0045 + up * (-0.005) + normal * 0.0015,
        0.0012, 0.0014, highlight, 0.0005, 20
    )

    def curve_line(label, points, material, thickness):
        curve = bpy.data.curves.new(label, "CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 16
        curve.bevel_depth = thickness
        curve.bevel_resolution = 3
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for point, coordinate in zip(spline.points, points):
            point.co = (*coordinate, 1.0)
        obj = bpy.data.objects.new(label, curve)
        collection.objects.link(obj)
        anchor = sum((Vector(point) for point in points), Vector()) / len(points)
        _set_curve_origin(obj, anchor)
        obj.data.materials.append(material)
        _attach_to_bone(obj, armature, "head")
        return obj

    upper_points = []
    lower_points = []
    for i in range(17):
        u = i / 16
        shape = math.sin(math.pi * u) ** 0.72
        x = (u - 0.5) * width
        upper = height * 0.56 * shape - 0.012 * shape
        lower = -height * 0.44 * shape + 0.001
        upper_points.append(tuple(center + right * x + up * upper + normal * 0.0025))
        lower_points.append(tuple(center + right * x + up * lower + normal * 0.0010))
    # A skin-toned upper lid overlaps the sclera and iris to create a half-lidded expression.
    lid_vertices = []
    lid_faces = []
    for iu in range(29):
        u = iu / 28
        shape = math.sin(math.pi * u) ** 0.72
        x = (u - 0.5) * width
        top = height * 0.56 * shape + 0.001
        bottom = top - 0.012 * shape
        for z in (bottom, top):
            lid_vertices.append(tuple(center + right * x + up * z + normal * 0.0025))
    for iu in range(28):
        a = iu * 2
        lid_faces.append((a, a + 2, a + 3, a + 1))
    lid_mesh = bpy.data.meshes.new(f"{bone_name}_UpperLid_Mesh")
    lid_mesh.from_pydata(lid_vertices, [], lid_faces)
    lid_mesh.materials.append(skin)
    lid_mesh.update()
    lid_obj = bpy.data.objects.new(f"Myriam_{bone_name}_UpperLid", lid_mesh)
    collection.objects.link(lid_obj)
    _set_mesh_origin(lid_obj, center)
    _attach_to_bone(lid_obj, armature, "head")

    curve_line(f"Myriam_{bone_name}_UpperLiner", upper_points, outline, 0.0018)
    curve_line(f"Myriam_{bone_name}_LowerLid", lower_points, outline, 0.0006)

    brow_points = []
    for i in range(13):
        u = i / 12
        shape = math.sin(math.pi * u)
        x = (u - 0.5) * width * 0.88
        z = height * 0.83 + 0.004 * shape + 0.002 * (u - 0.5)
        brow_points.append(tuple(center + right * x + up * z + normal * 0.0015))
    curve_line(f"Myriam_{bone_name}_Brow", brow_points, brow, 0.0015)

    # Two outer lashes, shaped as tapered triangular ribbons.
    lash_objects = []
    for lash_index, (x_sign, z_sign) in enumerate(((1, 1), (1, -1))):
        base = center + right * (x_sign * width * 0.46) + up * (z_sign * 0.002) + normal * 0.0015
        tip = base + right * (x_sign * 0.012) + up * (z_sign * 0.009)
        inner = base + up * (z_sign * 0.002)
        lash_mesh = bpy.data.meshes.new(f"{bone_name}_Lash_{lash_index}_Mesh")
        lash_mesh.from_pydata([tuple(base), tuple(inner), tuple(tip)], [], [(0, 1, 2)])
        lash_mesh.materials.append(outline)
        lash_obj = bpy.data.objects.new(f"Myriam_{bone_name}_Lash_{lash_index}", lash_mesh)
        collection.objects.link(lash_obj)
        _set_mesh_origin(lash_obj, base)
        _attach_to_bone(lash_obj, armature, "head")
        lash_objects.append(lash_obj)

    return {
        "bone": bone_name,
        "surface_point": [round(value, 5) for value in center],
        "surface_normal": [round(value, 5) for value in normal],
        "width_m": width,
        "height_m": height,
    }


def _create_swept_horn(collection, body, armature, name, side, garnet, gold):
    # Cast inward from outside the skull so both horn bases sit on the actual scalp surface.
    ray_origin = _world_from_armature(armature, (side * 0.15, -0.005, 0.818))
    ray_direction = armature.matrix_world.to_3x3() @ Vector((-side, 0, 0))
    surface, surface_normal, _face_index = _raycast_surface(
        body, ray_origin, ray_direction, align_normal_to_ray=False
    )
    inverse_armature = armature.matrix_world.inverted()
    base = inverse_armature @ (surface - surface_normal * 0.007)
    normal_armature = (inverse_armature.to_3x3() @ surface_normal).normalized()
    armature_points = [
        base,
        base + normal_armature * 0.025 + Vector((0, 0.025, 0.026)),
        base + normal_armature * 0.050 + Vector((0, 0.065, 0.050)),
        base + normal_armature * 0.070 + Vector((0, 0.115, 0.067)),
        base + normal_armature * 0.080 + Vector((0, 0.165, 0.060)),
    ]
    points = [_world_from_armature(armature, point) for point in armature_points]
    ring_count, radial_count = 15, 12
    vertices = []
    faces = []
    material_ids = []
    for ring in range(ring_count):
        t = ring / (ring_count - 1)
        segment = t * (len(points) - 1)
        index = min(int(segment), len(points) - 2)
        local_t = segment - index
        center = points[index].lerp(points[index + 1], local_t)
        tangent = (points[min(index + 1, len(points) - 1)] - points[max(index - 1, 0)]).normalized()
        reference = Vector((0, 0, 1))
        side_axis = tangent.cross(reference).normalized()
        if side_axis.length < 1e-5:
            side_axis = tangent.cross(Vector((0, 1, 0))).normalized()
        up_axis = side_axis.cross(tangent).normalized()
        radius = 0.018 * ((1.0 - t) ** 1.15) + 0.00045
        for radial in range(radial_count):
            angle = (2 * math.pi * radial) / radial_count
            offset = side_axis * (math.cos(angle) * radius) + up_axis * (math.sin(angle) * radius * 0.82)
            vertices.append(tuple(center + offset))
    for ring in range(ring_count - 1):
        for radial in range(radial_count):
            a = ring * radial_count + radial
            b = ring * radial_count + ((radial + 1) % radial_count)
            c = (ring + 1) * radial_count + ((radial + 1) % radial_count)
            d = (ring + 1) * radial_count + radial
            faces.append((a, b, c, d))
            material_ids.append(1 if ring >= int(ring_count * 0.80) else 0)
    tip_index = len(vertices)
    vertices.append(tuple(points[-1]))
    for radial in range(radial_count):
        faces.append(((ring_count - 1) * radial_count + radial,
                      (ring_count - 1) * radial_count + ((radial + 1) % radial_count),
                      tip_index))
        material_ids.append(1)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(garnet)
    mesh.materials.append(gold)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    _set_mesh_origin(obj, points[0])
    for polygon, material_index in zip(mesh.polygons, material_ids):
        polygon.material_index = material_index
        polygon.use_smooth = True
    _attach_to_bone(obj, armature, "head")
    return obj

def _point_ears(body, armature):
    ears_group = body.vertex_groups.get("ears")
    if ears_group is None:
        raise RuntimeError("MPFB base mesh is missing the ears vertex group.")
    if body.data.shape_keys is None:
        body.shape_key_add(name="Basis", from_mix=False)
    existing = body.data.shape_keys.key_blocks.get("Myriam_Pointed_Ears")
    if existing:
        body.shape_key_remove(existing)
    key = body.shape_key_add(name="Myriam_Pointed_Ears", from_mix=False)
    inverse_armature = armature.matrix_world.inverted()
    inverse_body = body.matrix_world.inverted()
    for vertex in body.data.vertices:
        try:
            weight = ears_group.weight(vertex.index)
        except RuntimeError:
            continue
        if weight <= 0.05:
            continue
        armature_point = inverse_armature @ (body.matrix_world @ vertex.co)
        side = 1.0 if armature_point.x >= 0 else -1.0
        taper = max(0.0, min(1.0, (abs(armature_point.x) - 0.070) / 0.033))
        taper = taper * taper * weight
        moved = armature_point + Vector((side * 0.035 * taper, -0.004 * taper, 0.018 * taper))
        world_point = armature.matrix_world @ moved
        key.data[vertex.index].co = inverse_body @ world_point
    key.value = 1.0
    return {"shape_key": key.name, "value": key.value}


def _create_tube_mesh(collection, name, points, radius, material, armature, radial_count=8):
    vertices = []
    faces = []
    points = [Vector(point) for point in points]
    for index, center in enumerate(points):
        tangent = (points[min(index + 1, len(points) - 1)] - points[max(index - 1, 0)]).normalized()
        reference = Vector((0, 0, 1))
        side_axis = tangent.cross(reference)
        if side_axis.length < 1e-5:
            side_axis = tangent.cross(Vector((0, 1, 0)))
        side_axis.normalize()
        up_axis = side_axis.cross(tangent).normalized()
        for radial in range(radial_count):
            angle = (2.0 * math.pi * radial) / radial_count
            offset = side_axis * (math.cos(angle) * radius) + up_axis * (math.sin(angle) * radius)
            vertices.append(tuple(center + offset))
    for ring in range(len(points) - 1):
        for radial in range(radial_count):
            a = ring * radial_count + radial
            b = ring * radial_count + ((radial + 1) % radial_count)
            c = (ring + 1) * radial_count + ((radial + 1) % radial_count)
            d = (ring + 1) * radial_count + radial
            faces.append((a, b, c, d))
    start_center = len(vertices)
    vertices.append(tuple(points[0]))
    end_center = len(vertices)
    vertices.append(tuple(points[-1]))
    for radial in range(radial_count):
        faces.append((start_center, (radial + 1) % radial_count, radial))
        last = (len(points) - 1) * radial_count
        faces.append((end_center, last + radial, last + ((radial + 1) % radial_count)))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    anchor = sum(points, Vector()) / len(points)
    _set_mesh_origin(obj, anchor)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    _attach_to_bone(obj, armature, "head")
    return obj


def _mouth_smirk(collection, body, armature, mouth_material, fang_material):
    lips_group = body.vertex_groups.get("lips")
    if lips_group is None:
        raise RuntimeError("MPFB base mesh is missing the lips vertex group.")
    inverse_armature = armature.matrix_world.inverted()
    candidates = []
    for vertex in body.data.vertices:
        try:
            weight = lips_group.weight(vertex.index)
        except RuntimeError:
            continue
        if weight <= 0.1:
            continue
        point_armature = inverse_armature @ (body.matrix_world @ vertex.co)
        if abs(point_armature.x) <= 0.04 and 0.60 <= point_armature.z <= 0.66:
            candidates.append((vertex, point_armature, weight))
    if len(candidates) < 8:
        raise RuntimeError("Insufficient weighted lip vertices to place the smirk.")

    points = []
    normals = []
    for index in range(17):
        t = index / 16
        x_target = -0.023 + 0.046 * t
        z_target = 0.629 + 0.010 * (t - 0.5) + 0.0025 * math.sin(math.pi * t)
        ranked = sorted(
            candidates,
            key=lambda item: (
                abs(item[1].x - x_target) * 2.0
                + abs(item[1].z - z_target) * 1.2
                + abs(item[1].y + 0.205) * 0.15
            ),
        )[:5]
        scored = [
            (
                vertex, point_armature,
                abs(point_armature.x - x_target) * 2.0
                + abs(point_armature.z - z_target) * 1.2
                + abs(point_armature.y + 0.205) * 0.15
            )
            for vertex, point_armature, _weight in ranked
        ]
        inverse_scores = [1.0 / (score + 0.0001) for _vertex, _point, score in scored]
        total_weight = sum(inverse_scores)
        point_armature = sum(
            (point * weight for (_vertex, point, _score), weight in zip(scored, inverse_scores)),
            Vector(),
        ) / total_weight
        normal_matrix = body.matrix_world.to_3x3().inverted().transposed()
        normal_world = sum(
            (
                (normal_matrix @ vertex.normal).normalized() * weight
                for (vertex, _point, _score), weight in zip(scored, inverse_scores)
            ),
            Vector(),
        ).normalized()
        if normal_world.length < 1e-5:
            normal_world = Vector((0, -1, 0))
        if normal_world.dot(Vector((0, -1, 0))) < 0:
            normal_world.negate()
        point_world = armature.matrix_world @ point_armature
        points.append(point_world + normal_world * 0.0018)
        normals.append(normal_world)

    mouth = _create_tube_mesh(
        collection, "Myriam_Smirk", points, 0.0009, mouth_material, armature, radial_count=7
    )

    fang_base = points[-2] + normals[-2] * 0.003
    fang_tip = fang_base + normals[-2] * 0.004 + Vector((0, 0, -0.012))
    fang_width = 0.0035
    side = Vector((1, 0, 0))
    verts = [
        tuple(fang_base - side * fang_width),
        tuple(fang_base + side * fang_width),
        tuple(fang_tip),
    ]
    mesh = bpy.data.meshes.new("Myriam_Fang_Mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2)])
    mesh.materials.append(fang_material)
    mesh.update()
    fang = bpy.data.objects.new("Myriam_Small_Fang", mesh)
    collection.objects.link(fang)
    _set_mesh_origin(fang, fang_base)
    _attach_to_bone(fang, armature, "head")
    return {
        "smirk_points": len(points),
        "smirk": mouth.name,
        "smirk_world_points": [[round(value, 5) for value in point] for point in points],
        "fang": fang.name,
    }

def _create_face_dot(collection, body, armature, name, armature_position, radius, material):
    origin = _world_from_armature(armature, armature_position)
    direction = armature.matrix_world.to_3x3() @ Vector((0, -1, 0))
    surface, normal, _face_index = _raycast_surface(body, origin, direction)
    center = surface + normal * 0.0012
    right, up = _surface_frame(normal)
    segments = 20
    vertices = [tuple(center)]
    for index in range(segments):
        angle = 2.0 * math.pi * index / segments
        point = center + right * (math.cos(angle) * radius) + up * (math.sin(angle) * radius)
        vertices.append(tuple(point))
    faces = [(0, index + 1, ((index + 1) % segments) + 1) for index in range(segments)]
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    _set_mesh_origin(obj, center)
    _attach_to_bone(obj, armature, "head")
    return obj


def _add_face_marks(collection, body, armature, material):
    freckles = []
    placements = (
        ("L_01", -0.046, 0.665), ("L_02", -0.056, 0.654), ("L_03", -0.036, 0.650),
        ("R_01", 0.046, 0.665), ("R_02", 0.056, 0.654), ("R_03", 0.036, 0.650),
    )
    for suffix, x, z in placements:
        freckles.append(
            _create_face_dot(
                collection, body, armature, f"Myriam_Freckle_{suffix}",
                (x, -0.10, z), 0.00125, material
            )
        )
    beauty = _create_face_dot(
        collection, body, armature, "Myriam_LeftEye_BeautyMark",
        (0.040, -0.10, 0.695), 0.0017, material
    )
    return {"freckles": [obj.name for obj in freckles], "beauty_mark": beauty.name}


def build(output_path, report_path):
    body = bpy.data.objects.get("Myriam_Body_Base")
    armature = bpy.data.objects.get("Myriam_Armature")
    if not body or body.type != "MESH" or not armature or armature.type != "ARMATURE":
        raise RuntimeError("Open the validated Myriam MPFB base project before building head features.")
    repo_root = Path(__file__).resolve().parents[3]
    mapping_path = repo_root / "data" / "characters" / "myriam" / "runtime-rig-map.json"
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    base_bone_names = set(mapping["sourceBoneToRuntimeBone"].keys())
    actual_bone_names = {bone.name for bone in armature.data.bones}
    if not base_bone_names.issubset(actual_bone_names):
        missing = sorted(base_bone_names - actual_bone_names)
        raise RuntimeError(f"Head feature pass is missing required game_engine bones: {missing}")

    scene = bpy.context.scene
    feature_collection = _collection(scene.collection, "02_FACE_AND_HORNS")
    eye_collection = _collection(feature_collection, "02A_EYES")
    horn_collection = _collection(feature_collection, "02B_HORNS")
    for collection in (feature_collection, eye_collection, horn_collection):
        for obj in list(collection.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    _add_eye_bones(armature, mapping)

    sclera = _material("Myriam_Eye_Sclera", (0.96, 0.91, 0.82), 0.24)
    iris = _material("Myriam_Amber_Iris", (0.68, 0.30, 0.055), 0.28)
    pupil = _material("Myriam_Slit_Pupil", (0.045, 0.018, 0.012), 0.2)
    highlight = _material("Myriam_Eye_Highlight", (1.0, 0.98, 0.92), 0.12)
    outline = _material("Myriam_Eye_Outline", (0.105, 0.038, 0.025), 0.48)
    skin_material = body.data.materials[0] if body.data.materials else _material("Myriam_Skin", (0.88, 0.66, 0.56), 0.55)
    brow_material = _material("Myriam_Brow_Auburn", (0.20, 0.035, 0.028), 0.5)
    garnet = _material("Myriam_Horn_Garnet", (0.30, 0.025, 0.045), 0.28)
    gold = _material("Myriam_Horn_Gold", (0.82, 0.48, 0.12), 0.25, 0.62)
    mouth_material = _material("Myriam_Mouth_Line", (0.16, 0.045, 0.035), 0.5)
    fang_material = _material("Myriam_Fang_Ivory", (0.98, 0.91, 0.76), 0.24)
    face_mark_material = _material("Myriam_Face_Marks", (0.27, 0.085, 0.055), 0.62)

    eye_reports = []
    for bone_name in ("eye_l", "eye_r"):
        bone = armature.data.bones[bone_name]
        origin_world = armature.matrix_world @ bone.head_local
        direction_world = (armature.matrix_world.to_3x3() @ (bone.tail_local - bone.head_local)).normalized()
        surface, normal, face_index = _raycast_surface(body, origin_world, direction_world)
        eye_center = surface + normal * 0.0008
        eye_reports.append(
            _make_almond_eye(
                eye_collection, armature, bone_name, eye_center, normal,
                width=0.043, height=0.028,
                materials=(sclera, iris, pupil, highlight, outline, skin_material, brow_material),
            )
        )

    horns = [
        _create_swept_horn(horn_collection, body, armature, "Myriam_Horn_Left", 1.0, garnet, gold),
        _create_swept_horn(horn_collection, body, armature, "Myriam_Horn_Right", -1.0, garnet, gold),
    ]
    ear_result = _point_ears(body, armature)
    mouth_result = _mouth_smirk(feature_collection, body, armature, mouth_material, fang_material)
    face_marks_result = _add_face_marks(feature_collection, body, armature, face_mark_material)

    scene["myriam_head_features_status"] = "3d_head_prototype"
    scene["myriam_head_features_notes"] = (
        "First volumetric face pass: rig-attached anime eyes, slit pupils, horns, pointed ear shape key, smirk, and fang. "
        "Hair, final facial textures, freckles/beauty mark, and custom jaw deformation remain pending."
    )

    report = {
        "status": "head_feature_prototype_built",
        "eyes": eye_reports,
        "eye_bones": ["eye_l", "eye_r"],
        "horns": [obj.name for obj in horns],
        "pointed_ears": ear_result,
        "mouth": mouth_result,
        "face_marks": face_marks_result,
        "armature_transform": {
            "scale": [round(value, 7) for value in armature.scale],
            "location": [round(value, 7) for value in armature.location],
        },
        "remaining": ["hair", "custom jaw deformation", "final face paint"],
    }
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(output_path).resolve()))
    print("MYRIAM_HEAD_FEATURES_REPORT", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args(argv)
    build(args.output, args.report)
