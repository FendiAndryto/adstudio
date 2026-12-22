import React from 'react'
import { AbsoluteFill, Img, staticFile } from 'remotion'
import type { BeforeAfterCardConfig } from './types'

export type BeforeAfterCardProps = {
  readonly config: BeforeAfterCardConfig
}

/**
 * 1600x960 side-by-side Before -> After comparison card for instant DM/WA outreach proof.
 */
export const BeforeAfterCard: React.FC<BeforeAfterCardProps> = ({ config }) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#12100C',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Top strip */}
      <div
        style={{
          height: 86,
          padding: '0 44px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '1px solid rgba(250,244,234,0.12)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 16 }}>
          <span
            style={{
              fontFamily: '"Plus Jakarta Sans", sans-serif',
              fontSize: 20,
              fontWeight: 800,
              letterSpacing: '0.28em',
              color: '#FAF4EA',
            }}
          >
            {config.brandName}
          </span>
          <span
            style={{
              fontFamily: '"Cormorant Garamond", Georgia, serif',
              fontSize: 28,
              fontStyle: 'italic',
              fontWeight: 600,
              color: '#C6E09C',
            }}
          >
            {config.productName}
          </span>
        </div>
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 15,
            fontWeight: 600,
            letterSpacing: '0.18em',
            color: 'rgba(250,244,234,0.68)',
          }}
        >
          VISUAL UPGRADE SPEC SAMPLE
        </div>
      </div>

      {/* Main Split Panels */}
      <div
        style={{
          flex: 1,
          display: 'flex',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* LEFT: BEFORE */}
        <div
          style={{
            flex: 1,
            position: 'relative',
            backgroundColor: '#FFFFFF',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            overflow: 'hidden',
          }}
        >
          <Img
            src={staticFile(config.beforeImage)}
            style={{
              width: '78%',
              height: '78%',
              objectFit: 'contain',
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: 26,
              left: 30,
              fontFamily: '"Plus Jakarta Sans", sans-serif',
              fontSize: 15,
              fontWeight: 700,
              letterSpacing: '0.22em',
              color: '#5C564E',
              borderBottom: '1.5px solid rgba(92,86,78,0.4)',
              paddingBottom: 6,
            }}
          >
            {config.beforeLabel}
          </div>
        </div>

        {/* Center crisp hairline divider */}
        <div
          style={{
            width: 3,
            backgroundColor: '#C6E09C',
            zIndex: 4,
          }}
        />

        {/* RIGHT: AFTER */}
        <div
          style={{
            flex: 1,
            position: 'relative',
            overflow: 'hidden',
            backgroundColor: '#1E1A14',
          }}
        >
          <Img
            src={staticFile(config.afterImage)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              objectPosition: '50% 56%',
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background:
                'linear-gradient(180deg, rgba(16,13,9,0.48) 0%, rgba(16,13,9,0) 24%, rgba(16,13,9,0) 78%, rgba(16,13,9,0.45) 100%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: 26,
              left: 30,
              fontFamily: '"Plus Jakarta Sans", sans-serif',
              fontSize: 15,
              fontWeight: 700,
              letterSpacing: '0.22em',
              color: '#FAF4EA',
              borderBottom: '1.5px solid #C6E09C',
              paddingBottom: 6,
              textShadow: '0 2px 12px rgba(0,0,0,0.6)',
            }}
          >
            {config.afterLabel}
          </div>
        </div>
      </div>

      {/* Bottom caption strip */}
      <div
        style={{
          height: 64,
          padding: '0 44px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderTop: '1px solid rgba(250,244,234,0.12)',
        }}
      >
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 16,
            fontWeight: 600,
            letterSpacing: '0.06em',
            color: 'rgba(250,244,234,0.88)',
          }}
        >
          {config.caption}
        </div>
        <div
          style={{
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 14,
            fontWeight: 700,
            letterSpacing: '0.24em',
            color: '#E7B974',
          }}
        >
          ADSTUDIO INDONESIA
        </div>
      </div>
    </AbsoluteFill>
  )
}
