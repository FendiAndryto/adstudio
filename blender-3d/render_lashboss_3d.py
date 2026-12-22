"""
Photorealistic 3D LashBoss Rosemary Hair Growth Oil 50ml Commercial Renderer (Blender 4.2+ Cycles GPU & EEVEE Next).

Calibrated side-by-side against lashboss-before.png & lashboss-hero-dark.jpg:
- 50ml Boston-round velvety matte acid-etched frosted amber glass (smooth subsurface + diffused transmission, dark solid glass base)
- Exact 2K crisp white ceramic silk-screen typography (LASH BOSS / ROSEMARY / Hair Growth Oil) printed directly on frosted glass
- Signature pastel mint-pistachio matte collar (crisp flat-topped cylinder) & soft-touch silicone dropper bulb
- Textured dark wet charcoal basalt floor + subtle moody studio backdrop gradient (zero pitch-black void)
- Lush 360-degree natural 3D fresh rosemary sprig clusters tucked behind the lower sides of the bottle
- Delicate micro golden botanical bokeh particles strictly behind/beside the bottle (never crossing the cap or label)
- Pro 5-light studio rig (AgX Punchy) + smooth 6-second cinema camera orbit

Usage:
  # Fast local Cycles look-dev check:
  uv run python render_lashboss_3d.py --engine cycles --single-frame 60 --width 540 --height 960 --samples 28 --out-dir lashboss_preview_out

  # Colab Pro GPU (L4/A100) 4-still preview:
  blender --background --python render_lashboss_3d.py -- --preview --samples 96 --out-dir /content/lashboss_cycles_out

  # Colab Pro GPU (L4/A100) Full 6s 1080x1920 30fps Cycles MP4:
  blender --background --python render_lashboss_3d.py -- --full --frames 180 --samples 96 --out-dir /content/lashboss_cycles_out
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
    parser.add_argument("--preview", action="store_true", help="Render 4 keyframe preview stills")
    parser.add_argument("--single-frame", type=int, default=0, help="Render 1 specific frame for fast look-dev")
    parser.add_argument("--full", action="store_true", help="Render full animation & encode MP4")
    parser.add_argument("--engine", choices=["cycles", "eevee"], default="cycles", help="Render engine")
    parser.add_argument("--decal", default="", help="Path to 2K transparent RGBA silk-screen decal PNG")
    parser.add_argument("--ref-image", default="", help="Optional path to lashboss-before.png to auto-extract decal")
    parser.add_argument("--width", type=int, default=1080, help="Output width (default 1080)")
    parser.add_argument("--height", type=int, default=1920, help="Output height (default 1920)")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default 30)")
    parser.add_argument("--frames", type=int, default=180, help="Total frames (default 180 = 6.0s)")
    parser.add_argument("--samples", type=int, default=96, help="Render samples per pixel")
    parser.add_argument("--out-dir", default="lashboss_cycles_out", help="Output directory")
    args = parser.parse_args(script_args)
    if not args.preview and not args.full and args.single_frame <= 0:
        args.preview = True
    return args


# ---------------------------------------------------------------------------
# Silk-Screen Decal Resolution / Auto-Extraction
# ---------------------------------------------------------------------------

def extract_decal_from_reference(ref_path: Path, out_decal_path: Path) -> Path:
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
                dpx[dx, dy] = (255, 254, 252, ai)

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
# Materials Matched to Real LashBoss 50ml Bottle (lashboss-before.png & hero-dark)
# ---------------------------------------------------------------------------

def make_frosted_amber_glass_material(engine: str) -> bpy.types.Material:
    """True 100% physical acid-etched frosted amber glass (ZERO diffuse/plastic look!).
    Gets its deep cognac-amber color purely from Beer-Lambert Volume Absorption, with micro-frosted surface roughness."""
    mat = bpy.data.materials.new("LashBossTrueFrostedAmberGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")

    # Fine micro-frosted acid-etched surface grain (high frequency so it looks velvety silky, never noisy)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1400.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55

    rough_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rough_ramp.color_ramp.elements[0].position = 0.20
    rough_ramp.color_ramp.elements[0].color = (0.26, 0.26, 0.26, 1.0)
    rough_ramp.color_ramp.elements[1].position = 0.80
    rough_ramp.color_ramp.elements[1].color = (0.33, 0.33, 0.33, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.00008

    # Vertical Z tint only at very bottom solid glass rim (dark rich espresso-amber foot)
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = 0.001
    map_z.inputs["From Max"].default_value = 0.010
    map_z.inputs["To Min"].default_value = 0.0
    map_z.inputs["To Max"].default_value = 1.0
    map_z.clamp = True

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.0
    col_ramp.color_ramp.elements[0].color = (0.18, 0.06, 0.01, 1.0)   # Dark thick bottom rim
    col_ramp.color_ramp.elements[1].position = 1.0
    col_ramp.color_ramp.elements[1].color = (0.92, 0.62, 0.24, 1.0)   # Bright pure glass surface (color comes from Volume!)

    # 100% pure physical frosted glass — ZERO diffuse & ZERO subsurface so it NEVER looks like matte plastic!
    set_bsdf(bsdf, "IOR", 1.52)
    set_bsdf(bsdf, "Specular IOR Level", 0.52)
    set_bsdf(bsdf, "Transmission Weight", 0.99 if engine == "cycles" else 0.90)
    set_bsdf(bsdf, "Subsurface Weight", 0.0)
    set_bsdf(bsdf, "Coat Weight", 0.0)

    # Rich dark cognac-amber Beer-Lambert volume absorption (matches real amber glass bottle + translucent golden glow)
    vol.inputs["Color"].default_value = (0.48, 0.16, 0.006, 1.0)
    vol.inputs["Density"].default_value = 165.0

    nt.links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])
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

    set_bsdf(bsdf, "Base Color", (0.85, 0.48, 0.06, 1.0))
    set_bsdf(bsdf, "Roughness", 0.06)
    set_bsdf(bsdf, "IOR", 1.46)
    set_bsdf(bsdf, "Transmission Weight", 0.96)

    vol.inputs["Color"].default_value = (0.78, 0.36, 0.02, 1.0)
    vol.inputs["Density"].default_value = 65.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    return mat


def make_inner_pipette_material() -> bpy.types.Material:
    """Internal borosilicate pipette tube — casts an authentic soft vertical silhouette through frosted amber glass."""
    mat = bpy.data.materials.new("InnerGlassPipette")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (0.14, 0.055, 0.012, 1.0))
    set_bsdf(bsdf, "Roughness", 0.14)
    set_bsdf(bsdf, "IOR", 1.50)
    set_bsdf(bsdf, "Transmission Weight", 0.35)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_silkscreen_decal_material(decal_path: Path) -> bpy.types.Material:
    """Razor-crisp pure white ceramic silk-screen ink printed directly on the frosted amber glass."""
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

    set_bsdf(ink_bsdf, "Base Color", (1.0, 0.99, 0.97, 1.0))
    set_bsdf(ink_bsdf, "Roughness", 0.36)
    set_bsdf(ink_bsdf, "Specular IOR Level", 0.30)
    set_bsdf(ink_bsdf, "Emission Color", (1.0, 0.99, 0.97, 1.0))
    set_bsdf(ink_bsdf, "Emission Strength", 0.18)

    bump.inputs["Strength"].default_value = 0.04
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


def make_pastel_mint_cap_material(silicone: bool = False) -> bpy.types.Material:
    """Exact LashBoss cool pastel mint-pistachio matte collar & soft-touch silicone dropper bulb."""
    mat = bpy.data.materials.new("LashBossSiliconeBulb" if silicone else "LashBossPastelCollar")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    if silicone:
        # Cool soft pastel mint-pistachio matching lashboss-hero-dark.jpg & lashboss-before.png
        set_bsdf(bsdf, "Base Color", (0.56, 0.84, 0.50, 1.0))
        set_bsdf(bsdf, "Roughness", 0.44)
        set_bsdf(bsdf, "Specular IOR Level", 0.32)
        set_bsdf(bsdf, "Coat Weight", 0.05)
        set_bsdf(bsdf, "Subsurface Weight", 0.26)
        set_bsdf(bsdf, "Subsurface Scale", 0.005)
    else:
        # Crisp satin-matte molded pastel mint collar
        set_bsdf(bsdf, "Base Color", (0.48, 0.77, 0.43, 1.0))
        set_bsdf(bsdf, "Roughness", 0.34)
        set_bsdf(bsdf, "Specular IOR Level", 0.36)
        set_bsdf(bsdf, "Coat Weight", 0.06)
    return mat


def make_wet_slate_stage_material() -> bpy.types.Material:
    """Crisp textured dark volcanic slate rock with realistic wet water-sheen around bottle base (like lashboss-hero-dark.jpg)."""
    mat = bpy.data.materials.new("WetCharcoalSlate")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    # Fine micro-grain slate rock + broad stone cleavage planes
    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 260.0
    noise_micro.inputs["Detail"].default_value = 14.0
    noise_micro.inputs["Roughness"].default_value = 0.78

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 28.0
    noise_macro.inputs["Detail"].default_value = 8.0
    noise_macro.inputs["Roughness"].default_value = 0.65

    mix_height = nt.nodes.new("ShaderNodeMix")
    mix_height.data_type = "FLOAT"
    mix_height.inputs["Factor"].default_value = 0.45

    noise_puddle = nt.nodes.new("ShaderNodeTexNoise")
    noise_puddle.inputs["Scale"].default_value = 16.0
    noise_puddle.inputs["Detail"].default_value = 5.0

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.28
    ramp_col.color_ramp.elements[0].color = (0.011, 0.012, 0.013, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.78
    ramp_col.color_ramp.elements[1].color = (0.048, 0.047, 0.046, 1.0)

    ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rough.color_ramp.elements[0].position = 0.38
    ramp_rough.color_ramp.elements[0].color = (0.07, 0.07, 0.07, 1.0)   # Glossy wet water patch
    ramp_rough.color_ramp.elements[1].position = 0.58
    ramp_rough.color_ramp.elements[1].color = (0.64, 0.64, 0.64, 1.0)   # Rough dry slate rock

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.68
    bump.inputs["Distance"].default_value = 0.0022

    set_bsdf(bsdf, "Specular IOR Level", 0.44)
    set_bsdf(bsdf, "Coat Weight", 0.24)
    set_bsdf(bsdf, "Coat Roughness", 0.08)

    nt.links.new(tex_coord.outputs["Object"], noise_micro.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise_puddle.inputs["Vector"])
    nt.links.new(noise_micro.outputs["Fac"], mix_height.inputs["A"])
    nt.links.new(noise_macro.outputs["Fac"], mix_height.inputs["B"])
    nt.links.new(mix_height.outputs["Result"], ramp_col.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise_puddle.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(mix_height.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_studio_backdrop_material() -> bpy.types.Material:
    """Warm dark charcoal plaster backdrop with subtle natural texture & soft center halo (not flat black void)."""
    mat = bpy.data.materials.new("WarmCharcoalBackdrop")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.015, 0.013, 0.011, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.036, 0.031, 0.025, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002

    set_bsdf(bsdf, "Roughness", 0.94)
    set_bsdf(bsdf, "Specular IOR Level", 0.12)

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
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
    ramp.color_ramp.elements[0].color = (0.018, 0.056, 0.013, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.055, 0.145, 0.032, 1.0)

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, "Roughness", 0.28)
    set_bsdf(bsdf, "Coat Weight", 0.35)
    set_bsdf(bsdf, "Coat Roughness", 0.14)
    set_bsdf(bsdf, "Subsurface Weight", 0.18)
    set_bsdf(bsdf, "Subsurface Scale", 0.0025)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rosemary_stem_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("RosemaryWoodyStem")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (0.08, 0.06, 0.028, 1.0))
    set_bsdf(bsdf, "Roughness", 0.48)
    return mat


def make_sparkle_dust_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("BotanicalGoldDust")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (1.0, 0.72, 0.24, 1.0))
    set_bsdf(bsdf, "Roughness", 0.2)
    set_bsdf(bsdf, "Emission Color", (1.0, 0.68, 0.22, 1.0))
    set_bsdf(bsdf, "Emission Strength", 2.2)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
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
    mat_collar = make_pastel_mint_cap_material(silicone=False)
    mat_bulb = make_pastel_mint_cap_material(silicone=True)

    # 1. Sturdy 50ml Boston-round frosted amber glass bottle (r = 0.0196m = 3.92cm diameter)
    bottle_profile = [
        (0.0008, 0.0008),
        (0.0145, 0.0028),
        (0.0176, 0.0000),
        (0.0186, 0.0012),
        (0.0193, 0.0038),
        (0.0196, 0.0070),
        (0.0196, 0.0642),  # Sturdy cylindrical 50ml body matching reference proportions
        (0.0193, 0.0680),
        (0.0176, 0.0720),  # Full smooth Boston-round shoulder
        (0.0144, 0.0752),
        (0.0108, 0.0772),
        (0.0095, 0.0785),  # Visible glass neck below pastel mint collar
        (0.0095, 0.0826),
        (0.0101, 0.0836),
        (0.0096, 0.0852),
        (0.0072, 0.0852),  # Inner glass wall
        (0.0072, 0.0775),
        (0.0165, 0.0655),
        (0.0165, 0.0085),
        (0.0008, 0.0085),
    ]
    bottle = create_lathe_object("LashBossFrostedGlass", bottle_profile, segments=96, subsurf_levels=1)
    bottle.data.materials.append(mat_glass)
    bottle.parent = root

    # 2. Inner golden rosemary oil core (filled high into shoulder so no distracting mid-body line)
    oil_profile = [
        (0.0008, 0.0090),
        (0.0161, 0.0090),
        (0.0161, 0.0645),
        (0.0144, 0.0682),
        (0.0008, 0.0680),
    ]
    oil = create_lathe_object("GoldenRosemaryOilCore", oil_profile, segments=72, subsurf_levels=1)
    oil.data.materials.append(mat_oil)
    oil.parent = root

    # 3. Subtle internal glass pipette silhouette (just like the faint inner tube in lashboss-hero-dark.jpg)
    pipette_profile = [
        (0.0008, 0.0140),
        (0.0016, 0.0160),
        (0.0028, 0.0245),
        (0.0030, 0.0840),
        (0.0018, 0.0840),
        (0.0018, 0.0250),
        (0.0008, 0.0155),
    ]
    pipette = create_lathe_object("InnerGlassPipette", pipette_profile, segments=40, subsurf_levels=1)
    pipette.data.materials.append(mat_pipette)
    pipette.parent = root

    # 4. Crisp White Ceramic Silk-Screen Typography Decal (flush on r = 0.01972m, 126 deg arc)
    seg = 96
    arc = math.radians(126.0)
    r_decal = 0.01972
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

    # 5. Crisp Flat-Topped Pastel Mint Cylindrical Collar (sharp authentic molded top & bottom rim)
    collar_profile = [
        (0.0094, 0.0832),
        (0.0110, 0.0832),
        (0.0113, 0.0836),
        (0.0113, 0.0842),
        (0.0113, 0.0978),
        (0.0112, 0.0985),
        (0.0108, 0.0989),
        (0.0102, 0.0990),
        (0.0068, 0.0990),
    ]
    collar = create_lathe_object("LashBossPastelCollar", collar_profile, segments=96, subsurf_levels=1)
    collar.data.materials.append(mat_collar)
    collar.parent = root

    # 6. Matching Pastel Mint Soft-Touch Silicone Dropper Bulb (sleek tapered profile)
    bulb_profile = [
        (0.0070, 0.0989),
        (0.0072, 0.0998),
        (0.0062, 0.1012),
        (0.0058, 0.1038),
        (0.0056, 0.1116),
        (0.0051, 0.1148),
        (0.0038, 0.1170),
        (0.0018, 0.1181),
        (0.0001, 0.1184),
    ]
    bulb = create_lathe_object("LashBossSiliconeBulb", bulb_profile, segments=72, subsurf_levels=1)
    bulb.data.materials.append(mat_bulb)
    bulb.parent = root

    return root


def build_natural_rosemary_sprig(
    name: str,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float],
    length: float,
    needle_mat: bpy.types.Material,
    stem_mat: bpy.types.Material,
    seed: int = 1,
) -> bpy.types.Object:
    """Lush 360-degree botanical rosemary sprig with long organic curved needles (never comb-like)."""
    root = bpy.data.objects.new(name, None)
    root.location = location
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rotation_deg), "XYZ")
    bpy.context.collection.objects.link(root)

    stem_mesh = bpy.data.meshes.new(f"{name}_StemMesh")
    bm = bmesh.new()
    segs = 8
    steps = 16
    rings = []
    for i in range(steps + 1):
        t = i / steps
        x = t * length
        y = 0.0035 * math.sin(t * math.pi * 1.1 + seed)
        z = 0.0045 * (t ** 1.4)
        r = 0.0011 * (1.0 - 0.55 * t)
        ring = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            ring.append(bm.verts.new((x, y + r * math.cos(ang), z + r * math.sin(ang))))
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
    nodes_count = 18
    for ni in range(nodes_count):
        t = 0.08 + 0.90 * (ni / max(1, nodes_count - 1))
        base_x = t * length
        base_y = 0.0035 * math.sin(t * math.pi * 1.1 + seed)
        base_z = 0.0045 * (t ** 1.4)
        n_len = (0.021 - 0.008 * t) * (0.85 + 0.30 * (((ni + seed) * 7) % 5) / 4.0)

        # Full 3D radiating whorls (4 needles per node rotating in 360 deg around the woody stem!)
        for k_idx in range(4):
            roll = math.radians(k_idx * 90.0 + ni * 37.0 + seed * 29.0)
            spread = math.radians(42.0 + (((ni * 11 + k_idx * 17) % 19) - 9.0))
            dir_v = Vector((
                math.cos(spread),
                math.sin(spread) * math.cos(roll),
                math.sin(spread) * math.sin(roll) * 0.85 + 0.22,
            )).normalized()
            side_v = Vector((-dir_v.y, dir_v.x, 0.0))
            if side_v.length < 1e-4:
                side_v = Vector((0.0, 1.0, 0.0))
            side_v.normalize()
            up_v = dir_v.cross(side_v).normalized()

            n_rings = []
            for k in range(5):
                u = k / 4.0
                p_center = (
                    Vector((base_x, base_y, base_z))
                    + dir_v * (u * n_len)
                    + up_v * (0.0024 * math.sin(u * math.pi))
                )
                w = 0.00125 * math.sin(max(0.14, u) * math.pi * 0.88)
                h = 0.00058 * math.sin(max(0.14, u) * math.pi * 0.88)
                if k == 4:
                    n_rings.append([nbm.verts.new(p_center)])
                else:
                    n_rings.append([
                        nbm.verts.new(p_center + side_v * w),
                        nbm.verts.new(p_center + up_v * h),
                        nbm.verts.new(p_center - side_v * w),
                        nbm.verts.new(p_center - up_v * h * 0.72),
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


def build_stage_rosemary_and_dust(total_frames: int) -> None:
    # 1. Textured dark wet volcanic slate stage
    bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, 0.0))
    floor = bpy.context.active_object
    floor.name = "WetCharcoalSlateFloor"
    floor.data.materials.append(make_wet_slate_stage_material())

    # 2. Warm dark charcoal textured studio backdrop (separates dark frosted glass cleanly)
    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0, 0.34, 0.25), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.name = "WarmCharcoalBackdrop"
    wall.data.materials.append(make_studio_backdrop_material())

    # 3. Natural bushy 3D rosemary clusters tucked behind the lower left & right sides (matching lashboss-hero-dark.jpg!)
    mat_needle = make_rosemary_needle_material()
    mat_stem = make_rosemary_stem_material()

    # Left botanical cluster fanning gracefully behind & outward left
    build_natural_rosemary_sprig(
        "Rosemary_LeftMain",
        location=(-0.012, 0.022, 0.008),
        rotation_deg=(6.0, -14.0, 172.0),
        length=0.072,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
        seed=1,
    )
    build_natural_rosemary_sprig(
        "Rosemary_LeftUpper",
        location=(-0.010, 0.028, 0.012),
        rotation_deg=(12.0, -28.0, 154.0),
        length=0.056,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
        seed=2,
    )

    # Right botanical cluster fanning behind & upward right
    build_natural_rosemary_sprig(
        "Rosemary_RightMain",
        location=(0.012, 0.020, 0.008),
        rotation_deg=(-6.0, -14.0, 10.0),
        length=0.074,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
        seed=3,
    )
    build_natural_rosemary_sprig(
        "Rosemary_RightUpper",
        location=(0.010, 0.028, 0.014),
        rotation_deg=(-10.0, -32.0, 26.0),
        length=0.058,
        needle_mat=mat_needle,
        stem_mat=mat_stem,
        seed=4,
    )

    # 4. Ultra-delicate golden botanical micro-sparkles STRICTLY in background/sides (never crossing bottle/cap!)
    mat_dust = make_sparkle_dust_material()
    dust_specs = [
        # (x, y, z, radius, drift_z) — whisper-fine fairy dust specks strictly behind/beside bottle!
        (-0.042, 0.055, 0.068, 0.00022, 0.006),
        (-0.055, 0.072, 0.092, 0.00026, -0.005),
        (-0.036, 0.064, 0.046, 0.00020, 0.005),
        (-0.062, 0.085, 0.078, 0.00024, 0.007),
        (-0.046, 0.095, 0.112, 0.00020, -0.004),
        (0.040, 0.058, 0.074, 0.00022, 0.006),
        (0.054, 0.070, 0.098, 0.00026, -0.005),
        (0.038, 0.066, 0.050, 0.00018, 0.005),
        (0.060, 0.088, 0.064, 0.00024, 0.006),
        (0.048, 0.096, 0.116, 0.00020, -0.004),
        (-0.034, 0.080, 0.104, 0.00018, 0.005),
        (0.034, 0.082, 0.086, 0.00018, -0.005),
    ]

    for idx, (x, y, z, rad, dz) in enumerate(dust_specs):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=rad, location=(x, y, z))
        dot = bpy.context.active_object
        dot.name = f"BotanicalDust_{idx:02d}"
        for p in dot.data.polygons:
            p.use_smooth = True
        dot.data.materials.append(mat_dust)

        dot.location = (x, y, z)
        dot.keyframe_insert(data_path="location", frame=1)
        dot.location = (x + 0.003 * math.sin(idx), y, z + dz)
        dot.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
        dot.location = (x, y, z + dz * 0.4)
        dot.keyframe_insert(data_path="location", frame=total_frames)


# ---------------------------------------------------------------------------
# Pro Studio Lighting Matched to lashboss-hero-dark.jpg + 85mm Cinema Camera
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
    bg.inputs["Color"].default_value = (0.014, 0.012, 0.010, 1.0)
    bg.inputs["Strength"].default_value = 0.14

    target = (0.0, 0.0, 0.056)

    # 1. Left tall frosted-glass studio strip-box (creates silky vertical shoulder highlight like lashboss-hero-dark.jpg!)
    add_area_light(
        "KeySoftbox_Left",
        location=(-0.22, -0.15, 0.125),
        target=target,
        energy=1.50 if engine == "eevee" else 1.75,
        color=(1.0, 0.97, 0.93),
        size_x=0.065,
        size_y=0.24,
    )

    # 2. Right warm amber side-back light (makes the RIGHT edge & inner amber glass glow warmly + reveals inner pipette silhouette!)
    right_rim = add_area_light(
        "AmberRim_Right",
        location=(0.15, 0.13, 0.065),
        target=(0.0, 0.0, 0.045),
        energy=2.6 if engine == "eevee" else 4.8,
        color=(1.0, 0.72, 0.24),
        size_x=0.09,
        size_y=0.16,
    )
    right_rim.visible_glossy = False
    right_rim.keyframe_insert(data_path="location", frame=1)
    right_rim.location = (0.18, 0.09, 0.082)
    right_rim.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
    right_rim.location = (0.15, 0.14, 0.065)
    right_rim.keyframe_insert(data_path="location", frame=total_frames)

    # 3. Soft Overhead Cap Key (cleanly sculpts pastel mint silicone dropper & bottle shoulder)
    add_area_light(
        "OverheadCapKey",
        location=(-0.03, -0.09, 0.30),
        target=(0.0, 0.0, 0.095),
        energy=0.95,
        color=(1.0, 0.98, 0.95),
        size_x=0.18,
        size_y=0.14,
    )

    # 4. Gentle Front Print & Rosemary Fill (keeps LASH BOSS text + green rosemary + wet slate crisp)
    add_area_light(
        "FrontFill",
        location=(-0.06, -0.34, 0.088),
        target=(0.0, -0.015, 0.040),
        energy=0.68,
        color=(1.0, 0.97, 0.93),
        size_x=0.22,
        size_y=0.18,
    )

    # 5. Subtle Warm Backdrop Halo Light (illuminates textured dark charcoal wall behind bottle, zero direct glare)
    bg_halo = add_area_light(
        "BackdropHalo",
        location=(0.0, 0.14, 0.11),
        target=(0.0, 0.34, 0.09),
        energy=0.95,
        color=(1.0, 0.84, 0.58),
        size_x=0.16,
        size_y=0.16,
    )
    bg_halo.visible_glossy = False
    bg_halo.visible_transmission = False


def setup_cinema_camera(total_frames: int) -> bpy.types.Object:
    focus_empty = bpy.data.objects.new("CameraFocusTarget", None)
    focus_empty.location = (0.0, -0.014, 0.058)
    bpy.context.collection.objects.link(focus_empty)

    cam_data = bpy.data.cameras.new("CinemaCam85mm")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 10.0

    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus_empty
    cam_data.dof.aperture_fstop = 3.8
    cam_data.dof.aperture_blades = 7

    cam_obj = bpy.data.objects.new("CinemaCam85mm", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = focus_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Cinematic 6-second orbit choreography (front-focused hero sweep so typography stays crisp & readable)
    waypoints = [
        (0.00, 26.0, 0.49, 0.052),   # Right three-quarter dramatic reveal
        (0.34, 8.0, 0.43, 0.064),    # Smooth push-in hero angle
        (0.68, -20.0, 0.45, 0.072),  # Luxury sweep to left side catching frosted amber & rosemary
        (1.00, 1.5, 0.47, 0.060),    # Centered hero settle (ready for Remotion end-card!)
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
    scene.view_settings.exposure = -0.10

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
    scene.cycles.adaptive_threshold = 0.018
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

    print("[2/5] Building authentic 50ml LashBoss matte-frosted bottle, bushy rosemary & wet slate stage...")
    clear_scene()
    build_lashboss_bottle(decal_path, engine=args.engine)
    build_stage_rosemary_and_dust(args.frames)

    print("[3/5] Configuring editorial studio lighting & 85mm f/2.8 cinema camera...")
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
