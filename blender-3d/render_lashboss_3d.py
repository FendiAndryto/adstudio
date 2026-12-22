"""
Photorealistic 3D LashBoss Rosemary Hair Growth Oil 50ml Commercial Renderer (Blender 4.2+ Cycles GPU & EEVEE Next).

Faithfully reproduces the real LashBoss 50ml bottle:
- 50ml Boston-round frosted satin amber glass bottle with volumetric absorption & thick solid glass base
- Internal golden rosemary oil core with meniscus + visible inner glass pipette silhouette
- Exact 2K white ceramic silk-screen typography (LASH BOSS / ROSEMARY / Hair Growth Oil) printed directly on glass
- Signature pastel sage-lime matte-satin collar & soft-touch translucent silicone dropper bulb
- Wet dark volcanic basalt stage with micro-puddle reflections + 3D fresh botanical rosemary sprigs
- Suspended refractive golden oil droplets with 85mm f/2.4 7-blade optical bokeh DOF
- Pro 5-light studio rig (AgX Punchy color management) + smooth 6-second cinema camera orbit

Usage:
  # Fast local look-dev preview (EEVEE Next via uv):
  uv run python render_lashboss_3d.py --engine eevee --single-frame 60 --width 720 --height 1280 --samples 24 --out-dir lashboss_eevee_out

  # Colab Pro GPU (L4/A100) 3-still preview:
  blender --background --python render_lashboss_3d.py -- --preview --samples 96 --out-dir /content/lashboss_cycles_out

  # Colab Pro GPU (L4/A100) Full 6s 1080x1920 30fps Cycles MP4:
  blender --background --python render_lashboss_3d.py -- --full --frames 180 --samples 88 --out-dir /content/lashboss_cycles_out
"""

from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

import bpy
import bmesh
from mathutils import Euler, Vector

try:
    from PIL import Image, ImageFilter
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageFilter = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# CLI Parsing
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    argv = sys.argv
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]

    parser = argparse.ArgumentParser(description="Render LashBoss 50ml 3D Cycles/EEVEE commercial")
    parser.add_argument("--preview", action="store_true", help="Render 3 keyframe preview stills")
    parser.add_argument("--single-frame", type=int, default=0, help="Render 1 specific frame for fast look-dev")
    parser.add_argument("--full", action="store_true", help="Render full animation & encode MP4")
    parser.add_argument("--engine", choices=["cycles", "eevee"], default="cycles", help="Render engine")
    parser.add_argument("--decal", default="", help="Path to 2K transparent RGBA silk-screen decal PNG")
    parser.add_argument("--ref-image", default="", help="Optional path to lashboss-before.png to auto-extract decal")
    parser.add_argument("--width", type=int, default=1080, help="Output width (default 1080)")
    parser.add_argument("--height", type=int, default=1920, help="Output height (default 1920)")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default 30)")
    parser.add_argument("--frames", type=int, default=180, help="Total frames (default 180 = 6.0s)")
    parser.add_argument("--samples", type=int, default=88, help="Render samples per pixel")
    parser.add_argument("--out-dir", default="lashboss_cycles_out", help="Output directory")
    args = parser.parse_args(script_args)
    if not args.preview and not args.full and args.single_frame <= 0:
        args.preview = True
    return args


# ---------------------------------------------------------------------------
# Silk-Screen Decal Resolution / Auto-Extraction
# ---------------------------------------------------------------------------

