# Research & Experiment Blueprint: AI-Assisted Commercial Studio (2026)

Dokumen ini merangkum seluruh hasil riset bisnis, strategi pricing/positioning, eksperimen teknis, dan benchmark nyata di hardware lokal + Google Colab Pro (21–22 Desember 2026).

---

## 1. Inti Riset Monetisasi AI 2026

### Realita Pasar
* **Biaya membangun produk/kode sudah mendekati nol**, sehingga pasar *thin AI wrapper* B2C dan konten *full-AI massal* (*AI slop*) sudah jenuh dan didemonetisasi YouTube (*Inauthentic Content Policy*) & TikTok (*Creator Rewards*).
* **Uang terbesar ada di arbitrase kecepatan + hasil bisnis nyata (ROI):** masuk ke pekerjaan yang bisnis *sudah biasa bayar mahal karena ribet dan makan waktu*, lalu kerjakan 5–10x lebih cepat dengan kualitas terkurasi.
* Pembagian waktu solo operator yang berhasil: **~20% produksi/iterasi bareng AI, ~80% validasi, outreach, dan distribusi**.

### Peta Jalur yang Menghasilkan
| Kategori | Model Utama | Waktu ke Cash | Catatan Kunci |
| :--- | :--- | :--- | :--- |
| **Jasa Terpaket (*Productized B2B*)** | Performance Creative / Iklan E-Commerce, Automasi WA/Operasional, Proposal/RFP | **1–4 minggu** | **Pilihan #1**: margin solo 60%–80%, tidak disandera algoritma, bisa pakai taktik sample gratis. |
| **Freelance High-Ticket (Global)** | Upwork: AI Workflow/MCP, RAG, MVP cepat, Creative-as-a-Service | **2–4 minggu** | Menang tender lewat **demo/sample jadi di depan**, bukan proposal teks panjang. |
| **Aset Digital / Niche Media** | Curated Newsletter, Produk Digital (Lynk.id/Gumroad), Plugin/Ekstensi (Chrome/Shopify) | **1–6 bulan** | Pilihan terbaik kalau anti-klien. Wajib punya mesin traffic atau numpang marketplace platform. |
| **Hybrid (Jasa → SaaS)** | Jual jasa dulu ke 3–5 klien → bungkus workflow berulang jadi Micro-SaaS / Desktop App | **3–6 bulan** | Zero tebak-tebakan market; terpisah dari repo `cliper` agar bersih & bebas konflik dependency. |

---

## 2. Positioning & Realita Harga (Biar Tidak Perang Harga AI Murahan)

> **Pelajaran Penting:** Kalau cuma jualan *"Foto Produk AI + 1 Video Estetik"* ke UMKM mikro, harga akan ditawar hancur (Rp 50 rb – 200 rb) karena banyak orang sudah tahu AI.

### Cara Menang di 2026:
1. **Targetkan segmen yang tepat:** Brand yang **sudah aktif beriklan** di Meta/TikTok Ads (budget iklan Rp 5–50 jt/bln) atau brand Shopify luar negeri (US/AU/UK)—bukan UMKM mikro yang baru merintis.
2. **Jual *Performance Creative Batch* (bukan sekadar 1 video):** Manfaatkan kekuatan **Remotion** untuk render **3–5 variasi hook/headline/promo** dari 1 video master dalam hitungan menit untuk kebutuhan A/B testing iklan.
3. **Tangga Harga Realistis:**
   * **Trial / Pintu Masuk Lokal:** **Rp 350.000 – Rp 750.000** (*5 Foto Studio + 1 Video Komersial dengan 3 Variasi Hook siap Ads + Optimasi Katalog*).
   * **Flagship 3D / Campaign:** **Rp 1.500.000 – Rp 2.500.000** (*6 Foto Studio + Hybrid 3D Cycles Commercial + 3 Variasi Hook*).
   * **Retainer Bulanan (Lokal):** **Rp 2.500.000 – Rp 5.000.000 / bln** (*suplai variasi iklan & promo rutin*).
   * **Pasar Global (Shopify / Upwork):** **\$250–\$350** (Trial), **\$600–\$1.000** (Flagship 3D), **\$1.200–\$2.000/bln** (Retainer).

---

## 3. Hasil Eksperimen & Benchmark Teknis

**Hardware Uji:**
* **Laptop Lokal:** AMD Ryzen 3 7320U (4C/8T), RAM 7,3 GB, AMD Radeon Integrated (512 MB VRAM), Windows.
* **Cloud GPU:** Google Colab Pro (NVIDIA **L4** GPU).

### Perbandingan 4 Pendekatan Video yang Sudah Dites Nyata

