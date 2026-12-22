import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { bundle } from '@remotion/bundler'
import { renderMedia, renderStill, selectComposition } from '@remotion/renderer'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

function findLocalBrowser() {
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  ]
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) return candidate
  }
  return undefined
}

const LASHBOSS_SHOTS = {
  heroSunlit: 'lashboss-hero-sunlit.jpg',
  macroDrop: 'lashboss-macro-oil.jpg',
  macroVideo: 'lashboss-macro-oil.mp4',
  macroVideoMuted: true,
  lifestyleHand: 'lashboss-lifestyle.jpg',
  heroDark: 'lashboss-hero-dark.jpg',
  ambientAudio: 'luxury-ambient-15s.wav',
}

const LASHBOSS_PALETTE = {
  backgroundDark: '#0D0B08',
  accentPrimary: '#C6E09C',
  accentSecondary: '#E7B974',
  lightText: '#FAF6EE',
  darkText: '#1A1611',
  darkAccent: '#5C6F3D',
}

const LASHBOSS_BASE = {
  brandName: 'LASHBOSS',
  productLine: 'Rosemary Hair Growth Oil',
  productSubtitle: '3-in-1 Pre-Shampoo Hair Oil',
  volumeLabel: '50ML',
  accentGold: '#E7B974',
  finaleMode: 'photo-4shot',
  layoutMode: 'reels-safe',
  pacing: 'ad-14s',
  palette: LASHBOSS_PALETTE,
  shots: LASHBOSS_SHOTS,
}

const LASHBOSS_BATCH = [
  {
    slug: 'lashboss-hook-a-pain',
    config: {
      ...LASHBOSS_BASE,
      shot1Eyebrow: 'RAMBUT RONTOK TIAP KERAMAS?',
      shot1Headline: ['RAWAT DARI', 'AKARNYA.'],
      shot2Stat: '3-IN-1',
      shot2Label: 'ROSEMARY + 3% BIOTIN',
      shot2Sub: 'AKAR KUAT  •  SCALP-FRIENDLY',
      shot3Tag: 'PRE-SHAMPOO RITUAL 1–3 JAM',
      shot3Headline: ['LEBIH KUAT,', 'TIDAK RONTOK.'],
      endQuote: 'Akar Kuat, Rambut Lebih Lebat.',
      endTagline: 'ROSEMARY HAIR GROWTH OIL  •  50ML  •  BPOM & HALAL',
      endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP   |   SOCIOLLA',
    },
  },
  {
    slug: 'lashboss-hook-b-edukasi',
    config: {
      ...LASHBOSS_BASE,
      shot1Eyebrow: 'STUDI KLINIS ROSEMARY OIL',
      shot1Headline: ['SETARA 2.5%', 'MINOXIDIL.'],
      shot2Stat: '3%',
      shot2Label: 'ENCAPSULATED BIOTIN',
      shot2Sub: 'LIPOSOME DELIVERY  •  NUTRISI FOLIKEL',
      shot3Tag: 'RICE BRAN  •  ARGAN  •  JOJOBA',
      shot3Headline: ['BERKILAU,', 'BEBAS KETOMBE.'],
      endQuote: 'Formula Alami, Terbukti Ilmiah.',
      endTagline: 'ROSEMARY HAIR GROWTH OIL  •  BPOM NA18231001568',
      endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP   |   SOCIOLLA',
    },
  },
  {
    slug: 'lashboss-hook-c-authority',
    config: {
      ...LASHBOSS_BASE,
      shot1Eyebrow: 'RATING 4.7 ★ DI SOCIOLLA',
      shot1Headline: ['RITUAL RAMBUT', 'LEBIH TEBAL.'],
      shot2Stat: '4X',
      shot2Label: 'BOTANICAL ACTIVES',
      shot2Sub: 'ROSEMARY  •  BIOTIN  •  ARGAN  •  JOJOBA',
      shot3Tag: 'HALAL MUI  •  BPOM RESMI',
      shot3Headline: ['AKAR KUAT,', 'UJUNG HALUS.'],
      endQuote: 'Rosemary Ritual, Upgraded.',
      endTagline: '3-IN-1 HAIR GROWTH OIL  •  50ML',
      endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP   |   SOCIOLLA',
    },
  },
]