def extract_decal_from_reference(ref_path: Path, out_decal_path: Path) -> Path:
    """Unwarps the exact white silk-screen typography from lashboss-before.png into a 2K RGBA decal."""
    if Image is None or ImageFilter is None:
        raise RuntimeError("Pillow is required to auto-extract the silk-screen decal.")

    im = Image.open(ref_path).convert("RGB")
    px = im.load()

    cx = 510.0
    r_px = 155.0
    y_top_cyl = 470
    y_bot_cyl = 820
    w, h = 2048, 2048
    half_arc = math.radians(130.0 / 2.0)

    mask_src = Image.new("L", im.size, 0)
    mpx = mask_src.load()
    for y in range(485, 775):
        for x in range(385, 645):
            _r, _g, b = px[x, y]
            val = max(0.0, min(1.0, (b - 68) / (196 - 68)))
            val = val * val * (3.0 - 2.0 * val)
            mpx[x, y] = int(round(val * 255))

    mask_smooth = mask_src.filter(ImageFilter.GaussianBlur(radius=0.55))
    mspx = mask_smooth.load()
    src_w, src_h = mask_smooth.size

    def sample_bilinear(fx: float, fy: float) -> float:
        x0 = int(math.floor(fx))
        y0 = int(math.floor(fy))
        dx = fx - x0
        dy = fy - y0
        if x0 < 0 or y0 < 0 or x0 + 1 >= src_w or y0 + 1 >= src_h:
            return 0.0
        v00 = mspx[x0, y0]
        v10 = mspx[x0 + 1, y0]
        v01 = mspx[x0, y0 + 1]
        v11 = mspx[x0 + 1, y0 + 1]
        return v00 * (1 - dx) * (1 - dy) + v10 * dx * (1 - dy) + v01 * (1 - dx) * dy + v11 * dx * dy

    decal = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    dpx = decal.load()
    for dy in range(h):
        sy = y_top_cyl + (dy / (h - 1)) * (y_bot_cyl - y_top_cyl)
        for dx in range(w):
            theta = -half_arc + (dx / (w - 1)) * (2.0 * half_arc)
            sx = cx + r_px * math.sin(theta)
            a = sample_bilinear(sx, sy) / 255.0
            a_sharp = max(0.0, min(1.0, (a - 0.35) / 0.26))
            a_sharp = a_sharp * a_sharp * (3.0 - 2.0 * a_sharp)
            ai = int(round(a_sharp * 255))
            if ai > 0:
                dpx[dx, dy] = (250, 248, 243, ai)

    out_decal_path.parent.mkdir(parents=True, exist_ok=True)
    decal.save(out_decal_path, "PNG")
    return out_decal_path


def resolve_decal_path(args: argparse.Namespace, out_dir: Path) -> Path:
    script_dir = Path(__file__).resolve().parent
    candidates: list[Path] = []
    if args.decal:
        candidates.append(Path(args.decal))
    candidates += [
        script_dir / "assets" / "lashboss_print_decal.png",
        Path("/content/lashboss_print_decal.png"),
        Path("/content/assets/lashboss_print_decal.png"),
    ]
    for p in candidates:
        if p.exists():
            return p.resolve()

    ref_candidates: list[Path] = []
    if args.ref_image:
        ref_candidates.append(Path(args.ref_image))
    ref_candidates += [
        script_dir.parent / "showcase" / "lashboss" / "assets" / "lashboss-before.png",
        Path("/content/lashboss-before.png"),
    ]
    for rp in ref_candidates:
        if rp.exists():
            return extract_decal_from_reference(rp, out_dir / "lashboss_print_decal.png")

    raise FileNotFoundError(
        "Could not find lashboss_print_decal.png or lashboss-before.png. "
        "Pass --decal <path> or place lashboss_print_decal.png in /content/ or blender-3d/assets/."
    )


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
# Physically Based LashBoss Materials (Frosted Amber + Pastel Sage + Silk-Screen)
# ---------------------------------------------------------------------------

def make_frosted_amber_glass_material(engine: str) -> bpy.types.Material:
    mat = bpy.data.materials.new("LashBossFrostedAmberGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")

    # Fine satin acid-etched frosting micro-grain
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 520.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.22, 0.22, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.30, 0.30, 0.30, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.022
    bump.inputs["Distance"].default_value = 0.00014

    # Warm honey-cognac frosted amber glass matching real LashBoss 50ml bottle (balanced R:G avoids salmon shift in AgX)
    set_bsdf(bsdf, "Base Color", (0.90, 0.56, 0.09, 1.0))
    set_bsdf(bsdf, "IOR", 1.52)
    set_bsdf(bsdf, "Transmission Weight", 0.90 if engine == "cycles" else 0.84)
    set_bsdf(bsdf, "Coat Weight", 0.08)
    set_bsdf(bsdf, "Coat Roughness", 0.24)

    vol.inputs["Color"].default_value = (0.76, 0.42, 0.015, 1.0)
    vol.inputs["Density"].default_value = 145.0

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    return mat


