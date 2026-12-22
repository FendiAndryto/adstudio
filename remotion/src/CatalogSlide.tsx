import React from 'react'
import { AbsoluteFill, Img, staticFile } from 'remotion'
import type { CatalogCardConfig } from './types'

export type CatalogSlideProps = {
  readonly config: CatalogCardConfig
}

/**
 * 4:5 (1080x1350) editorial e-commerce catalog card for Shopee / Tokopedia / Meta Feed.
 * Zero SaaS UI pill-buttons or dashboard boxes — pure luxury print/editorial layout.
 */
export const CatalogSlide: React.FC<CatalogSlideProps> = ({ config }) => {
  return (
    <AbsoluteFill style={{ backgroundColor: '#F3EFE6', overflow: 'hidden' }}>
      <Img
        src={staticFile(config.backgroundImage)}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
        }}
      />

      {/* Soft directional warm-cream scrim on left 55% for effortless text contrast */}
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(95deg, rgba(246,242,233,0.94) 0%, rgba(246,242,233,0.84) 38%, rgba(246,242,233,0.18) 64%, rgba(246,242,233,0) 100%)',
        }}
      />

      {/* Top editorial header */}
      <div
        style={{
          position: 'absolute',
          top: 64,
          left: 68,
          right: 68,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: '0.32em',
            color: '#1C1812',
          }}
        >
          {config.brandName}
        </div>
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 18,
            fontWeight: 700,
            letterSpacing: '0.24em',
            color: config.accentColor,
            borderBottom: `2px solid ${config.accentColor}`,
            paddingBottom: 4,
          }}
        >
          {config.volumeBadge}
        </div>
      </div>

      {/* Left editorial copy column */}
      <div
        style={{
          position: 'absolute',
          top: 175,
          left: 68,
          width: 530,
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 17,
            fontWeight: 700,
            letterSpacing: '0.28em',
            color: config.accentColor,
          }}
        >
          {config.eyebrow}
        </div>

        <div
          style={{
            marginTop: 18,
            fontFamily: '"Cormorant Garamond", Georgia, serif',
            fontSize: 88,
            fontWeight: 700,
            lineHeight: 0.92,
            letterSpacing: '0.02em',
            color: '#18140F',
          }}
        >
          {config.headline[0]}
        </div>
        <div
          style={{
            fontFamily: '"Cormorant Garamond", Georgia, serif',
            fontSize: 78,
            fontWeight: 600,
            fontStyle: 'italic',
            lineHeight: 1.0,
            color: config.accentColor,
          }}
        >
          {config.headline[1]}
        </div>

        <div
          style={{
            marginTop: 24,
            width: 82,
            height: 2,
            backgroundColor: '#1C1812',
            opacity: 0.25,
          }}
        />

        <div
          style={{
            marginTop: 22,
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 22,
            fontWeight: 500,
            lineHeight: 1.5,
            color: '#3A342B',
            maxWidth: 460,
          }}
        >
          {config.subheadline}
        </div>

        {/* Clean editorial ingredient list separated by thin hairlines */}
        <div
          style={{
            marginTop: 48,
            display: 'flex',
            flexDirection: 'column',
            gap: 24,
            maxWidth: 455,
          }}
        >
          {config.benefits.map((item, idx) => (
            <div
              key={item.title}
              style={{
                paddingTop: idx === 0 ? 0 : 20,
                borderTop: idx === 0 ? 'none' : '1px solid rgba(28,24,18,0.14)',
              }}
            >
              <div
                style={{
                  fontFamily: '"Plus Jakarta Sans", sans-serif',
                  fontSize: 21,
                  fontWeight: 700,
                  letterSpacing: '0.04em',
                  color: '#191510',
                }}
              >
                {item.title}
              </div>
              <div
                style={{
                  marginTop: 4,
                  fontFamily: '"Plus Jakarta Sans", sans-serif',
                  fontSize: 18,
                  fontWeight: 500,
                  lineHeight: 1.4,
                  color: '#4B443A',
                }}
              >
                {item.detail}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Bottom regulatory & authenticity footer */}
      <div
        style={{
          position: 'absolute',
          bottom: 54,
          left: 68,
          right: 68,
          paddingTop: 18,
          borderTop: '1px solid rgba(28,24,18,0.16)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 16,
            fontWeight: 700,
            letterSpacing: '0.2em',
            color: '#3A342B',
          }}
        >
          {config.regulatoryLine}
        </div>
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 15,
            fontWeight: 600,
            letterSpacing: '0.18em',
            color: config.accentColor,
          }}
        >
          OFFICIAL STORE
        </div>
      </div>
    </AbsoluteFill>
  )
}
