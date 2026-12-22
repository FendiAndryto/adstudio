export type FinaleMode = 'cycles-3d' | 'photo-4shot'

export type AdLayoutMode = 'reels-safe' | 'editorial'

export type AdPacingMode = 'snappy-10s' | 'ad-14s' | 'ad-18s'

export interface CommercialShotConfig {
  readonly heroSunlit: string
  readonly heroSunlitVideo?: string
  readonly macroDrop: string
  readonly macroVideo?: string
  readonly macroVideoMuted?: boolean
  readonly lifestyleHand: string
  readonly lifestyleVideo?: string
  readonly heroDark?: string
  readonly heroDarkVideo?: string
  readonly heroDarkStartFrom?: number
  readonly cyclesVideo3D?: string
  readonly ambientAudio: string
  readonly voiceoverClips?: readonly [string, string, string, string]
}

export interface CommercialPalette {
  readonly backgroundDark: string
  readonly accentPrimary: string
  readonly accentSecondary: string
  readonly lightText: string
  readonly darkText: string
  readonly darkAccent: string
}

export interface CommercialConfig {
  readonly brandName: string
  readonly productLine: string
  readonly productSubtitle: string
  readonly volumeLabel: string
  readonly accentGold: string
  readonly finaleMode: FinaleMode
  readonly layoutMode: AdLayoutMode
  readonly pacing?: AdPacingMode
  readonly palette?: CommercialPalette
  readonly shots: CommercialShotConfig
  readonly shot1Eyebrow: string
  readonly shot1Headline: readonly [string, string]
  readonly shot2Stat: string
  readonly shot2Label: string
  readonly shot2Sub: string
  readonly shot3Headline: readonly [string, string]
  readonly shot3Tag: string
  readonly endQuote: string
  readonly endTagline: string
  readonly endChannels: string
}

export interface AdVariantSpec {
  readonly id: string
  readonly slug: string
  readonly angleTitle: string
  readonly audienceStage: string
  readonly hypothesis: string
  readonly config: CommercialConfig
}

export interface CatalogCardConfig {
  readonly backgroundImage: string
  readonly brandName: string
  readonly eyebrow: string
  readonly headline: readonly [string, string]
  readonly subheadline: string
  readonly benefits: readonly { readonly title: string; readonly detail: string }[]
  readonly regulatoryLine: string
  readonly volumeBadge: string
  readonly accentColor: string
}

export interface BeforeAfterCardConfig {
  readonly beforeImage: string
  readonly afterImage: string
  readonly brandName: string
  readonly productName: string
  readonly beforeLabel: string
  readonly afterLabel: string
  readonly caption: string
}

export const DEFAULT_COMMERCIAL_CONFIG: CommercialConfig = {
  brandName: 'NUSAGLOW',
  productLine: 'Vitamin C 10%',
  productSubtitle: 'Brightening Serum',
  volumeLabel: '30ML',
  accentGold: '#E6B972',
  finaleMode: 'cycles-3d',
  layoutMode: 'editorial',
  shots: {
    heroSunlit: 'nusaglow-hero.jpg',
    macroDrop: 'nusaglow-macro.jpg',
    lifestyleHand: 'nusaglow-lifestyle.jpg',
    heroDark: 'nusaglow-dark-hero.jpg',
    cyclesVideo3D: 'nusaglow-cycles-3d.mp4',
    ambientAudio: 'luxury-ambient.wav',
  },
  shot1Eyebrow: 'DAILY RADIANCE RITUAL',
  shot1Headline: ['PURE', 'RADIANCE.'],
  shot2Stat: '10%',
  shot2Label: 'PURE VITAMIN C',
  shot2Sub: 'WATER-LIGHT  •  ZERO STICKY',
  shot3Headline: ['VISIBLE GLOW', 'IN 14 DAYS.'],
  shot3Tag: 'MORNING & NIGHT RITUAL',
  endQuote: 'Pure Radiance, Bottled.',
  endTagline: 'VITAMIN C 10% BRIGHTENING SERUM  •  30ML',
  endChannels: 'SHOPEE OFFICIAL   |   TIKTOK SHOP',
}