def make_rosemary_oil_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("GoldenRosemaryOil")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")

    set_bsdf(bsdf, "Base Color", (0.96, 0.68, 0.12, 1.0))
    set_bsdf(bsdf, "Roughness", 0.015)
    set_bsdf(bsdf, "IOR", 1.46)
    set_bsdf(bsdf, "Transmission Weight", 0.98)

    vol.inputs["Color"].default_value = (0.92, 0.58, 0.04, 1.0)
    vol.inputs["Density"].default_value = 62.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    return mat


def make_inner_pipette_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("InnerGlassPipette")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (0.85, 0.58, 0.25, 1.0))
    set_bsdf(bsdf, "Roughness", 0.08)
    set_bsdf(bsdf, "IOR", 1.48)
    set_bsdf(bsdf, "Transmission Weight", 0.85)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_silkscreen_decal_material(decal_path: Path) -> bpy.types.Material:
    """Crisp white ceramic silk-screen ink printed directly on the frosted amber glass."""
    mat = bpy.data.materials.new("LashBossSilkScreenPrint")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    ink_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    bump = nt.nodes.new("ShaderNodeBump")

    img = bpy.data.images.load(str(decal_path))
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "CLIP"

    # Slightly warm crisp ceramic-white print ink with strong legibility on frosted amber
    set_bsdf(ink_bsdf, "Base Color", (0.99, 0.98, 0.96, 1.0))
    set_bsdf(ink_bsdf, "Roughness", 0.34)
    set_bsdf(ink_bsdf, "Specular IOR Level", 0.38)
    set_bsdf(ink_bsdf, "Coat Weight", 0.18)
    set_bsdf(ink_bsdf, "Coat Roughness", 0.18)
    set_bsdf(ink_bsdf, "Emission Color", (0.99, 0.98, 0.96, 1.0))
    set_bsdf(ink_bsdf, "Emission Strength", 0.12)

    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.0002

    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tex.outputs["Alpha"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], ink_bsdf.inputs["Normal"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(ink_bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass
    return mat


def make_pastel_sage_cap_material(silicone: bool = False) -> bpy.types.Material:
    """Signature LashBoss pastel matcha/sage-lime collar & soft-touch silicone dropper bulb."""
    mat = bpy.data.materials.new("LashBossSiliconeBulb" if silicone else "LashBossPastelCollar")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    if silicone:
        # Reference sampled ~#DAEAB9 -> calibrated linear RGB for AgX Punchy
        set_bsdf(bsdf, "Base Color", (0.58, 0.82, 0.36, 1.0))
        set_bsdf(bsdf, "Roughness", 0.42)
        set_bsdf(bsdf, "Specular IOR Level", 0.35)
        set_bsdf(bsdf, "Coat Weight", 0.10)
        set_bsdf(bsdf, "Coat Roughness", 0.28)
        set_bsdf(bsdf, "Subsurface Weight", 0.24)
        set_bsdf(bsdf, "Subsurface Scale", 0.0045)
    else:
        # Reference sampled ~#CADFA3 -> satin molded PP collar
        set_bsdf(bsdf, "Base Color", (0.48, 0.74, 0.26, 1.0))
        set_bsdf(bsdf, "Roughness", 0.28)
        set_bsdf(bsdf, "Specular IOR Level", 0.42)
        set_bsdf(bsdf, "Coat Weight", 0.20)
        set_bsdf(bsdf, "Coat Roughness", 0.18)
    return mat


def make_wet_obsidian_stage_material() -> bpy.types.Material:
    """Dark wet volcanic slate with subtle glossy micro-puddles & stone bump."""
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
    ramp_rough.color_ramp.elements[0].color = (0.18, 0.18, 0.18, 1.0)
    ramp_rough.color_ramp.elements[1].position = 0.72
    ramp_rough.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)

    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.0024

    set_bsdf(bsdf, "Base Color", (0.005, 0.0045, 0.004, 1.0))
    set_bsdf(bsdf, "Specular IOR Level", 0.24)
    set_bsdf(bsdf, "Coat Weight", 0.08)
    set_bsdf(bsdf, "Coat Roughness", 0.18)

    nt.links.new(tex_coord.outputs["Object"], noise_stone.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise_puddle.inputs["Vector"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise_stone.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rosemary_needle_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("FreshRosemaryNeedle")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 60.0
    noise.inputs["Detail"].default_value = 5.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.025, 0.085, 0.028, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.085, 0.195, 0.068, 1.0)

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, "Roughness", 0.24)
    set_bsdf(bsdf, "Coat Weight", 0.55)
    set_bsdf(bsdf, "Coat Roughness", 0.08)
    set_bsdf(bsdf, "Subsurface Weight", 0.16)
    set_bsdf(bsdf, "Subsurface Scale", 0.002)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rosemary_stem_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("RosemaryWoodyStem")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (0.09, 0.068, 0.032, 1.0))
    set_bsdf(bsdf, "Roughness", 0.42)
    set_bsdf(bsdf, "Coat Weight", 0.40)
    set_bsdf(bsdf, "Coat Roughness", 0.12)
    return mat


