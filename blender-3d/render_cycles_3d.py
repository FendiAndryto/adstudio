"""
Photorealistic 3D Luxury Skincare Commercial Renderer (Blender 4.2+ Cycles GPU).

Builds a physically accurate 30ml amber glass dropper bottle with:
- Volumetric amber glass absorption + internal luminous serum core + glass pipette
- Procedural 2K textured cotton-paper label + micro-bump map
- Ribbed matte porcelain cap + brushed champagne-gold collar + silicone bulb
- Wet dark obsidian/slate stone stage with subtle water ripples & reflections
- Floating refractive golden serum droplets with true 85mm f/2.4 optical bokeh DOF
- Pro 5-light commercial strip-box & golden backlight studio rig (AgX color management)

Usage (headless Blender):
  blender --background --python render_cycles_3d.py -- --preview
  blender --background --python render_cycles_3d.py -- --full --samples 96
  blender --background --python render_cycles_3d.py -- --full --brand "AURASKIN" --line "Retinol 0.5%"
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

import bpy
from mathutils import Vector

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# CLI Parsing (supports arguments after Blender's `--` separator)
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    argv = sys.argv
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]

    parser = argparse.ArgumentParser(description="Render luxury 3D Cycles skincare commercial")
    parser.add_argument("--preview", action="store_true", help="Render 3 preview stills only")
    parser.add_argument("--single-frame", type=int, default=0, help="Render 1 specific frame for fast local look-dev")
    parser.add_argument("--full", action="store_true", help="Render full animation & encode MP4")
    parser.add_argument("--engine", choices=["cycles", "eevee"], default="cycles", help="Render engine: cycles or eevee")
    parser.add_argument("--brand", default="NUSAGLOW", help="Brand name on bottle label")
    parser.add_argument("--tagline", default="BOTANICAL CLINICAL SKINCARE", help="Micro tagline")
    parser.add_argument("--line", default="Vitamin C 10%", help="Product line")
    parser.add_argument("--subtitle", default="Brightening Serum", help="Product subtitle")
    parser.add_argument("--volume", default="30ml", help="Volume label")
    parser.add_argument("--width", type=int, default=1080, help="Output width (default 1080)")
    parser.add_argument("--height", type=int, default=1920, help="Output height (default 1920)")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default 30)")
    parser.add_argument("--frames", type=int, default=180, help="Total frames (default 180 = 6s)")
    parser.add_argument("--samples", type=int, default=96, help="Cycles samples per pixel")
    parser.add_argument("--out-dir", default="cycles_out", help="Output directory")
    parser.add_argument("--font-dir", default="", help="Optional directory containing TTF fonts")
    args = parser.parse_args(script_args)
    if not args.preview and not args.full and args.single_frame <= 0:
        args.preview = True
    return args


# ---------------------------------------------------------------------------
# 2K Textured Cotton-Paper Label Generator (Color + Subtle Fiber Bump)
# ---------------------------------------------------------------------------

def _find_font(font_dir: str, bold: bool) -> str | None:
    candidates: list[str] = []
    if font_dir:
        d = Path(font_dir)
        if bold:
            candidates += [
                str(d / "PlusJakartaSans-Bold.ttf"),
                str(d / "PlusJakartaSans-SemiBold.ttf"),
                str(d / "Montserrat-Bold.ttf"),
            ]
        else:
            candidates += [
                str(d / "PlusJakartaSans-Medium.ttf"),
                str(d / "PlusJakartaSans-Regular.ttf"),
                str(d / "Montserrat-Regular.ttf"),
            ]

    if bold:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
    else:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]

    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def _draw_tracked_center(
    draw: "ImageDraw.ImageDraw",
    text: str,
    cx: float,
    y: float,
    font: "ImageFont.FreeTypeFont | ImageFont.ImageFont",
    fill: tuple[int, int, int],
    tracking: int,
) -> None:
    widths = [draw.textbbox((0, 0), ch, font=font)[2] for ch in text]
    total_w = sum(widths) + max(0, len(text) - 1) * tracking
    x = cx - total_w / 2.0
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def generate_label_textures(
    out_dir: Path,
    brand: str,
    tagline: str,
    line: str,
    subtitle: str,
    volume: str,
    font_dir: str,
) -> tuple[Path, Path]:
    """Creates a crisp 2048x1024 cream cotton-paper label PNG and matching bump PNG."""
    color_path = out_dir / "label_color.png"
    bump_path = out_dir / "label_bump.png"

    if Image is None:
        raise RuntimeError(
            "Pillow (PIL) is required inside Blender's Python or system Python. "
            "Install it via: <blender_python> -m pip install pillow"
        )

    w, h = 2048, 1024
    img = Image.new("RGB", (w, h), (228, 217, 199))
    draw = ImageDraw.Draw(img)

    bump = Image.new("L", (w, h), 128)
    bdraw = ImageDraw.Draw(bump)

    # Deterministic cotton-paper fiber texture
    for i in range(9000):
        px = (i * 7919) % w
        py = (i * 3571) % h
        pw = 2 + (i % 6)
        ph = 1 + (i % 3)
        shade = 216 if i % 2 == 0 else 234
        draw.rectangle([px, py, px + pw, py + ph], fill=(shade, shade - 9, shade - 22))
        bval = 108 if i % 2 == 0 else 148
        bdraw.rectangle([px, py, px + pw, py + ph], fill=bval)

    # Fine editorial champagne-gold top & bottom borders
    gold = (162, 118, 52)
    draw.line([(90, 62), (w - 90, 62)], fill=gold, width=4)
    draw.line([(90, h - 62), (w - 90, h - 62)], fill=gold, width=4)

    bold_path = _find_font(font_dir, bold=True)
    reg_path = _find_font(font_dir, bold=False)

    def load_f(path: str | None, size: int):
        if path:
            return ImageFont.truetype(path, size)
        return ImageFont.load_default()

    f_brand = load_f(bold_path, 134)
    f_tag = load_f(bold_path, 34)
    f_line = load_f(bold_path, 70)
    f_sub = load_f(bold_path, 56)
    f_vol = load_f(bold_path, 42)
    f_side_h = load_f(bold_path, 26)
    f_side = load_f(reg_path, 23)

    cx = w / 2.0
    ink_dark = (14, 11, 9)
    ink_mid = (36, 29, 23)
    ink_muted = (82, 65, 45)

    # Front center panel (u = 0.5 faces straight toward the front camera)
    _draw_tracked_center(draw, brand.upper(), cx, 215, f_brand, ink_dark, tracking=18)
    draw.line([(cx - 190, 396), (cx + 190, 396)], fill=gold, width=5)
    _draw_tracked_center(draw, tagline.upper(), cx, 434, f_tag, ink_muted, tracking=9)

    _draw_tracked_center(draw, line, cx, 578, f_line, ink_dark, tracking=2)
    _draw_tracked_center(draw, subtitle, cx, 668, f_sub, ink_mid, tracking=1)
    _draw_tracked_center(draw, volume.upper(), cx, 796, f_vol, ink_muted, tracking=7)

    # Subtle embossed bump on brand letters so grazing light catches them
    _draw_tracked_center(bdraw, brand.upper(), cx, 215, f_brand, 210, tracking=18)

    # Left & right wrap panels (visible during 360-degree orbit)
    draw.text((130, 270), "DIRECTIONS", font=f_side_h, fill=ink_mid)
    draw.text((130, 320), "Apply 2-3 drops onto clean", font=f_side, fill=ink_muted)
    draw.text((130, 356), "face morning and night.", font=f_side, fill=ink_muted)
    draw.text((130, 392), "Follow with SPF in AM.", font=f_side, fill=ink_muted)

    rx = w - 470
    draw.text((rx, 270), "KEY ACTIVES", font=f_side_h, fill=ink_mid)
    draw.text((rx, 320), "10% Pure L-Ascorbic Acid", font=f_side, fill=ink_muted)
    draw.text((rx, 356), "Ferulic Acid + Vitamin E", font=f_side, fill=ink_muted)
    draw.text((rx, 392), "Dermatologically Tested", font=f_side, fill=ink_muted)

    img.save(color_path, "PNG")
    bump.save(bump_path, "PNG")
    return color_path, bump_path


# ---------------------------------------------------------------------------
# Blender Scene Helpers
# ---------------------------------------------------------------------------

def set_bsdf(bsdf: bpy.types.Node, name: str, value) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_lathe_object(
    name: str,
    profile_rz: Sequence[tuple[float, float]],
    segments: int = 96,
    subsurf_levels: int = 1,
) -> bpy.types.Object:
    """Revolves a 2D (radius, z) profile around the Z axis into a smooth 3D mesh."""
    mesh = bpy.data.meshes.new(name)
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []

    rings = len(profile_rz)
    for r, z in profile_rz:
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            verts.append((r * math.cos(ang), r * math.sin(ang), z))

    for ri in range(rings - 1):
        base0 = ri * segments
        base1 = (ri + 1) * segments
        for s in range(segments):
            s_next = (s + 1) % segments
            faces.append((base0 + s, base0 + s_next, base1 + s_next, base1 + s))

    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    for poly in mesh.polygons:
        poly.use_smooth = True

    if subsurf_levels > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf_levels
        mod.render_levels = subsurf_levels

    return obj


# ---------------------------------------------------------------------------
# Physically Based Materials (Blender 4.2 Cycles)
# ---------------------------------------------------------------------------

def make_amber_glass_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("AmberGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")

    # Physically accurate thick amber glass: warm cognac tint + high volume absorption for 3mm glass wall
    set_bsdf(bsdf, "Base Color", (0.72, 0.28, 0.045, 1.0))
    set_bsdf(bsdf, "Roughness", 0.025)
    set_bsdf(bsdf, "IOR", 1.52)
    set_bsdf(bsdf, "Transmission Weight", 0.96)
    set_bsdf(bsdf, "Coat Weight", 0.55)
    set_bsdf(bsdf, "Coat Roughness", 0.015)

    vol.inputs["Color"].default_value = (0.45, 0.075, 0.004, 1.0)
    vol.inputs["Density"].default_value = 185.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    return mat


def make_serum_liquid_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("GoldenSerumLiquid")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")

    set_bsdf(bsdf, "Base Color", (0.96, 0.56, 0.08, 1.0))
    set_bsdf(bsdf, "Roughness", 0.015)
    set_bsdf(bsdf, "IOR", 1.36)
    set_bsdf(bsdf, "Transmission Weight", 0.98)

    vol.inputs["Color"].default_value = (0.90, 0.40, 0.02, 1.0)
    vol.inputs["Density"].default_value = 68.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    return mat


def make_label_material(color_path: Path, bump_path: Path) -> bpy.types.Material:
    mat = bpy.data.materials.new("PaperLabel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_bump = nt.nodes.new("ShaderNodeTexImage")
    bump_node = nt.nodes.new("ShaderNodeBump")

    img_col = bpy.data.images.load(str(color_path))
    img_col.colorspace_settings.name = "sRGB"
    tex_col.image = img_col

    img_bump = bpy.data.images.load(str(bump_path))
    img_bump.colorspace_settings.name = "Non-Color"
    tex_bump.image = img_bump

    bump_node.inputs["Strength"].default_value = 0.08
    bump_node.inputs["Distance"].default_value = 0.0005

    set_bsdf(bsdf, "Roughness", 0.76)
    set_bsdf(bsdf, "Specular IOR Level", 0.25)

    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_bump.outputs["Color"], bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_white_cap_material(silicone: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new("DropperBulb" if silicone else "DropperCollar")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, "Base Color", (0.94, 0.93, 0.90, 1.0))
    set_bsdf(bsdf, "Roughness", 0.42 if silicone else 0.24)
    set_bsdf(bsdf, "Coat Weight", 0.15 if silicone else 0.35)
    set_bsdf(bsdf, "Coat Roughness", 0.25)
    if silicone:
        set_bsdf(bsdf, "Subsurface Weight", 0.18)
        set_bsdf(bsdf, "Subsurface Scale", 0.005)
    return mat


def make_champagne_gold_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("ChampagneGold")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, "Base Color", (0.86, 0.67, 0.36, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.18)
    return mat


def make_wet_obsidian_stage_material() -> bpy.types.Material:
    """Procedural dark wet volcanic slate with glossy micro-puddles & stone bump."""
    mat = bpy.data.materials.new("WetObsidianSlate")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise_stone = nt.nodes.new("ShaderNodeTexNoise")
    noise_puddle = nt.nodes.new("ShaderNodeTexNoise")
    ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
    bump = nt.nodes.new("ShaderNodeBump")

    noise_stone.inputs["Scale"].default_value = 34.0
    noise_stone.inputs["Detail"].default_value = 12.0
    noise_stone.inputs["Roughness"].default_value = 0.72

    noise_puddle.inputs["Scale"].default_value = 6.5
    noise_puddle.inputs["Detail"].default_value = 5.0

    ramp_rough.color_ramp.elements[0].position = 0.42
    ramp_rough.color_ramp.elements[0].color = (0.045, 0.045, 0.045, 1.0)  # Wet sheen puddle
    ramp_rough.color_ramp.elements[1].position = 0.66
    ramp_rough.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)  # Dark matte basalt

    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.0025

    set_bsdf(bsdf, "Base Color", (0.007, 0.006, 0.005, 1.0))
    set_bsdf(bsdf, "Specular IOR Level", 0.45)
    set_bsdf(bsdf, "Coat Weight", 0.32)
    set_bsdf(bsdf, "Coat Roughness", 0.06)

    nt.links.new(tex_coord.outputs["Object"], noise_stone.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise_puddle.inputs["Vector"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise_stone.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3D Geometry Builders (Real-World Meter Scale: 30ml Bottle = ~11cm Tall)
# ---------------------------------------------------------------------------

def build_bottle_assembly(label_color: Path, label_bump: Path) -> bpy.types.Object:
    root = bpy.data.objects.new("NusaGlowBottleRoot", None)
    bpy.context.collection.objects.link(root)

    mat_glass = make_amber_glass_material()
    mat_liquid = make_serum_liquid_material()
    mat_label = make_label_material(label_color, label_bump)
    mat_collar = make_white_cap_material(silicone=False)
    mat_bulb = make_white_cap_material(silicone=True)
    mat_gold = make_champagne_gold_material()

    # 1. Outer thick amber glass bottle (real-world dimensions in meters)
    bottle_profile = [
        (0.001, 0.000),
        (0.014, 0.0025),  # Subtle authentic punt indentation on bottom
        (0.017, 0.000),
        (0.0175, 0.002),
        (0.0180, 0.005),
        (0.0180, 0.049),  # Cylindrical glass body (diameter = 3.6cm)
        (0.0176, 0.053),
        (0.0155, 0.058),  # Smooth curved glass shoulder
        (0.0115, 0.063),
        (0.0085, 0.066),
        (0.0082, 0.072),  # Glass neck
        (0.0065, 0.072),  # Inner glass wall thickness
        (0.0065, 0.065),
        (0.0152, 0.050),
        (0.0152, 0.006),
        (0.001, 0.006),
    ]
    bottle = create_lathe_object("AmberBottleGlass", bottle_profile, segments=96, subsurf_levels=1)
    bottle.data.materials.append(mat_glass)
    bottle.parent = root

    # 2. Inner golden Vitamin C serum liquid with slight concave meniscus
    liquid_profile = [
        (0.001, 0.0065),
        (0.0148, 0.0065),
        (0.0148, 0.0465),
        (0.0135, 0.0458),
        (0.001, 0.0455),
    ]
    liquid = create_lathe_object("GoldenSerumCore", liquid_profile, segments=72, subsurf_levels=1)
    liquid.data.materials.append(mat_liquid)
    liquid.parent = root

    # 3. Internal glass pipette tube visible subtly through the glowing amber glass
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0022, depth=0.054, location=(0, 0, 0.038))
    pipette = bpy.context.active_object
    pipette.name = "InnerGlassPipette"
    for p in pipette.data.polygons:
        p.use_smooth = True
    pipette.data.materials.append(mat_liquid)
    pipette.parent = root

    # 4. Textured cream paper wrap label (270-degree open cylinder facing -Y camera!)
    # Note: In Blender default camera sits at -Y looking toward +Y.
    seg = 96
    arc = math.radians(272.0)
    r_lbl = 0.01816
    z0, z1 = 0.0085, 0.0455
    mesh = bpy.data.meshes.new("PaperLabelMesh")
    verts = []
    faces = []
    for zi, z in enumerate((z0, z1)):
        for i in range(seg + 1):
            u = i / seg
            # Center (u=0.5) at angle = -pi/2 (-Y axis facing camera!)
            ang = -math.pi / 2.0 + (u - 0.5) * arc
            verts.append((r_lbl * math.cos(ang), r_lbl * math.sin(ang), z))
    for i in range(seg):
        b0 = i
        b1 = i + 1
        t1 = (seg + 1) + i + 1
        t0 = (seg + 1) + i
        faces.append((b0, b1, t1, t0))
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            is_top = vi >= (seg + 1)
            col_i = vi - (seg + 1) if is_top else vi
            uv_layer.data[li].uv = (col_i / seg, 1.0 if is_top else 0.0)
    mesh.update()
    label_obj = bpy.data.objects.new("PaperLabel", mesh)
    bpy.context.collection.objects.link(label_obj)
    label_obj.data.materials.append(mat_label)
    label_obj.parent = root

    # 5. Brushed champagne-gold neck collar ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.0104, depth=0.0022, location=(0, 0, 0.0682))
    ring = bpy.context.active_object
    ring.name = "GoldCollarRing"
    for p in ring.data.polygons:
        p.use_smooth = True
    ring.data.materials.append(mat_gold)
    ring.parent = root

    # 6. White matte ribbed dropper collar
    collar_profile = [
        (0.0086, 0.0692),
        (0.0102, 0.0696),
        (0.0102, 0.0830),
        (0.0094, 0.0842),
        (0.0062, 0.0844),
    ]
    collar = create_lathe_object("DropperCollar", collar_profile, segments=96, subsurf_levels=1)
    collar.data.materials.append(mat_collar)
    collar.parent = root

    # 7. Soft-touch silicone dropper bulb
    bulb_profile = [
        (0.0061, 0.0842),
        (0.0060, 0.0940),
        (0.0056, 0.0995),
        (0.0044, 0.1030),
        (0.0022, 0.1050),
        (0.0001, 0.1056),
    ]
    bulb = create_lathe_object("DropperBulb", bulb_profile, segments=64, subsurf_levels=1)
    bulb.data.materials.append(mat_bulb)
    bulb.parent = root

    return root


def build_stage_and_droplets(total_frames: int) -> None:
    # Dark wet obsidian slate studio floor
    bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, 0.0))
    floor = bpy.context.active_object
    floor.name = "WetObsidianFloor"
    floor.data.materials.append(make_wet_obsidian_stage_material())

    # Seamless dark cyclorama backdrop far behind so rim-light isolates cleanly
    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0, 0.45, 0.35), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.name = "StudioBackdrop"
    wall_mat = bpy.data.materials.new("MatteEspressoBackdrop")
    wall_mat.use_nodes = True
    bsdf = wall_mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, "Base Color", (0.010, 0.008, 0.007, 1.0))
    set_bsdf(bsdf, "Roughness", 0.92)
    wall.data.materials.append(wall_mat)

    # Suspended refractive golden serum droplets at varying distances (true optical bokeh!)
    mat_drop = make_serum_liquid_material()
    droplet_specs = [
        # (x, y, z, radius, drift_z)
        (-0.042, -0.025, 0.048, 0.0032, 0.007),
        (0.046, -0.018, 0.072, 0.0026, -0.006),
        (-0.032, 0.035, 0.088, 0.0040, 0.008),
        (0.036, 0.040, 0.028, 0.0035, 0.005),
        (-0.058, 0.010, 0.024, 0.0022, -0.005),
        (0.055, -0.045, 0.056, 0.0020, 0.006),
        (-0.018, -0.068, 0.078, 0.0025, -0.004),  # Foreground bokeh orb
        (0.028, -0.072, 0.032, 0.0022, 0.005),    # Foreground bokeh orb
        (-0.048, 0.065, 0.062, 0.0045, 0.006),    # Background bokeh orb
        (0.052, 0.075, 0.095, 0.0038, -0.005),    # Background bokeh orb
    ]

    for idx, (x, y, z, rad, dz) in enumerate(droplet_specs):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=rad, location=(x, y, z))
        drop = bpy.context.active_object
        drop.name = f"SerumDroplet_{idx:02d}"
        for p in drop.data.polygons:
            p.use_smooth = True
        drop.data.materials.append(mat_drop)

        # Gentle floating drift animation
        drop.location = (x, y, z)
        drop.keyframe_insert(data_path="location", frame=1)
        drop.location = (x + 0.004 * math.sin(idx), y, z + dz)
        drop.keyframe_insert(data_path="location", frame=total_frames // 2)
        drop.location = (x, y, z + dz * 0.4)
        drop.keyframe_insert(data_path="location", frame=total_frames)


# ---------------------------------------------------------------------------
# Pro 5-Light Commercial Studio Rig + Animated 85mm Cinema Camera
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
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y

    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = location
    # Hide light panel geometry from direct camera view while preserving reflections & illumination
    lobj.visible_camera = False

    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_lighting(total_frames: int, engine: str = "cycles") -> None:
    # Deep moody espresso-black studio world so ONLY precision softboxes sculpt the bottle
    world = bpy.data.worlds.new("LuxuryStudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.004, 0.003, 0.0025, 1.0)
    bg.inputs["Strength"].default_value = 0.05

    target = (0.0, 0.0, 0.048)

    # Calibrated physical wattages for 10cm bottle at ~18-28cm distance (inverse-square safe!)
    # 1. Left tall studio strip-box (signature vertical glass highlight)
    add_area_light(
        "StripBox_Left",
        location=(-0.22, -0.10, 0.095),
        target=target,
        energy=1.0 if engine == "eevee" else 1.15,
        color=(1.0, 0.93, 0.84),
        size_x=0.028,
        size_y=0.22,
    )

    # 2. Right tall warm strip-box (glides gently during orbit to sweep reflections!)
    right_strip = add_area_light(
        "StripBox_Right",
        location=(0.21, -0.09, 0.085),
        target=target,
        energy=0.85 if engine == "eevee" else 0.95,
        color=(1.0, 0.80, 0.55),
        size_x=0.026,
        size_y=0.20,
    )
    right_strip.keyframe_insert(data_path="location", frame=1)
    right_strip.location = (0.24, -0.14, 0.105)
    right_strip.keyframe_insert(data_path="location", frame=total_frames // 2)
    right_strip.location = (0.20, -0.08, 0.085)
    right_strip.keyframe_insert(data_path="location", frame=total_frames)

    # 3. Hero Golden Backlight directly behind amber bottle (makes serum glow liquid gold!)
    add_area_light(
        "GoldenBacklight",
        location=(0.0, 0.16, 0.045),
        target=(0.0, 0.0, 0.036),
        energy=1.65 if engine == "eevee" else 3.2,
        color=(1.0, 0.55, 0.14),
        size_x=0.038,
        size_y=0.095,
    )

    # 4. Soft Overhead Key Softbox (sculpts dropper cap & shoulders without blowing out white)
    add_area_light(
        "OverheadSoftbox",
        location=(0.02, -0.06, 0.32),
        target=(0.0, 0.0, 0.06),
        energy=0.65,
        color=(1.0, 0.95, 0.88),
        size_x=0.14,
        size_y=0.10,
    )

    # 5. Gentle Front-Left Label Fill (keeps NUSAGLOW cream label crisp & rich, never clipped)
    add_area_light(
        "FrontLabelFill",
        location=(-0.12, -0.30, 0.075),
        target=(0.0, -0.015, 0.032),
        energy=0.52,
        color=(1.0, 0.94, 0.86),
        size_x=0.14,
        size_y=0.14,
    )


def setup_cinema_camera(total_frames: int) -> bpy.types.Object:
    # Focus & Track target right on the front label surface
    focus_empty = bpy.data.objects.new("CameraFocusTarget", None)
    focus_empty.location = (0.0, -0.010, 0.048)
    bpy.context.collection.objects.link(focus_empty)

    cam_data = bpy.data.cameras.new("CinemaCam85mm")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 10.0

    # Authentic shallow optical Depth of Field
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus_empty
    cam_data.dof.aperture_fstop = 2.4
    cam_data.dof.aperture_blades = 7

    cam_obj = bpy.data.objects.new("CinemaCam85mm", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = focus_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Cinematic 3-beat camera orbit choreography (real-world meter distances for 85mm vertical 9:16)
    # Keyframe format: (frame_ratio, azimuth_deg, radius_m, height_m)
    waypoints = [
        (0.00, 34.0, 0.44, 0.042),   # Dramatic low-angle right-side rim-lit profile
        (0.32, 12.0, 0.37, 0.062),   # Smooth push-in toward front hero
        (0.68, -22.0, 0.39, 0.072),  # Luxury orbit to left side catching speculars
        (1.00, 3.0, 0.42, 0.056),    # Majestic front hero settle (ready for Remotion end-card!)
    ]

    for ratio, az_deg, rad, h in waypoints:
        f = max(1, min(total_frames, int(round(ratio * (total_frames - 1))) + 1))
        az = math.radians(az_deg)
        x = rad * math.sin(az)
        y = -rad * math.cos(az)
        cam_obj.location = (x, y, h)
        cam_obj.keyframe_insert(data_path="location", frame=f)

    # Smooth Bezier easing on all camera curves
    if cam_obj.animation_data and cam_obj.animation_data.action:
        for fc in cam_obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

    return cam_obj


# ---------------------------------------------------------------------------
# Cycles GPU Configuration & Rendering
# ---------------------------------------------------------------------------

def configure_cycles(args: argparse.Namespace) -> str:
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

    # AgX Cinema Filmic Color Management (Blender 4.2+)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -0.25

    if args.engine == "eevee":
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = args.samples
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        print(f"[EEVEE_NEXT] Configured with raytracing=True | Samples: {args.samples}")
        return "EEVEE_NEXT"

    scene.render.engine = "CYCLES"

    # High-bounce glass & liquid ray-tracing settings (prevents dark/black glass!)
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 12
    scene.cycles.volume_bounces = 2
    scene.cycles.transparent_max_bounces = 8

    # Auto-detect NVIDIA OptiX -> CUDA -> CPU
    prefs = bpy.context.preferences.addons["cycles"].preferences
    active_backend = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devices = [d for d in prefs.devices if d.type != "CPU"]
            if gpu_devices:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                scene.cycles.device = "GPU"
                active_backend = f"{backend} ({', '.join(d.name for d in gpu_devices)})"
                break
        except Exception:
            continue

    if active_backend == "CPU":
        scene.cycles.device = "CPU"

    print(f"[CYCLES] Active render device: {active_backend} | Samples: {args.samples}")
    return active_backend


def encode_mp4(frames_dir: Path, out_mp4: Path, fps: int) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    print(f"[FFMPEG] Encoding {out_mp4} ...")
    subprocess.run(cmd, check=True)
    print(f"[DONE] Saved MP4: {out_mp4}")


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/5] Generating 2K cotton-paper label + bump texture...")
    label_color, label_bump = generate_label_textures(
        out_dir=out_dir,
        brand=args.brand,
        tagline=args.tagline,
        line=args.line,
        subtitle=args.subtitle,
        volume=args.volume,
        font_dir=args.font_dir,
    )

    print("[2/5] Building photorealistic 3D bottle, liquid, & wet obsidian stage...")
    clear_scene()
    build_bottle_assembly(label_color, label_bump)
    build_stage_and_droplets(args.frames)

    print("[3/5] Configuring 5-light luxury studio & 85mm f/2.4 cinema camera...")
    setup_studio_lighting(args.frames, engine=args.engine)
    setup_cinema_camera(args.frames)

    print("[4/5] Configuring Cycles path-tracing...")
    configure_cycles(args)

    # Save inspectable .blend file so you can also open/tweak it in Blender GUI anytime
    blend_path = out_dir / "nusaglow_cycles_studio.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[BLEND] Saved scene: {blend_path}")

    scene = bpy.context.scene

    if args.single_frame > 0:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        f = max(1, min(args.frames, args.single_frame))
        scene.frame_set(f)
        out_png = stills_dir / f"local_f{f:04d}.png"
        scene.render.filepath = str(out_png)
        print(f"[5/5] Rendering single preview frame {f} ({args.width}x{args.height}, {args.samples} samples)...")
        bpy.ops.render.render(write_still=True)
        print(f"[DONE] Saved single frame: {out_png}")
        return

    if args.preview:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        preview_frames = [
            1,
            max(1, args.frames // 2),
            args.frames,
        ]
        print(f"[5/5] Rendering 3 preview stills: {preview_frames} ...")
        for f in preview_frames:
            scene.frame_set(f)
            scene.render.filepath = str(stills_dir / f"preview_f{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"[DONE] Preview stills saved to: {stills_dir}")
        return

    mp4_path = out_dir / f"{args.brand.lower()}_{args.engine}_3d.mp4"
    has_ext_ffmpeg = shutil.which("ffmpeg") is not None

    if has_ext_ffmpeg:
        frames_dir = out_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(frames_dir / "frame_")
        print(f"[5/5] Rendering full animation ({args.frames} frames @ {args.width}x{args.height})...")
        bpy.ops.render.render(animation=True)
        encode_mp4(frames_dir, mp4_path, args.fps)
    else:
        # Use Blender's built-in FFmpeg H.264 encoder when system ffmpeg is not in PATH
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        scene.render.filepath = str(mp4_path)
        print(f"[5/5] Rendering direct MP4 via Blender FFmpeg ({args.frames} frames @ {args.width}x{args.height})...")
        bpy.ops.render.render(animation=True)
        print(f"[DONE] Saved direct MP4: {mp4_path}")


if __name__ == "__main__":
    main()