| Pendekatan | Status | Waktu Render | Resource / Syarat | Evaluasi Visual |
| :--- | :--- | :--- | :--- | :--- |
| **V0 — Three.js Procedural 3D + Kartu UI** | *Arsip (tidak dipakai)* | ~1,5 mnt lokal | Lokal (Chrome ANGLE) | Botol WebGL terasa CG/plastik & overlay kartu terasa seperti website SaaS. |
| **Opsi 1 — AI Multi-Shot + Remotion GLSL** | **KEEP (Produksi Cepat)** | **~1 mnt 4 dtk** (10 dtk, 1080x1920, 30fps) | 100% Lokal, Rp 0 | **100% fotorealistis**, semua jenis produk, *broadcast typography* non-UI, nol glitch. |
| **Opsi 2A — Blender EEVEE Next Lokal (`bpy==4.5.18` + `uv`)** | **KEEP (3D Offline & Preview)** | **17 mnt 8 dtk** (5 dtk, 720x1280, 24fps, 24 spp — ~8,2 dtk/frame) | 100% Lokal tanpa Blender GUI, RAM puncak **96,8 MB** | 3D asli jauh di atas Three.js, mulus (`MAX_DIFF=5.67`), direct MP4 H.264 bawaan Blender. |
| **Opsi 2B — Blender 4.2 Cycles GPU (`Colab Pro L4`) + Remotion Hybrid** | **KEEP (Flagship / High-Ticket)** | **~2–4 mnt** (6 dtk 1080x1920 di L4) + ~2 mnt Remotion | Google Colab Pro (`L4` GPU) | **Kualitas TVC/Dior/Aesop:** kaca amber *Volume Absorption*, pipet refraksi asli, bokeh 7-sisi 85mm f/2.4, *AgX Punchy*, audio stereo. |

### Temuan Teknis Penting
1. **Fix Glitch Remotion + Three.js GLSL:** Preload semua tekstur sekali saat mount (`delayRender`), gunakan *single-pass dual-texture cross-dissolve* (`uTexA`/`uTexB`) dengan `gl.render()` di `useLayoutEffect`, tanpa RGB chromatic spike.
2. **Kalibrasi Blender Cycles Skala Real-World (10 cm):** Karena *Inverse-Square Law*, lampu studio pada jarak 15–30 cm memakai daya `0.5W–3.2W` dengan `visible_camera = False`; kaca amber tipis (3 mm) memakai `VolumeAbsorption` density `~185` dan `transmission_bounces = 12`.
3. **Riset Bob 3D (`Bndrwe/bob`):** Engine 3D headless ~1,1 MB + CPU path-tracer khusus AI agent (startup milidetik). Binary resmi baru untuk Linux x86_64 (di Windows butuh WSL). Menarik untuk generate mesh `.glb` cepat, tapi untuk rendering iklan mewah dengan kaca/label/lighting studio, Blender + Remotion tetap jauh lebih matang.
4. **Keputusan Arsitektur Repo:** Dipisah dari `Repository/cliper` karena `cliper` memakai Python `3.12` (fokus YouTube clipper desktop), sedangkan `bpy` memerlukan Python `3.11` (~311 MB) dan alur produknya berbeda.

---

## 4. Indeks File & Aset di Repo `adstudio`

* **Video Master Hasil Uji:**
  * `remotion/out/nusaglow-hybrid-master.mp4` — Master Hybrid (12,5 dtk, 1080x1920, 30fps + Audio Stereo).
  * `remotion/out/nusaglow-commercial-cinematic.mp4` — Master Opsi 1 (10 dtk, 1080x1920, 30fps).
  * `blender-3d/local_eevee_out/nusaglow_eevee_3d.mp4` — Master EEVEE Next 100% Lokal (5 dtk, 720x1280, 24fps).
* **Mesin Remotion:** `remotion/src/types.ts`, `remotion/src/scenes/CinematicShaderShot.tsx`, `remotion/src/ProductCommercial3D.tsx`, `remotion/render.mjs`.
* **Mesin Blender 3D:** `blender-3d/render_cycles_3d.py`, `blender-3d/nusaglow_cycles_3d.ipynb`, `blender-3d/pyproject.toml`.

---

## 5. Next Actions

1. **Tentukan 1 Niche Fokus Pertama:** Skincare/Parfum lokal, F&B Kemasan, atau Pasar Global (Shopify/Upwork).
2. **Tambah Library Template 3D & Batch Hook Remotion:** Tambah fitur render 3–5 variasi hook otomatis dari 1 config + tambah bentuk kemasan 3D lain (pouch kopi, jar cream, botol parfum kotak, kaleng).
3. **Eksekusi Outreach Pertama:** Pilih 5–10 brand aktif beriklan di Meta Ad Library / Shopee → kirim sample *Before → After* pakai alur di `docs/CLIENT_PLAYBOOK.md`.