# ---------------------------------------------------------------------------
# 3D Geometry Builders (Real-World Meter Scale: 50ml LashBoss = 11.8cm Tall)
# ---------------------------------------------------------------------------

def build_lashboss_bottle(decal_path: Path, engine: str) -> bpy.types.Object:
    root = bpy.data.objects.new("LashBossBottleRoot", None)
    bpy.context.collection.objects.link(root)

    mat_glass = make_frosted_amber_glass_material(engine)
    mat_oil = make_rosemary_oil_material()
    mat_pipette = make_inner_pipette_material()
    mat_decal = make_silkscreen_decal_material(decal_path)
    mat_collar = make_pastel_sage_cap_material(silicone=False)
    mat_bulb = make_pastel_sage_cap_material(silicone=True)

    # 1. Outer 50ml frosted amber Boston-round glass bottle (measured from lashboss-before.png)
    # Total bottle height with dropper = 11.8cm (0.118m); body diameter = 3.72cm (r = 0.0186m)
    bottle_profile = [
        (0.0008, 0.0008),
        (0.0138, 0.0028),  # Subtle authentic glass punt
        (0.0168, 0.0000),  # Bottom contact ring
        (0.0176, 0.0012),
        (0.0183, 0.0036),
        (0.0186, 0.0068),
        (0.0186, 0.0645),  # Straight cylindrical 50ml body
        (0.0183, 0.0682),
        (0.0168, 0.0718),  # Smooth Boston-round shoulder curve
        (0.0138, 0.0748),
        (0.0102, 0.0768),
        (0.0090, 0.0782),  # Visible glass neck below pastel green collar
        (0.0090, 0.0825),
        (0.0096, 0.0835),  # Subtle neck finish ring
        (0.0092, 0.0852),
        (0.0068, 0.0852),  # Inner wall thickness (~2.8mm)
        (0.0068, 0.0772),
        (0.0156, 0.0655),
        (0.0156, 0.0082),  # Thick solid amber glass foot (creates signature dark base!)
        (0.0008, 0.0082),
    ]
    bottle = create_lathe_object("LashBossFrostedGlass", bottle_profile, segments=96, subsurf_levels=1)
    bottle.data.materials.append(mat_glass)
    bottle.parent = root

    # 2. Inner golden rosemary hair growth oil core (~90% full up to shoulder for smooth glow behind logo)
    oil_profile = [
        (0.0008, 0.0088),
        (0.0152, 0.0088),
        (0.0152, 0.0650),
        (0.0138, 0.0672),
        (0.0124, 0.0662),
        (0.0008, 0.0658),
    ]
    oil = create_lathe_object("GoldenRosemaryOilCore", oil_profile, segments=72, subsurf_levels=1)
    oil.data.materials.append(mat_oil)
    oil.parent = root

    # 3. Internal glass dropper pipette tube (softly visible through frosted amber glass)
    pipette_profile = [
        (0.0007, 0.0135),
        (0.0014, 0.0155),
        (0.0024, 0.0235),
        (0.0026, 0.0840),
        (0.0016, 0.0840),
        (0.0016, 0.0240),
        (0.0007, 0.0150),
    ]
    pipette = create_lathe_object("InnerGlassPipette", pipette_profile, segments=40, subsurf_levels=1)
    pipette.data.materials.append(mat_pipette)
    pipette.parent = root

    # 4. Crisp White Ceramic Silk-Screen Typography Decal (130 deg arc centered on -Y front!)
    # Matches exact cylindrical unwarping bounds from lashboss-before.png (1:1 aspect ratio)
    seg = 96
    arc = math.radians(130.0)
    r_decal = 0.01873
    z0, z1 = 0.0218, 0.0638
    dmesh = bpy.data.meshes.new("LashBossSilkScreenMesh")
    dverts = []
    dfaces = []
    for z in (z0, z1):
        for i in range(seg + 1):
            u = i / seg
            ang = -math.pi / 2.0 + (u - 0.5) * arc
            dverts.append((r_decal * math.cos(ang), r_decal * math.sin(ang), z))
    for i in range(seg):
        b0 = i
        b1 = i + 1
        t1 = (seg + 1) + i + 1
        t0 = (seg + 1) + i
        dfaces.append((b0, b1, t1, t0))
    dmesh.from_pydata(dverts, [], dfaces)
    uv_layer = dmesh.uv_layers.new(name="UVMap")
    for poly in dmesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = dmesh.loops[li].vertex_index
            is_top = vi >= (seg + 1)
            col_i = vi - (seg + 1) if is_top else vi
            uv_layer.data[li].uv = (col_i / seg, 1.0 if is_top else 0.0)
    dmesh.update()
    decal_obj = bpy.data.objects.new("LashBossSilkScreenPrint", dmesh)
    bpy.context.collection.objects.link(decal_obj)
    decal_obj.data.materials.append(mat_decal)
    decal_obj.parent = root

    # 5. Signature Pastel Sage-Lime Smooth Cylindrical Collar (NO gold ring)
    collar_profile = [
        (0.0088, 0.0830),
        (0.0103, 0.0832),
        (0.0106, 0.0840),
        (0.0106, 0.0972),
        (0.0102, 0.0981),
        (0.0092, 0.0984),
        (0.0066, 0.0984),
    ]
    collar = create_lathe_object("LashBossPastelCollar", collar_profile, segments=96, subsurf_levels=1)
    collar.data.materials.append(mat_collar)
    collar.parent = root

    # 6. Matching Pastel Sage-Lime Soft-Touch Silicone Dropper Bulb
    bulb_profile = [
        (0.0068, 0.0982),
        (0.0070, 0.0992),  # Subtle authentic lower silicone flange
        (0.0060, 0.1008),
        (0.0057, 0.1035),
        (0.0056, 0.1112),
        (0.0051, 0.1145),
        (0.0038, 0.1168),
        (0.0018, 0.1179),
        (0.0001, 0.1182),
    ]
    bulb = create_lathe_object("LashBossSiliconeBulb", bulb_profile, segments=72, subsurf_levels=1)
    bulb.data.materials.append(mat_bulb)
    bulb.parent = root

    return root