async function renderLashbossCampaign({ serveUrl, browserExecutable, glMode, stillsOnly }) {
  const outDir = path.join(__dirname, 'out', 'lashboss')
  const stillsDir = path.join(outDir, 'stills')
  fs.mkdirSync(stillsDir, { recursive: true })

  const browserOpts = {
    ...(browserExecutable ? { browserExecutable } : {}),
    chromiumOptions: {
      headless: true,
      gl: glMode,
    },
  }

  // 1. Render 4:5 Shopee / Meta Feed Catalog Slide
  const catalogComp = await selectComposition({
    serveUrl,
    id: 'CatalogSlide4x5',
    ...browserOpts,
  })
  const catalogPath = path.join(outDir, 'lashboss-catalog-4x5.png')
  await renderStill({
    composition: catalogComp,
    serveUrl,
    frame: 0,
    output: catalogPath,
    imageFormat: 'png',
    ...browserOpts,
  })
  console.log(`Saved 4:5 catalog slide: ${catalogPath}`)

  // 2. Render Before -> After Outreach Proof Card
  const beforeAfterComp = await selectComposition({
    serveUrl,
    id: 'BeforeAfterCard',
    ...browserOpts,
  })
  const beforeAfterPath = path.join(outDir, 'lashboss-before-after.png')
  await renderStill({
    composition: beforeAfterComp,
    serveUrl,
    frame: 0,
    output: beforeAfterPath,
    imageFormat: 'png',
    ...browserOpts,
  })
  console.log(`Saved Before/After card: ${beforeAfterPath}`)

  // 3. Render QA stills & MP4s for all 3 Performance Ad Hook Variants
  const qaFrames = [40, 152, 270, 385]
  for (const variant of LASHBOSS_BATCH) {
    const inputProps = { config: variant.config }
    const comp = await selectComposition({
      serveUrl,
      id: 'PerformanceAd9x16',
      inputProps,
      ...browserOpts,
    })

    // Save Shot 1 hook still for every variant + full 4-cut QA stills for Variant A
    if (!variant.skipStills) {
      const framesToRender = variant.slug === 'lashboss-hook-a-pain' ? qaFrames : [40, 385]
      for (const frame of framesToRender) {
        const stillPath = path.join(stillsDir, `${variant.slug}_f${String(frame).padStart(3, '0')}.png`)
        await renderStill({
          composition: comp,
          serveUrl,
          frame,
          inputProps,
          output: stillPath,
          imageFormat: 'png',
          ...browserOpts,
        })
        console.log(`Saved QA still: ${stillPath}`)
      }
    }

    if (stillsOnly) continue

    const outputVideo = path.join(outDir, `${variant.slug}.mp4`)
    console.log(`Rendering ${variant.slug}.mp4 (${comp.durationInFrames} frames @ ${comp.fps}fps)...`)
    let lastPct = -1
    await renderMedia({
      composition: comp,
      serveUrl,
      inputProps,
      codec: 'h264',
      x264Preset: 'veryfast',
      crf: 18,
      pixelFormat: 'yuv420p',
      colorSpace: 'bt709',
      imageFormat: 'jpeg',
      jpegQuality: 92,
      muted: false,
      overwrite: true,
      concurrency: 2,
      outputLocation: outputVideo,
      ...browserOpts,
      onProgress: ({ progress, renderedFrames }) => {
        const pct = Math.round(progress * 100)
        if (pct === 100 || pct >= lastPct + 20) {
          lastPct = pct
          console.log(`  [${variant.slug}] ${pct}% (${renderedFrames}/${comp.durationInFrames})`)
        }
      },
    })
    console.log(`DONE: ${outputVideo}`)
  }
}

