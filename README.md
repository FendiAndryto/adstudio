# AdStudio

Programmatic commercial product visuals, 3D studio rendering, and multi-hook short-form performance ads (**Product Creative Pack**) combining:

1. **Remotion + Custom GLSL Optical Camera** (`remotion/`) — Photorealistic multi-shot commercials, 2.5D parallax, silky cross-dissolves, broadcast editorial typography, TikTok/Meta Reels safe-zone layouts, live macro video compositing, and 1-command multi-hook batch rendering.
2. **Blender Headless 3D (`bpy` + Google Colab GPU)** (`blender-3d/`) — Physically based Cycles ray-tracing (Colab Pro L4/A100) and offline local EEVEE Next rendering (Python 3.11 via `uv`, zero Blender GUI required).
3. **Portable Client Showcase & Pitch Kit** (`showcase/`) — Self-contained interactive HTML showcase pages (Before/After drag slider, Safe-Zone UI simulator, 3-variant video players, studio gallery lightbox, marketplace copy optimization, and pricing tiers).
4. **Business Research & Client Playbook** (`docs/`) — Market findings, pricing benchmarks, sample-first outreach workflow, and hardware benchmarks.

## Directory Layout

```text
adstudio/
├── docs/
│   ├── RESEARCH_BLUEPRINT.md        # Market research, pricing strategy & render benchmarks
│   ├── CLIENT_PLAYBOOK.md           # Sample-first outreach playbook & DM scripts
│   └── assets/                      # Official references & generated studio assets
├── showcase/
│   └── lashboss/                    # Complete portable Product Creative Pack showcase
│       ├── index.html               # Interactive mobile-first showcase page
│       ├── PITCH_KIT.md             # Ready-to-send IG DM, WA & follow-up scripts
│       └── assets/                  # 3x 14.4s MP4 ads, 5 studio/catalog visuals & Before/After
├── remotion/                        # Remotion 4 + Three.js GLSL optical video engine
│   ├── src/
│   │   ├── campaigns/lashboss.ts    # Campaign variants, catalog & Before/After specs
│   │   ├── scenes/CinematicShaderShot.tsx
│   │   ├── ProductCommercial3D.tsx  # Reels-safe multi-pacing 9:16 commercial engine
│   │   ├── CatalogSlide.tsx         # 4:5 Shopee / Meta Feed editorial catalog still
│   │   └── BeforeAfterCard.tsx      # 1600x960 Before -> After proof card
│   ├── public/                      # Shot assets, live macro video & ambient audio
│   ├── out/                         # Rendered MP4 masters & QA stills (gitignored)
│   └── render.mjs                   # Batch renderer (NusaGlow 3D Hybrid & LashBoss Pack)
└── blender-3d/                      # Headless Blender Cycles / EEVEE Next 3D studio
    ├── render_cycles_3d.py          # 3D amber dropper bottle Cycles/EEVEE CLI renderer
    ├── render_macro_drop.py         # 3D macro oil droplet & ripple experiment
    ├── nusaglow_cycles_3d.ipynb     # 1-click Google Colab Pro L4/A100 GPU notebook
    └── pyproject.toml               # Isolated Python 3.11 + bpy 4.5 + Pillow (uv)
```

## Quick Commands

### 1. Remotion Video & Batch Engine (`remotion/`)
```powershell
cd remotion
npm run studio                # Live timeline preview in browser
npm run typecheck             # Strict TypeScript check
npm run render:lashboss       # Render full LashBoss Pack (3x 14.4s MP4 + 4:5 catalog + Before/After)
npm run render:lashboss:stills# Fast QA stills + catalog cards only
npm run render                # Render NusaGlow Cycles 3D Hybrid Master
```

### 2. Local Headless Blender 3D (`blender-3d/`)
```powershell
cd blender-3d

# Fast local 1-frame Cycles preview (~20-72s on CPU)
uv run python render_cycles_3d.py --single-frame 90 --width 720 --height 1280 --samples 48 --out-dir local_out

# Offline local EEVEE Next 3D MP4 (direct H.264, no external ffmpeg needed)
uv run python render_cycles_3d.py --engine eevee --full --width 720 --height 1280 --fps 24 --frames 120 --samples 24 --out-dir local_eevee_out
```

### 3. Fast Cloud GPU Cycles 3D (`Google Colab Pro`)
Upload `blender-3d/nusaglow_cycles_3d.ipynb` and `blender-3d/render_cycles_3d.py` to Google Colab with an **L4** or **A100** GPU runtime, run `--preview` first (~20s), then `--full` (~2–4 min for 180 frames `1080x1920`).