def build_rosemary_sprig(
    name: str,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float],
    length: float,
    needle_mat: bpy.types.Material,
    stem_mat: bpy.types.Material,
) -> bpy.types.Object:
    """Builds a botanical multi-whorl 3D fresh rosemary sprig."""
    root = bpy.data.objects.new(name, None)
    root.location = location
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rotation_deg), "XYZ")
    bpy.context.collection.objects.link(root)

    stem_mesh = bpy.data.meshes.new(f"{name}_StemMesh")
    bm = bmesh.new()
    segs = 10
    steps = 16
    rings = []
    for i in range(steps + 1):
        t = i / steps
        x = t * length
        z = 0.0018 * math.sin(t * math.pi * 0.85)
        r = 0.00125 * (1.0 - 0.55 * t)
        ring = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            ring.append(bm.verts.new((x, r * math.cos(ang), z + r * math.sin(ang))))
        rings.append(ring)
    for i in range(steps):
        for s in range(segs):
            sn = (s + 1) % segs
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

    needles_mesh = bpy.data.meshes.new(f"{name}_NeedlesMesh")
    nbm = bmesh.new()
    nodes_count = 16
    for ni in range(nodes_count):
        t = 0.06 + 0.90 * (ni / max(1, nodes_count - 1))
        base_x = t * length
        base_z = 0.0018 * math.sin(t * math.pi * 0.85)
        n_len = (0.0145 - 0.0055 * t) * (0.90 + 0.18 * ((ni * 7) % 3) / 2.0)

        angles_deg = [-50.0, 50.0, -22.0 if ni % 2 == 0 else 22.0]
        pitches = [0.24, 0.26, 0.58]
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
                    + up_v * (0.0015 * math.sin(u * math.pi))
                )
                w = 0.00105 * math.sin(max(0.14, u) * math.pi * 0.88)
                h = 0.00050 * math.sin(max(0.14, u) * math.pi * 0.88)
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


