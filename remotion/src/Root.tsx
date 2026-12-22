import React from 'react'
import '@fontsource/cormorant-garamond/600.css'
import '@fontsource/cormorant-garamond/600-italic.css'
import '@fontsource/cormorant-garamond/700.css'
import '@fontsource/plus-jakarta-sans/500.css'
import '@fontsource/plus-jakarta-sans/600.css'
import '@fontsource/plus-jakarta-sans/700.css'
import '@fontsource/plus-jakarta-sans/800.css'
import { Composition, Still } from 'remotion'
import { BeforeAfterCard, type BeforeAfterCardProps } from './BeforeAfterCard'
import { CatalogSlide, type CatalogSlideProps } from './CatalogSlide'
import { ProductCommercial3D, type ProductCommercial3DProps } from './ProductCommercial3D'
import {
  LASHBOSS_BEFORE_AFTER,
  LASHBOSS_CATALOG_CARD,
  LASHBOSS_VARIANTS,
} from './campaigns/lashboss'
import { DEFAULT_COMMERCIAL_CONFIG } from './types'

const DEFAULT_NUSAGLOW_PROPS: ProductCommercial3DProps = {
  config: DEFAULT_COMMERCIAL_CONFIG,
}

const DEFAULT_LASHBOSS_PROPS: ProductCommercial3DProps = {
  config: LASHBOSS_VARIANTS[0].config,
}

const DEFAULT_CATALOG_PROPS: CatalogSlideProps = {
  config: LASHBOSS_CATALOG_CARD,
}

const DEFAULT_BEFORE_AFTER_PROPS: BeforeAfterCardProps = {
  config: LASHBOSS_BEFORE_AFTER,
}

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Flagship 12.5s Cycles 3D Hybrid Master (NusaGlow) */}
      <Composition
        id="ProductCommercial3D"
        component={ProductCommercial3D}
        durationInFrames={375}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_NUSAGLOW_PROPS}
      />

      {/* Performance Ad 14.4s Reels-Safe Stair-Step Master (LashBoss & Batch Campaigns) */}
      <Composition
        id="PerformanceAd9x16"
        component={ProductCommercial3D}
        durationInFrames={432}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_LASHBOSS_PROPS}
      />

      {/* 4:5 Shopee / Meta Feed Editorial Catalog Slide */}
      <Still
        id="CatalogSlide4x5"
        component={CatalogSlide}
        width={1080}
        height={1350}
        defaultProps={DEFAULT_CATALOG_PROPS}
      />

      {/* Side-by-Side Before -> After Outreach Proof Card */}
      <Still
        id="BeforeAfterCard"
        component={BeforeAfterCard}
        width={1600}
        height={960}
        defaultProps={DEFAULT_BEFORE_AFTER_PROPS}
      />
    </>
  )
}
