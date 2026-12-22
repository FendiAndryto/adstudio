import type {
  AdVariantSpec,
  BeforeAfterCardConfig,
  CatalogCardConfig,
  CommercialConfig,
  CommercialPalette,
  CommercialShotConfig,
} from '../types'

const LASHBOSS_PALETTE: CommercialPalette = {
  backgroundDark: '#0D0B08',
  accentPrimary: '#C6E09C',
  accentSecondary: '#E7B974',
  lightText: '#FAF6EE',
  darkText: '#1A1611',
  darkAccent: '#5C6F3D',
}

export const LASHBOSS_SHOTS: CommercialShotConfig = {
  heroSunlit: 'lashboss-hero-sunlit.jpg',
  macroDrop: 'lashboss-macro-oil.jpg',
  macroVideo: 'lashboss-macro-oil.mp4',
  macroVideoMuted: true,
  lifestyleHand: 'lashboss-lifestyle.jpg',
  heroDark: 'lashboss-hero-dark.jpg',
  ambientAudio: 'luxury-ambient-15s.wav',
}

const LASHBOSS_BASE: Omit<
  CommercialConfig,
  | 'shot1Eyebrow'
  | 'shot1Headline'
  | 'shot2Stat'
  | 'shot2Label'
  | 'shot2Sub'
  | 'shot3Tag'
  | 'shot3Headline'
  | 'endQuote'
  | 'endTagline'
  | 'endChannels'
> = {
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

export const LASHBOSS_VARIANTS: readonly AdVariantSpec[] = [
  {
    id: 'hook-a-pain',
    slug: 'lashboss-hook-a-pain',
    angleTitle: 'Varian A — Pain Point Hook',
    audienceStage: 'Cold Traffic (TikTok & Meta Reels)',
    hypothesis:
      'Menghentikan scroll penonton yang frustrasi dengan rambut rontok tiap keramas lewat panggilan masalah langsung di 2 detik pertama.',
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
    id: 'hook-b-edukasi',
    slug: 'lashboss-hook-b-edukasi',
    angleTitle: 'Varian B — Science & Myth Hook',
    audienceStage: 'Cold / Curious Audience (Edukasi Bahan Aktif)',
    hypothesis:
      'Membangun kredibilitas instan dengan fakta studi klinis Rosemary Oil & Encapsulated Biotin sehingga audiens skeptis mau klik katalog.',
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
    id: 'hook-c-authority',
    slug: 'lashboss-hook-c-authority',
    angleTitle: 'Varian C — Social Proof & Authority',
    audienceStage: 'Warm / Retargeting (Checkout Booster)',
    hypothesis:
      'Mengonversi audiens yang sudah pernah melihat produk dengan rating 4.7 Sociolla + legalitas BPOM & Halal dalam nuansa editorial premium.',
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

export const LASHBOSS_FLAGSHIP_CINEMA: CommercialConfig = {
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
}

export const LASHBOSS_FLAGSHIP_3D: CommercialConfig = {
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
}

export const LASHBOSS_CATALOG_CARD: CatalogCardConfig = {
  backgroundImage: 'lashboss-catalog-bg.jpg',
  brandName: 'LASHBOSS',
  eyebrow: '3-IN-1 PRE-SHAMPOO HAIR OIL',
  headline: ['ROSEMARY', 'Hair Growth Oil'],
  subheadline: 'Perawatan intensif sebelum keramas untuk rambut rontok, akar lemah & ujung bercabang.',
  benefits: [
    {
      title: 'Rosemary Oil',
      detail: 'Bantu pertumbuhan rambut & tenangkan kulit kepala',
    },
    {
      title: '3% Encapsulated Biotin',
      detail: 'Teknologi liposome untuk menutrisi hingga folikel',
    },
    {
      title: 'Rice Bran, Argan & Jojoba',
      detail: 'Rambut berkilau sehat & bantu rawat ujung bercabang',
    },
  ],
  regulatoryLine: 'BPOM NA18231001568   •   HALAL INDONESIA',
  volumeBadge: '50 ML',
  accentColor: '#4E6232',
}

export const LASHBOSS_BEFORE_AFTER: BeforeAfterCardConfig = {
  beforeImage: 'lashboss-before.png',
  afterImage: 'lashboss-hero-sunlit.jpg',
  brandName: 'LASHBOSS',
  productName: 'Rosemary Hair Growth Oil 50ml',
  beforeLabel: 'BEFORE  •  KATALOG POLOS',
  afterLabel: 'AFTER  •  STUDIO KOMERSIAL',
  caption: '1 Foto Produk Asli → 5 Visual Studio + 3 Variasi Video Ads Siap A/B Testing',
}