def build_stage_rosemary_and_droplets(total_frames: int) -> None:
    # 1. Wet dark obsidian/basalt studio stage
    bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, 0.0))
    floor = bpy.context.active_object
    floor.name = "WetObsidianFloor"
    floor.data.materials.append(make_wet_obsidian_stage_material())

    # 2. Deep dark espresso-botanical cyclorama backdrop
    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0, 0.45, 0.35), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.name = "StudioBackdrop"
    wall_mat = bpy.data.materials.new("MatteEspressoBackdrop")
    wall_mat.use_nodes = True
    bsdf = wall_mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, "Base Color", (0.011, 0.009, 0.007, 1.0))
    set_bsdf(bsdf, "Roughness", 0.92)
    wall.data.materials.append(wall_mat)

    # 3. Botanical 3D fresh rosemary sprigs radiating naturally from behind/around bottle base
    mat_needle = make_rosemary_needle_material()
    mat_stem = make_rosemary_stem_material()

    build_rosemary_sprig(
        "RosemarySprig_FrontLeft",
        location=(-0.014, -0.005, 0.0028),
        rotation_deg=(-4.0, -5.0, 198.0),
        length=0.068,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
    )
    build_rosemary_sprig(
        "RosemarySprig_BackRight",
        location=(0.012, 0.022, 0.0032),
        rotation_deg=(-4.0, -8.0, 26.0),
        length=0.072,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
    )
    build_rosemary_sprig(
        "RosemarySprig_SideRight",
        location=(0.016, 0.002, 0.0026),
        rotation_deg=(4.0, -4.0, -16.0),
        length=0.056,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
    )

    # 4. Floating refractive golden rosemary oil droplets for real 85mm f/2.6 bokeh
    mat_drop = make_rosemary_oil_material()
    droplet_specs = [
        # (x, y, z, radius, drift_z)
        (-0.048, -0.022, 0.054, 0.0022, 0.007),
        (0.050, -0.018, 0.084, 0.0020, -0.006),
        (-0.036, 0.038, 0.098, 0.0029, 0.008),
        (0.038, 0.044, 0.034, 0.0026, 0.005),
        (-0.060, 0.012, 0.030, 0.0018, -0.005),
        (0.056, -0.038, 0.064, 0.0016, 0.006),
        (-0.024, -0.066, 0.092, 0.0019, -0.004),  # Foreground bokeh orb
        (0.032, -0.068, 0.038, 0.0017, 0.005),    # Foreground bokeh orb
        (-0.050, 0.070, 0.070, 0.0034, 0.006),    # Background bokeh orb
        (0.054, 0.078, 0.106, 0.0029, -0.005),    # Background bokeh orb
    ]

    for idx, (x, y, z, rad, dz) in enumerate(droplet_specs):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=rad, location=(x, y, z))
        drop = bpy.context.active_object
        drop.name = f"OilDroplet_{idx:02d}"
        for p in drop.data.polygons:
            p.use_smooth = True
        drop.data.materials.append(mat_drop)

        drop.location = (x, y, z)
        drop.keyframe_insert(data_path="location", frame=1)
        drop.location = (x + 0.004 * math.sin(idx), y, z + dz)
        drop.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
        drop.location = (x, y, z + dz * 0.4)
        drop.keyframe_insert(data_path="location", frame=total_frames)