async function renderLashbossFlagshipCinema({ serveUrl, browserExecutable, glMode, stillsOnly }) {
  const required = ['lashboss-veo-sunlit.mp4', 'lashboss-macro-oil.mp4', 'lashboss-veo-lifestyle.mp4', 'lashboss-veo-dark.mp4']
  for (const fname of required) {
    const full = path.join(__dirname, 'public', fname)
    if (!fs.existsSync(full)) {
      throw new Error(`Missing required live video clip: ${full}`)
    }
  }

  const outDir = path.join(__dirname, 'out', 'lashboss')
  const stillsDir = path.join(outDir, 'stills')
  fs.mkdirSync(stillsDir, { recursive: true })

  const browserOpts = {
    ...(browserExecutable ? { browserExecutable } : {}),
    chromiumOptions: {
      headless: true,
      gl: glMode,
    },
  }

  const inputProps = {
    config: {
      ...LASHBOSS_BASE,
      finaleMode: 'photo-4shot',
      layoutMode: 'reels-safe',
      pacing: 'ad-14s',
      shots: {
        ...LASHBOSS_SHOTS,
        heroSunlitVideo: 'lashboss-veo-sunlit.mp4',
        lifestyleVideo: 'lashboss-veo-lifestyle.mp4',
        heroDarkVideo: 'lashboss-veo-dark.mp4',
        heroDarkStartFrom: 24,
      },
      shot1Eyebrow: 'FLAGSHIP CINEMA • FULL MOTION',
      shot1Headline: ['ROSEMARY', 'RITUAL.'],
      shot2Stat: '3%',
      shot2Label: 'ENCAPSULATED BIOTIN',
      shot2Sub: 'ROSEMARY OIL  •  ARGAN  •  JOJOBA',
      shot3Tag: 'PRE-SHAMPOO HAIR OIL  •  50ML',
      shot3Headline: ['AKAR KUAT,', 'LEBIH LEBAT.'],
      endQuote: 'Botanical Luxury, In Motion.',
      endTagline: 'ROSEMARY HAIR GROWTH OIL  •  50ML  •  BPOM & HALAL',
      endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP   |   SOCIOLLA',
    },
  }

  const comp = await selectComposition({
    serveUrl,
    id: 'PerformanceAd9x16',
    inputProps,
    ...browserOpts,
  })

  for (const frame of [40, 152, 270, 388]) {
    const stillPath = path.join(stillsDir, `lashboss-flagship-cinema_f${String(frame).padStart(3, '0')}.png`)
    await renderStill({
      composition: comp,
      serveUrl,
      frame,
      inputProps,
      output: stillPath,
      imageFormat: 'png',
      ...browserOpts,
    })
    console.log(`Saved Flagship Cinema still: ${stillPath}`)
  }

  if (stillsOnly) return

  const outputVideo = path.join(outDir, 'lashboss-flagship-cinema.mp4')
  console.log(`Rendering lashboss-flagship-cinema.mp4 (${comp.durationInFrames} frames @ ${comp.fps}fps)...`)
  let lastPct = -1
  await renderMedia({
    composition: comp,
    serveUrl,
    inputProps,
    codec: 'h264',
    x264Preset: 'veryfast',
    crf: 18,
    pixelFormat: 'yuv420p',
    colorSpace: 'bt709',
    imageFormat: 'jpeg',
    jpegQuality: 92,
    muted: false,
    overwrite: true,
    concurrency: 2,
    outputLocation: outputVideo,
    ...browserOpts,
    onProgress: ({ progress, renderedFrames }) => {
      const pct = Math.round(progress * 100)
      if (pct === 100 || pct >= lastPct + 20) {
        lastPct = pct
        console.log(`  [lashboss-flagship-cinema] ${pct}% (${renderedFrames}/${comp.durationInFrames})`)
      }
    },
  })
  console.log(`DONE: ${outputVideo}`)
}

async function renderLashbossFlagship3D({ serveUrl, browserExecutable, glMode, stillsOnly }) {
  const cyclesFile = path.join(__dirname, 'public', 'lashboss-cycles-3d.mp4')
  if (!fs.existsSync(cyclesFile)) {
    throw new Error(
      `Missing ${cyclesFile}. Render lashboss_cycles_3d.mp4 in Colab (or local EEVEE) and copy it to remotion/public/lashboss-cycles-3d.mp4 first.`,
    )
  }

  const outDir = path.join(__dirname, 'out', 'lashboss')
  const stillsDir = path.join(outDir, 'stills')
  fs.mkdirSync(stillsDir, { recursive: true })

  const browserOpts = {
    ...(browserExecutable ? { browserExecutable } : {}),
    chromiumOptions: {
      headless: true,
      gl: glMode,
    },
  }

  const inputProps = {
    config: {
      ...LASHBOSS_BASE,
      finaleMode: 'cycles-3d',
      layoutMode: 'reels-safe',
      pacing: 'snappy-10s',
      shots: {
        ...LASHBOSS_SHOTS,
        cyclesVideo3D: 'lashboss-cycles-3d.mp4',
      },
      shot1Eyebrow: 'FLAGSHIP 3D RAY-TRACED',
      shot1Headline: ['ROSEMARY', 'RITUAL.'],
      shot2Stat: '3%',
      shot2Label: 'ENCAPSULATED BIOTIN',
      shot2Sub: 'ROSEMARY OIL  •  ARGAN  •  JOJOBA',
      shot3Tag: '3-IN-1 PRE-SHAMPOO HAIR OIL',
      shot3Headline: ['AKAR KUAT,', 'LEBIH LEBAT.'],
      endQuote: 'Botanical Luxury, Ray-Traced.',
      endTagline: 'ROSEMARY HAIR GROWTH OIL  •  50ML  •  BPOM & HALAL',
      endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP   |   SOCIOLLA',
    },
  }

  const comp = await selectComposition({
    serveUrl,
    id: 'ProductCommercial3D',
    inputProps,
    ...browserOpts,
  })

  for (const frame of [34, 100, 240, 345]) {
    const stillPath = path.join(stillsDir, `lashboss-flagship-3d_f${String(frame).padStart(3, '0')}.png`)
    await renderStill({
      composition: comp,
      serveUrl,
      frame,
      inputProps,
      output: stillPath,
      imageFormat: 'png',
      ...browserOpts,
    })
    console.log(`Saved Flagship 3D still: ${stillPath}`)
  }

  if (stillsOnly) return

  const outputVideo = path.join(outDir, 'lashboss-flagship-3d.mp4')
  console.log(`Rendering lashboss-flagship-3d.mp4 (${comp.durationInFrames} frames @ ${comp.fps}fps)...`)
  let lastPct = -1
  await renderMedia({
    composition: comp,
    serveUrl,
    inputProps,
    codec: 'h264',
    x264Preset: 'veryfast',
    crf: 18,
    pixelFormat: 'yuv420p',
    colorSpace: 'bt709',
    imageFormat: 'jpeg',
    jpegQuality: 92,
    muted: false,
    overwrite: true,
    concurrency: 2,
    outputLocation: outputVideo,
    ...browserOpts,
    onProgress: ({ progress, renderedFrames }) => {
      const pct = Math.round(progress * 100)
      if (pct === 100 || pct >= lastPct + 20) {
        lastPct = pct
        console.log(`  [lashboss-flagship-3d] ${pct}% (${renderedFrames}/${comp.durationInFrames})`)
      }
    },
  })
  console.log(`DONE: ${outputVideo}`)
}

