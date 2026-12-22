# AdStudio — Project Context for AI Agents

Read `docs/RESEARCH_BLUEPRINT.md` and `docs/CLIENT_PLAYBOOK.md` first when resuming business strategy, client outreach, or video pipeline work.

## Key Context & Decisions
- **Origin:** Split from `C:\Users\pendi\Repository\cliper` (which uses Python 3.12 for YouTube clipping) to keep `bpy` (Python 3.11) and commercial ad production cleanly isolated.
- **User Hardware:** Windows laptop (AMD Ryzen 3 7320U, 4C/8T, 7.3 GB RAM, AMD Radeon integrated 512 MB VRAM — CPU-only for Cycles) + **2 Google Colab Pro accounts (NVIDIA L4 / A100 GPU)**.
- **Validated Video Pipelines:**
  1. **Option 1 (`remotion/`):** AI photorealistic multi-shot + custom GLSL optical camera (2.5D parallax, cross-dissolves, 35mm grain, zero RGB glitch) + broadcast editorial typography. Renders ~1 min locally.
  2. **Option 2A (`blender-3d/` local):** Headless `bpy 4.5.18` via `uv` (Python 3.11) with `--engine eevee` (~8.2s/frame, ~97 MB RAM, direct Blender H.264 MP4).
  3. **Option 2B (`blender-3d/` Colab):** Blender 4.2 Cycles GPU on Colab Pro L4 (`nusaglow_cycles_3d.ipynb`, ~2–4 min for 6s 1080x1920) composited into Remotion Hybrid Master (`remotion/out/nusaglow-hybrid-master.mp4`).
- **Visual Rules:** NEVER use procedural Three.js WebGL bottles or SaaS/website UI cards/pill buttons in commercial video overlays; always use photorealistic shots or ray-traced Cycles/EEVEE + clean broadcast/editorial typography.
- **Current Open Decision:** Choosing between (A) testing Performance Creative / Trial Ads batches (Rp 350k–750k lokal or \$250–\$350 global) with real target brands, or (B) shifting focus toward building a productized software/technical tool moat.