# ---------------------------------------------------------------------------
# Pro 5-Light Botanical Luxury Studio Rig + Animated 85mm Cinema Camera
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
    lobj.visible_camera = False

    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_lighting(total_frames: int, engine: str = "cycles") -> None:
    world = bpy.data.worlds.new("LashBossStudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.005, 0.004, 0.003, 1.0)
    bg.inputs["Strength"].default_value = 0.05

    target = (0.0, 0.0, 0.055)

    # 1. Left tall studio strip-box (soft frosted-glass satin vertical sheen)
    add_area_light(
        "StripBox_Left",
        location=(-0.24, -0.10, 0.115),
        target=target,
        energy=1.05 if engine == "eevee" else 1.20,
        color=(1.0, 0.95, 0.88),
        size_x=0.055,
        size_y=0.24,
    )

    # 2. Right animated warm-gold strip-box (glides gently during orbit!)
    right_strip = add_area_light(
        "StripBox_Right",
        location=(0.24, -0.09, 0.105),
        target=target,
        energy=0.85 if engine == "eevee" else 0.95,
        color=(1.0, 0.86, 0.60),
        size_x=0.050,
        size_y=0.22,
    )
    right_strip.keyframe_insert(data_path="location", frame=1)
    right_strip.location = (0.27, -0.14, 0.125)
    right_strip.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
    right_strip.location = (0.22, -0.08, 0.105)
    right_strip.keyframe_insert(data_path="location", frame=total_frames)

    # 3. Hero Golden Backlight behind frosted amber glass (soft warm honey glow, never blows out floor!)
    back = add_area_light(
        "GoldenBacklight",
        location=(0.0, 0.22, 0.095),
        target=(0.0, 0.0, 0.056),
        energy=1.35 if engine == "eevee" else 1.65,
        color=(1.0, 0.80, 0.30),
        size_x=0.12,
        size_y=0.15,
    )
    back.visible_glossy = False

    # 4. Soft Overhead Key (sculpts pastel sage-lime dropper bulb & bottle shoulder cleanly)
    add_area_light(
        "OverheadSoftbox",
        location=(0.02, -0.07, 0.34),
        target=(0.0, 0.0, 0.085),
        energy=0.88,
        color=(1.0, 0.98, 0.93),
        size_x=0.16,
        size_y=0.12,
    )

    # 5. Front-Left Silk-Screen Fill (keeps white LASH BOSS print & pastel sage cap crisp & vibrant)
    add_area_light(
        "FrontPrintFill",
        location=(-0.12, -0.34, 0.088),
        target=(0.0, -0.015, 0.048),
        energy=0.80,
        color=(1.0, 0.97, 0.92),
        size_x=0.18,
        size_y=0.18,
    )


def setup_cinema_camera(total_frames: int) -> bpy.types.Object:
    # Focus target positioned so the 11.8cm bottle + rosemary base sits gracefully in 9:16 Reels safe zone
    focus_empty = bpy.data.objects.new("CameraFocusTarget", None)
    focus_empty.location = (0.0, -0.012, 0.058)
    bpy.context.collection.objects.link(focus_empty)

    cam_data = bpy.data.cameras.new("CinemaCam85mm")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 10.0

    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus_empty
    cam_data.dof.aperture_fstop = 2.6
    cam_data.dof.aperture_blades = 7

    cam_obj = bpy.data.objects.new("CinemaCam85mm", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = focus_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Cinematic 6-second orbit choreography (smooth, readable silk-screen print + luxury sweep)
    # Keyframe format: (frame_ratio, azimuth_deg, radius_m, height_m)
    waypoints = [
        (0.00, 32.0, 0.49, 0.048),   # Dramatic low-angle right rim-lit profile
        (0.32, 10.0, 0.42, 0.068),   # Push-in hero three-quarter angle
        (0.68, -22.0, 0.44, 0.078),  # Sweeping left orbit catching frosted glass sheen & rosemary
        (1.00, 2.0, 0.47, 0.062),    # Centered front hero settle (ready for Remotion end-card!)
    ]

    for ratio, az_deg, rad, h in waypoints:
        f = max(1, min(total_frames, int(round(ratio * (total_frames - 1))) + 1))
        az = math.radians(az_deg)
        x = rad * math.sin(az)
        y = -rad * math.cos(az)
        cam_obj.location = (x, y, h)
        cam_obj.keyframe_insert(data_path="location", frame=f)

    if cam_obj.animation_data and cam_obj.animation_data.action:
        for fc in cam_obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

    return cam_obj


# ---------------------------------------------------------------------------
# Render Configuration & Encoding
# ---------------------------------------------------------------------------

def configure_renderer(args: argparse.Namespace) -> str:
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
    scene.view_settings.exposure = -0.18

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
    scene.cycles.transparent_max_bounces = 10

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

    print("[1/5] Resolving 2K LashBoss silk-screen typography decal...")
    decal_path = resolve_decal_path(args, out_dir)
    print(f"      Using decal: {decal_path}")

    print("[2/5] Building authentic 50ml LashBoss frosted amber bottle, rosemary sprigs & wet basalt stage...")
    clear_scene()
    build_lashboss_bottle(decal_path, engine=args.engine)
    build_stage_rosemary_and_droplets(args.frames)

    print("[3/5] Configuring 5-light botanical luxury studio & 85mm f/2.6 cinema camera...")
    setup_studio_lighting(args.frames, engine=args.engine)
    setup_cinema_camera(args.frames)

    print("[4/5] Configuring renderer...")
    configure_renderer(args)

    blend_path = out_dir / "lashboss_cycles_studio.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[BLEND] Saved scene: {blend_path}")

    scene = bpy.context.scene

    if args.single_frame > 0:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        f = max(1, min(args.frames, args.single_frame))
        scene.frame_set(f)
        out_png = stills_dir / f"lashboss_f{f:04d}.png"
        scene.render.filepath = str(out_png)
        print(f"[5/5] Rendering single frame {f} ({args.width}x{args.height}, {args.samples} samples)...")
        bpy.ops.render.render(write_still=True)
        print(f"[DONE] Saved single frame: {out_png}")
        return

    if args.preview:
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        preview_frames = [1, max(1, args.frames // 3), max(1, (args.frames * 2) // 3), args.frames]
        print(f"[5/5] Rendering 4 preview stills: {preview_frames} ...")
        for f in preview_frames:
            scene.frame_set(f)
            scene.render.filepath = str(stills_dir / f"preview_f{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"[DONE] Preview stills saved to: {stills_dir}")
        return

    mp4_path = out_dir / f"lashboss_{args.engine}_3d.mp4"
    has_ext_ffmpeg = shutil.which("ffmpeg") is not None

    if has_ext_ffmpeg:
        frames_dir = out_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(frames_dir / "frame_")
        print(f"[5/5] Rendering full animation ({args.frames} frames @ {args.width}x{args.height})...")
        bpy.ops.render.render(animation=True)
        encode_mp4(frames_dir, mp4_path, args.fps)
    else:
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