async function renderNusaglowDefault({ serveUrl, browserExecutable, glMode, stillsOnly }) {
  const outDir = path.join(__dirname, 'out')
  const stillsDir = path.join(outDir, 'stills')
  fs.mkdirSync(stillsDir, { recursive: true })

  const browserOpts = {
    ...(browserExecutable ? { browserExecutable } : {}),
    chromiumOptions: {
      headless: true,
      gl: glMode,
    },
  }

  const composition = await selectComposition({
    serveUrl,
    id: 'ProductCommercial3D',
    ...browserOpts,
  })

  const stillFrames = [34, 100, 166, 335]
  for (const frame of stillFrames) {
    const stillPath = path.join(stillsDir, `frame_${String(frame).padStart(3, '0')}.png`)
    await renderStill({
      composition,
      serveUrl,
      frame,
      output: stillPath,
      imageFormat: 'png',
      ...browserOpts,
    })
    console.log(`Saved still: ${stillPath}`)
  }

  if (stillsOnly) {
    console.log('Done (stills only).')
    return
  }

  const outputVideo = path.join(outDir, 'nusaglow-hybrid-master.mp4')
  console.log(`Rendering full MP4 (${composition.durationInFrames} frames @ ${composition.fps}fps)...`)
  let lastPct = -1
  await renderMedia({
    composition,
    serveUrl,
    codec: 'h264',
    x264Preset: 'veryfast',
    crf: 18,
    pixelFormat: 'yuv420p',
    colorSpace: 'bt709',
    imageFormat: 'jpeg',
    jpegQuality: 92,
    muted: false,
    overwrite: true,
    concurrency: 2,
    outputLocation: outputVideo,
    ...browserOpts,
    onProgress: ({ progress, renderedFrames }) => {
      const pct = Math.round(progress * 100)
      if (pct === 100 || pct >= lastPct + 10) {
        lastPct = pct
        console.log(`Render progress: ${pct}% (${renderedFrames}/${composition.durationInFrames})`)
      }
    },
  })

  console.log(`DONE! Video saved to: ${outputVideo}`)
}

async function main() {
  const argv = process.argv.slice(2)
  const args = new Set(argv)
  const stillsOnly = args.has('--stills-only')
  const campaignIndex = argv.indexOf('--campaign')
  const campaign = campaignIndex >= 0 ? argv[campaignIndex + 1] : 'nusaglow'
  const glMode = process.env.REMOTION_GL || 'angle'

  const browserExecutable = findLocalBrowser()
  console.log(`Campaign: ${campaign} | Browser: ${browserExecutable || 'Remotion Chromium'} | GL: ${glMode}`)

  console.log('Bundling Remotion + Three.js compositions...')
  const serveUrl = await bundle({
    entryPoint: path.join(__dirname, 'src', 'index.ts'),
    publicDir: path.join(__dirname, 'public'),
    onProgress: () => {},
  })

  if (campaign === 'lashboss') {
    await renderLashbossCampaign({ serveUrl, browserExecutable, glMode, stillsOnly })
  } else if (campaign === 'lashboss-cinema') {
    await renderLashbossFlagshipCinema({ serveUrl, browserExecutable, glMode, stillsOnly })
  } else if (campaign === 'lashboss-3d') {
    await renderLashbossFlagship3D({ serveUrl, browserExecutable, glMode, stillsOnly })
  } else {
    await renderNusaglowDefault({ serveUrl, browserExecutable, glMode, stillsOnly })
  }
}

main().catch((err) => {
  console.error(err?.stack || err?.message || String(err))
  process.exit(1)
})
