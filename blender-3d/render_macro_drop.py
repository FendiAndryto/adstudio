"""
Photorealistic 3D Macro Botanical Oil Droplet & Ripple Renderer (Blender 4.2+ EEVEE Next & Cycles).

Builds a physically styled commercial macro shot:
- Crystal-clear borosilicate glass pipette angled from upper-right containing golden rosemary oil
- Organic teardrop swelling, surface-tension pinch-off, gravity free-fall (rounded bottom, pointed top)
- Real-time 3D concentric travelling wave ripples + central Worthington rebound crown in rich honey oil
- Lush multi-whorl 3D fresh rosemary sprigs framing the golden oil pool
- Warm dark espresso studio backdrop (clean upper-left for white typography) + honey rim lighting

Usage:
  uv run python render_macro_drop.py --engine eevee --preview --width 720 --height 1280 --samples 24 --out-dir macro_eevee_out
  uv run python render_macro_drop.py --engine eevee --full --width 720 --height 1280 --fps 24 --frames 120 --samples 24 --out-dir macro_eevee_out
  uv run python render_macro_drop.py --engine cycles --full --width 1080 --height 1920 --fps 30 --frames 150 --samples 96 --out-dir macro_cycles_out
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Vector


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]

    parser = argparse.ArgumentParser(description="Render 3D macro botanical oil drop & ripples")
    parser.add_argument("--preview", action="store_true", help="Render 2 key preview frames (drop mid-air + ripple impact)")
    parser.add_argument("--single-frame", type=int, default=0, help="Render 1 specific frame")
    parser.add_argument("--full", action="store_true", help="Render full animation & MP4")
    parser.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--frames", type=int, default=120)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--out-dir", default="macro_eevee_out")
    args = parser.parse_args(script_args)
    if not args.preview and not args.full and args.single_frame <= 0:
        args.preview = True
    return args


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.app.handlers.frame_change_post.clear()


def _enable_eevee_refraction(mat: bpy.types.Material) -> None:
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    if hasattr(mat, "use_screen_refraction"):
        mat.use_screen_refraction = True
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Physically Styled Materials (Zero Black-Glass in EEVEE Next + Rich Honey)
# ---------------------------------------------------------------------------

def make_borosilicate_glass_mat(engine: str) -> bpy.types.Material:
    """Crystal-clear pipette glass: Fresnel transparent core + crisp white/warm rim highlights."""
    mat = bpy.data.materials.new("ClearPipetteGlass")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")

    if engine == "cycles":
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.98, 0.96, 0.92, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.02
        bsdf.inputs["IOR"].default_value = 1.51
        bsdf.inputs["Transmission Weight"].default_value = 0.98
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    # EEVEE Next architectural glass: Fresnel-weighted Transparent + Glossy BSDF (never turns black!)
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.96, 0.93, 0.88, 1.0)

    glossy = nodes.new("ShaderNodeBsdfPrincipled")
    glossy.inputs["Base Color"].default_value = (1.0, 0.96, 0.88, 1.0)
    glossy.inputs["Metallic"].default_value = 0.15
    glossy.inputs["Roughness"].default_value = 0.035
    if "Specular IOR Level" in glossy.inputs:
        glossy.inputs["Specular IOR Level"].default_value = 1.0
    if "Coat Weight" in glossy.inputs:
        glossy.inputs["Coat Weight"].default_value = 1.0
        glossy.inputs["Coat Roughness"].default_value = 0.015
    if "Emission Color" in glossy.inputs:
        glossy.inputs["Emission Color"].default_value = (1.0, 0.93, 0.78, 1.0)
        glossy.inputs["Emission Strength"].default_value = 0.18

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)  # Clear center showing golden oil inside
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)  # Bright glass rim walls

    mix = nodes.new("ShaderNodeMixShader")
    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix.inputs[1])
    links.new(glossy.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_golden_oil_drop_mat(engine: str) -> bpy.types.Material:
    """Rich translucent honey-amber botanical oil droplet with deep golden edge & crisp liquid specular."""
    mat = bpy.data.materials.new("GoldenOilDrop")
    mat.use_nodes = True
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    # Realistic honey refraction look: luminous golden center, rich amber mid, dark golden rim
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.48

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.95, 0.62, 0.06, 1.0)  # Rich golden honey center
    e_mid = ramp.color_ramp.elements.new(0.52)
    e_mid.color = (0.58, 0.28, 0.02, 1.0)  # Deep warm amber
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (0.98, 0.82, 0.34, 1.0)  # Grazing Fresnel golden rim
    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.022
    bsdf.inputs["IOR"].default_value = 1.47
    bsdf.inputs["Transmission Weight"].default_value = 0.94 if engine == "cycles" else 0.45
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.95
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.012

    # Warm internal backlit honey glow (kept subtle so it NEVER blows out white!)
    emit_ramp = nodes.new("ShaderNodeValToRGB")
    emit_ramp.color_ramp.elements[0].position = 0.0
    emit_ramp.color_ramp.elements[0].color = (0.92, 0.54, 0.05, 1.0)
    emit_ramp.color_ramp.elements[1].position = 0.72
    emit_ramp.color_ramp.elements[1].color = (0.05, 0.02, 0.0, 1.0)
    links.new(lw.outputs["Facing"], emit_ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        links.new(emit_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.28 if engine == "eevee" else 0.12

    if engine == "cycles":
        vol = nodes.new("ShaderNodeVolumeAbsorption")
        vol.inputs["Color"].default_value = (0.95, 0.56, 0.08, 1.0)
        vol.inputs["Density"].default_value = 140.0
        links.new(vol.outputs["Volume"], out.inputs["Volume"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_oil_pool_mat(engine: str) -> bpy.types.Material:
    """Deep liquid-gold botanical oil pool — silky honey amber with crisp golden ripple crests and zero white blowout."""
    mat = bpy.data.materials.new("GoldenOilPool")
    mat.use_nodes = True
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    # Facing-weighted honey pool: warm liquid amber center, deep golden-bronze shadows in wave troughs
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.42, 0.20, 0.015, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.82, 0.48, 0.05, 1.0)
    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.22 if engine == "eevee" else 0.0
    bsdf.inputs["Roughness"].default_value = 0.075
    bsdf.inputs["IOR"].default_value = 1.47
    bsdf.inputs["Transmission Weight"].default_value = 0.82 if engine == "cycles" else 0.08
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.045

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rosemary_needle_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("FreshRosemaryNeedle")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 160.0
    noise.inputs["Detail"].default_value = 5.0

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.022, 0.075, 0.018, 1.0)  # Deep botanical forest green
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.068, 0.165, 0.036, 1.0)  # Fresh rosemary highlight
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.15
        bsdf.inputs["Subsurface Scale"].default_value = 0.002

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rosemary_stem_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("RosemaryWoodyStem")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.09, 0.065, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
        bsdf.inputs["Coat Roughness"].default_value = 0.10
    return mat


def make_backdrop_mat() -> bpy.types.Material:
    """Deep dark espresso upper-left (for white typography) fading to warm amber studio glow behind drop."""
    mat = bpy.data.materials.new("WarmAmberBackdrop")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (-0.56, -0.34, 0.0)
    mapping.inputs["Scale"].default_value = (1.65, 1.45, 1.0)

    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.012, 0.006, 0.002, 1.0)  # Deep chocolate espresso
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (0.065, 0.030, 0.007, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.28, 0.13, 0.02, 1.0)  # Warm golden studio glow

    links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.96
    if "Emission Color" in bsdf.inputs:
        links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.72

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Procedural Lathe Helper
# ---------------------------------------------------------------------------

def create_lathe_mesh(
    name: str,
    profile_rz: list[tuple[float, float]],
    segments: int = 72,
    material: bpy.types.Material | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile_rz:
        if r <= 1e-6:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for s in range(segments):
                ang = (2.0 * math.pi * s) / segments
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1 and len(r1) == segments:
            for s in range(segments):
                bm.faces.new((r0[0], r1[s], r1[(s + 1) % segments]))
        elif len(r0) == segments and len(r1) == 1:
            for s in range(segments):
                bm.faces.new((r0[s], r0[(s + 1) % segments], r1[0]))
        elif len(r0) == segments and len(r1) == segments:
            for s in range(segments):
                sn = (s + 1) % segments
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


# ---------------------------------------------------------------------------
# 1. Angled Glass Pipette (Entering from Upper-Right!) + Inner Golden Oil
# ---------------------------------------------------------------------------

def build_pipette(glass_mat: bpy.types.Material, oil_mat: bpy.types.Material) -> tuple[bpy.types.Object, Vector]:
    pivot = bpy.data.objects.new("PipettePivot", None)
    pivot.location = (0.001, 0.0, 0.0365)
    # Positive Y rotation tilts +Z cleanly toward +X (UPPER-RIGHT), leaving UPPER-LEFT 100% clean for typography!
    pivot.rotation_euler = Euler((0.0, math.radians(38.0), 0.0), "XYZ")
    bpy.context.collection.objects.link(pivot)

    # Outer borosilicate glass pipette (single clean shell for crystal clarity in EEVEE Next)
    outer_profile = [
        (0.00055, 0.0000),
        (0.00125, 0.0003),
        (0.00148, 0.0010),
        (0.00160, 0.0032),
        (0.00225, 0.0072),
        (0.00345, 0.0125),
        (0.00385, 0.0165),
        (0.00390, 0.0620),
    ]
    pipette_glass = create_lathe_mesh("GlassPipette", outer_profile, segments=80, material=glass_mat)
    pipette_glass.parent = pivot

    # Luminous golden rosemary oil column filling the lower half of the glass pipette
    oil_profile = [
        (0.0, 0.0005),
        (0.00060, 0.0008),
        (0.00105, 0.0032),
        (0.00170, 0.0072),
        (0.00280, 0.0125),
        (0.00315, 0.0165),
        (0.00318, 0.0335),
        (0.00255, 0.0330),
        (0.00120, 0.0326),
        (0.0, 0.0325),
    ]
    pipette_oil = create_lathe_mesh("PipetteOilCore", oil_profile, segments=64, material=oil_mat)
    pipette_oil.parent = pivot

    # Smooth organic golden oil meniscus clinging cleanly to the glass nozzle tip
    tip_bead = create_lathe_mesh(
        "PipetteTipMeniscus",
        [
            (0.0, -0.0014),
            (0.00085, -0.0010),
            (0.00120, -0.0001),
            (0.00130, 0.0008),
            (0.00118, 0.0016),
            (0.0, 0.0016),
        ],
        segments=64,
        material=oil_mat,
    )
    tip_bead.parent = pivot

    return pivot, Vector((0.001, 0.0, 0.0355))


# ---------------------------------------------------------------------------
# 2. Correctly Oriented Organic Teardrop (Heavy Rounded Bottom, Tapered Top!)
# ---------------------------------------------------------------------------

def build_droplet(name: str, oil_mat: bpy.types.Material) -> bpy.types.Object:
    """Realistic falling liquid teardrop: bulbous heavy bottom, smooth tapered upper tail."""
    profile: list[tuple[float, float]] = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps  # 0 = bottom pole, 1 = top pointed tail
        ang = t * math.pi
        z = -0.0048 * math.cos(ang)  # z runs from -0.0048 (bottom) to +0.0048 (top)
        # Heavy rounded belly near bottom (cos(ang) > 0), smoothly pinching to teardrop point at top (cos(ang) < 0)
        r = 0.0034 * math.sin(ang) * (1.0 + 0.42 * math.cos(ang))
        if i == 0 or i == steps:
            r = 0.0
        profile.append((max(0.0, r), z))

    return create_lathe_mesh(name, profile, segments=64, material=oil_mat)


# ---------------------------------------------------------------------------
# 3. High-Res Polar Golden Oil Pool + Concentric Ripple Surface
# ---------------------------------------------------------------------------

def build_oil_pool(oil_pool_mat: bpy.types.Material) -> tuple[bpy.types.Object, list[tuple[float, float]]]:
    rings_n = 88
    segs_n = 96
    max_r = 0.075

    mesh = bpy.data.meshes.new("GoldenOilPoolMesh")
    bm = bmesh.new()

    center_v = bm.verts.new((0.0, 0.0, 0.0))
    ring_verts: list[list[bmesh.types.BMVert]] = []

    for ri in range(1, rings_n + 1):
        u = ri / rings_n
        r = max_r * (u ** 1.32)
        ring = []
        for si in range(segs_n):
            ang = (2.0 * math.pi * si) / segs_n
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), 0.0)))
        ring_verts.append(ring)

    for si in range(segs_n):
        bm.faces.new((center_v, ring_verts[0][si], ring_verts[0][(si + 1) % segs_n]))

    for ri in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for si in range(segs_n):
            sn = (si + 1) % segs_n
            bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("GoldenOilPool", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(oil_pool_mat)

    # Warm deep amber floor beneath pool
    floor_mat = bpy.data.materials.new("AmberPoolFloor")
    floor_mat.use_nodes = True
    bsdf = floor_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.16, 0.075, 0.008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.078, depth=0.006, location=(0.0, 0.0, -0.005))
    floor_obj = bpy.context.active_object
    floor_obj.name = "OilPoolFloor"
    floor_obj.data.materials.append(floor_mat)

    vert_polar = [(math.hypot(v.co.x, v.co.y), math.atan2(v.co.y, v.co.x)) for v in mesh.vertices]
    return obj, vert_polar


# ---------------------------------------------------------------------------
# 4. Lush 3D Botanical Rosemary Sprigs (Full Radial Needle Whorls!)
# ---------------------------------------------------------------------------

def build_rosemary_sprig(
    name: str,
    start_pos: tuple[float, float, float],
    direction_deg: float,
    length: float,
    needle_mat: bpy.types.Material,
    stem_mat: bpy.types.Material,
) -> bpy.types.Object:
    root = bpy.data.objects.new(name, None)
    root.location = start_pos
    root.rotation_euler = Euler((math.radians(5.0), math.radians(-3.0), math.radians(direction_deg)), "XYZ")
    bpy.context.collection.objects.link(root)

    # Organic gently arched woody stem
    stem_mesh = bpy.data.meshes.new(f"{name}_StemMesh")
    bm = bmesh.new()
    stem_segs = 14
    rad_segs = 10
    rings = []
    for i in range(stem_segs + 1):
        t = i / stem_segs
        x = t * length
        z = 0.0018 * math.sin(t * math.pi * 0.85)
        r = 0.00115 * (1.0 - 0.50 * t)
        ring = []
        for s in range(rad_segs):
            a = 2.0 * math.pi * s / rad_segs
            ring.append(bm.verts.new((x, r * math.cos(a), z + r * math.sin(a))))
        rings.append(ring)
    for i in range(stem_segs):
        for s in range(rad_segs):
            sn = (s + 1) % rad_segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(stem_mesh)
    bm.free()
    for p in stem_mesh.polygons:
        p.use_smooth = True
    stem_obj = bpy.data.objects.new(f"{name}_Stem", stem_mesh)
    stem_obj.data.materials.append(stem_mat)
    stem_obj.parent = root
    bpy.context.collection.objects.link(stem_obj)

    # Dense 4-needle staggered whorls per node (looks lush, organic & real, not comb-like!)
    needles_mesh = bpy.data.meshes.new(f"{name}_NeedlesMesh")
    nbm = bmesh.new()
    nodes_count = 16
    for ni in range(nodes_count):
        t = 0.05 + 0.92 * (ni / max(1, nodes_count - 1))
        base_x = t * length
        base_z = 0.0018 * math.sin(t * math.pi * 0.85)
        n_len = (0.0135 - 0.0055 * t) * (0.90 + 0.18 * ((ni * 7) % 3) / 2.0)

        # 3 needles radiating upward/sideways at varied roll angles per node
        angles_deg = [-52.0, 52.0, -24.0 if ni % 2 == 0 else 24.0]
        pitches = [0.22, 0.24, 0.56]
        for yaw_d, pitch_z in zip(angles_deg, pitches):
            yaw = math.radians(yaw_d + ((ni * 13) % 11) - 5.0)
            dir_v = Vector((math.cos(yaw), math.sin(yaw), pitch_z)).normalized()
            side_v = Vector((-dir_v.y, dir_v.x, 0.0)).normalized()
            up_v = dir_v.cross(side_v).normalized()

            n_rings = []
            for k in range(5):
                u = k / 4.0
                p_center = (
                    Vector((base_x, 0.0, base_z))
                    + dir_v * (u * n_len)
                    + up_v * (0.0016 * math.sin(u * math.pi))
                )
                w = 0.00105 * math.sin(max(0.14, u) * math.pi * 0.88)
                h = 0.00052 * math.sin(max(0.14, u) * math.pi * 0.88)
                if k == 4:
                    n_rings.append([nbm.verts.new(p_center)])
                else:
                    n_rings.append([
                        nbm.verts.new(p_center + side_v * w),
                        nbm.verts.new(p_center + up_v * h),
                        nbm.verts.new(p_center - side_v * w),
                        nbm.verts.new(p_center - up_v * h * 0.75),
                    ])
            for k in range(3):
                for s in range(4):
                    sn = (s + 1) % 4
                    nbm.faces.new((n_rings[k][s], n_rings[k][sn], n_rings[k + 1][sn], n_rings[k + 1][s]))
            tip = n_rings[4][0]
            for s in range(4):
                sn = (s + 1) % 4
                nbm.faces.new((n_rings[3][s], n_rings[3][sn], tip))

    bmesh.ops.recalc_face_normals(nbm, faces=nbm.faces)
    nbm.to_mesh(needles_mesh)
    nbm.free()
    for p in needles_mesh.polygons:
        p.use_smooth = True
    needles_obj = bpy.data.objects.new(f"{name}_Needles", needles_mesh)
    needles_obj.data.materials.append(needle_mat)
    needles_obj.parent = root
    bpy.context.collection.objects.link(needles_obj)
    return root


# ---------------------------------------------------------------------------
# 5. Frame-Accurate Droplet + Concentric Ripple Physics Handler
# ---------------------------------------------------------------------------

def register_physics_animation(
    drop_obj: bpy.types.Object,
    pool_obj: bpy.types.Object,
    vert_polar: list[tuple[float, float]],
    tip_pos: Vector,
    total_frames: int,
) -> None:
    z_top = tip_pos.z - 0.0016
    z_impact = -0.0022

    # Two smooth slow-motion drops across 5s
    cycles = [
        (0.02, 0.16, 0.31),
        (0.48, 0.62, 0.77),
    ]

    def update_scene(scene: bpy.types.Scene) -> None:
        u = (scene.frame_current - 1) / max(1, total_frames - 1)

        active_drop = False
        for swell_s, rel, imp in cycles:
            if swell_s <= u <= imp + 0.015:
                active_drop = True
                if u < rel:
                    p = (u - swell_s) / max(1e-4, rel - swell_s)
                    eased = p * p * (3.0 - 2.0 * p)
                    scale_xy = 0.25 + 0.75 * eased
                    scale_z = 0.30 + 0.90 * eased
                    drop_obj.location = (tip_pos.x, tip_pos.y, z_top - 0.0032 * eased)
                    drop_obj.scale = (scale_xy, scale_xy, scale_z)
                elif u <= imp:
                    p = (u - rel) / max(1e-4, imp - rel)
                    fall = p * p
                    z = (z_top - 0.0032) + (z_impact - (z_top - 0.0032)) * fall
                    stretch = 1.0 + 0.14 * p
                    squash = 1.0 / math.sqrt(stretch)
                    drop_obj.location = (tip_pos.x, tip_pos.y, z)
                    drop_obj.scale = (squash, squash, stretch)
                else:
                    drop_obj.location = (tip_pos.x, tip_pos.y, -0.02)
                    drop_obj.scale = (0.01, 0.01, 0.01)
                break

        if not active_drop:
            drop_obj.location = (tip_pos.x, tip_pos.y, -0.02)
            drop_obj.scale = (0.01, 0.01, 0.01)

        mesh = pool_obj.data
        verts = mesh.vertices

        for idx, (r, _ang) in enumerate(vert_polar):
            # Persistent subtle living oil waves so the surface is always visibly liquid
            z_disp = 0.00022 * math.sin(r * 340.0 - u * 16.0) * math.exp(-r * 24.0)

            for _sw, _rel, imp in cycles:
                dt = u - imp
                if 0.0 <= dt <= 0.50:
                    wave_speed = 0.135
                    wave_front = dt * wave_speed
                    dist_from_front = r - wave_front
                    envelope = math.exp(-dt * 4.2) * math.exp(
                        -((dist_from_front) ** 2) / (0.00018 + dt * 0.0011)
                    )
                    ripple = 0.0022 * envelope * math.cos(dist_from_front * 580.0 - dt * 12.0)
                    z_disp += ripple

                    if r < 0.011:
                        core_w = math.exp(-(r * r) / 0.000014)
                        if dt < 0.032:
                            z_disp += -0.0028 * math.sin((dt / 0.032) * math.pi) * core_w
                        elif dt < 0.14:
                            reb_p = (dt - 0.032) / 0.108
                            z_disp += 0.0036 * math.sin(reb_p * math.pi) * math.exp(-reb_p * 1.35) * core_w

            verts[idx].co.z = z_disp

        mesh.update()

    bpy.app.handlers.frame_change_post.append(update_scene)
    update_scene(bpy.context.scene)


# ---------------------------------------------------------------------------
# 6. Studio Lighting (Controlled Highlights — Zero Blown-Out Pool!) & Camera
# ---------------------------------------------------------------------------

def add_area_light(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size_x: float,
    size_y: float,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.color = color
    ldata.size = size_x
    ldata.size_y = size_y

    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = location
    lobj.visible_camera = False

    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_and_camera(total_frames: int, engine: str) -> None:
    world = bpy.data.worlds.new("MacroStudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.010, 0.005, 0.002, 1.0)
    bg.inputs["Strength"].default_value = 0.25

    bpy.ops.mesh.primitive_plane_add(size=0.40, location=(0.0, 0.14, 0.024))
    backdrop = bpy.context.active_object
    backdrop.name = "WarmEspressoBackdrop"
    backdrop.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    backdrop.data.materials.append(make_backdrop_mat())

    # 1. Warm Amber Back-Side Key (placed off mirror axis so pool NEVER blows out flat white!)
    add_area_light(
        "HoneyBackSideRight",
        location=(0.085, 0.075, 0.068),
        target=(0.0, 0.0, 0.014),
        energy=0.38 if engine == "eevee" else 1.25,
        color=(1.0, 0.54, 0.10),
        size_x=0.045,
        size_y=0.065,
    )

    # 2. Narrow Right Specular Rim Strip (sculpts glass pipette & falling drop right edge)
    add_area_light(
        "RightSpecularStrip",
        location=(0.11, -0.055, 0.062),
        target=(0.004, 0.0, 0.024),
        energy=0.45,
        color=(1.0, 0.90, 0.72),
        size_x=0.014,
        size_y=0.080,
    )

    # 3. Delicate Left Warm Rim (carves left edge of falling drop + illuminates left rosemary sprig)
    add_area_light(
        "LeftWarmRim",
        location=(-0.095, -0.045, 0.042),
        target=(-0.008, 0.0, 0.010),
        energy=0.30,
        color=(1.0, 0.74, 0.34),
        size_x=0.022,
        size_y=0.052,
    )

    # 4. Soft Overhead Warm Gold Pool Sculptor (illuminates concentric ripple slopes in liquid amber!)
    add_area_light(
        "OverheadGoldenSculpt",
        location=(-0.015, -0.015, 0.155),
        target=(0.0, 0.0, 0.0),
        energy=0.42,
        color=(1.0, 0.68, 0.22),
        size_x=0.085,
        size_y=0.085,
    )

    # 100mm Macro Cinema Camera (slightly higher elevation to show the full concentric golden rings!)
    focus_empty = bpy.data.objects.new("MacroFocusTarget", None)
    focus_empty.location = (0.0, 0.0, 0.016)
    bpy.context.collection.objects.link(focus_empty)

    cam_data = bpy.data.cameras.new("MacroCam100mm")
    cam_data.lens = 100.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.002
    cam_data.clip_end = 5.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus_empty
    cam_data.dof.aperture_fstop = 5.6
    cam_data.dof.aperture_blades = 7

    cam_obj = bpy.data.objects.new("MacroCam100mm", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = focus_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    cam_obj.location = (-0.004, -0.182, 0.046)
    cam_obj.keyframe_insert(data_path="location", frame=1)
    cam_obj.location = (0.003, -0.168, 0.040)
    cam_obj.keyframe_insert(data_path="location", frame=total_frames)

    if cam_obj.animation_data and cam_obj.animation_data.action:
        for fc in cam_obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def configure_renderer(args: argparse.Namespace) -> None:
    scene = bpy.context.scene
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = args.frames

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -0.15

    if args.engine == "eevee":
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = args.samples
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        print(f"[EEVEE_NEXT] Configured | {args.width}x{args.height} | {args.samples} samples")
        return

    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                scene.cycles.device = "GPU"
                print(f"[CYCLES] GPU active: {backend}")
                return
        except Exception:
            continue
    scene.cycles.device = "CPU"
    print("[CYCLES] CPU fallback active")


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()

    glass_mat = make_borosilicate_glass_mat(args.engine)
    oil_drop_mat = make_golden_oil_drop_mat(args.engine)
    oil_pool_mat = make_oil_pool_mat(args.engine)
    needle_mat = make_rosemary_needle_mat()
    stem_mat = make_rosemary_stem_mat()

    _pivot, tip_pos = build_pipette(glass_mat, oil_drop_mat)
    drop_obj = build_droplet("FallingOilDrop", oil_drop_mat)
    pool_obj, vert_polar = build_oil_pool(oil_pool_mat)

    # Frame the golden oil pool edges with lush 3D rosemary sprigs angled naturally into view
    sprig_l = build_rosemary_sprig("RosemaryLeft", (-0.040, -0.010, 0.0008), -26.0, 0.034, needle_mat, stem_mat)
    sprig_l.rotation_euler = Euler((math.radians(-14.0), math.radians(-4.0), math.radians(-24.0)), "XYZ")
    sprig_r = build_rosemary_sprig("RosemaryRight", (0.042, -0.012, 0.0008), 156.0, 0.035, needle_mat, stem_mat)
    sprig_r.rotation_euler = Euler((math.radians(14.0), math.radians(-4.0), math.radians(156.0)), "XYZ")

    setup_studio_and_camera(args.frames, args.engine)
    register_physics_animation(drop_obj, pool_obj, vert_polar, tip_pos, args.frames)
    configure_renderer(args)

    blend_path = out_dir / "lashboss_macro_drop.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[BLEND] Saved: {blend_path}")

    scene = bpy.context.scene

    if args.single_frame > 0:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        f = max(1, min(args.frames, args.single_frame))
        scene.frame_set(f)
        out_png = stills_dir / f"macro_f{f:04d}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[DONE] Saved: {out_png}")
        return

    if args.preview:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        f_drop = max(1, int(round(args.frames * 0.24)))
        f_ripple = max(1, int(round(args.frames * 0.39)))
        for f in (f_drop, f_ripple):
            scene.frame_set(f)
            out_png = stills_dir / f"preview_f{f:04d}.png"
            scene.render.filepath = str(out_png)
            print(f"[PREVIEW] Rendering frame {f} ...")
            bpy.ops.render.render(write_still=True)
            print(f"[DONE] Saved: {out_png}")
        return

    mp4_path = out_dir / f"lashboss_macro_drop_{args.engine}.mp4"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = str(mp4_path)
    print(f"[RENDER] Rendering direct MP4 ({args.frames} frames @ {args.width}x{args.height})...")
    bpy.ops.render.render(animation=True)
    print(f"[DONE] Saved direct MP4: {mp4_path}")


if __name__ == "__main__":
    main()
