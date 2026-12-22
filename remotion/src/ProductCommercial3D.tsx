import React, { useMemo } from 'react'
import {
  AbsoluteFill,
  Audio,
  Easing,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion'
import { CinematicShaderStage, type ShotCameraState } from './scenes/CinematicShaderShot'
import type { AdPacingMode, CommercialConfig } from './types'

export type ProductCommercial3DProps = {
  readonly config: CommercialConfig
}

interface TimelineCuts {
  readonly cut2: number
  readonly cut3: number
  readonly act4Start: number
  readonly dissolveFrames: number
  readonly cyclesDuration: number
}

function resolveTimeline(pacing: AdPacingMode | undefined, isCyclesMode: boolean): TimelineCuts {
  if (pacing === 'ad-14s' && !isCyclesMode) {
    // 14.4s (432 frames @ 30fps) TikTok/Meta Reels Stair-Step Benchmark (No-VO Visual Commercial):
    // Shot 1 Hook: 2.8s (0-84) | Shot 2 Live Macro Drop: 4.8s (84-228)
    // Shot 3 Lifestyle: 3.0s (228-318) | Shot 4 Packshot CTA: 3.8s (318-432)
    return {
      cut2: 84,
      cut3: 228,
      act4Start: 318,
      dissolveFrames: 14,
      cyclesDuration: 180,
    }
  }
  if (pacing === 'ad-18s' && !isCyclesMode) {
    // 18.0s (540 frames @ 30fps) Performance Ad + Indonesian VO sweet spot:
    // Shot 1: 4.2s (0-126) | Shot 2: 4.8s (126-270) | Shot 3: 4.0s (270-390) | Shot 4: 5.0s (390-540)
    return {
      cut2: 126,
      cut3: 270,
      act4Start: 390,
      dissolveFrames: 16,
      cyclesDuration: 180,
    }
  }
  return {
    cut2: 66,
    cut3: 132,
    act4Start: 195,
    dissolveFrames: 14,
    cyclesDuration: 180,
  }
}

interface MaskedLineProps {
  readonly text: string
  readonly progress: number
  readonly style: React.CSSProperties
}

const MaskedLine: React.FC<MaskedLineProps> = ({ text, progress, style }) => {
  const clamped = Math.max(0, Math.min(1, progress))
  const translateY = (1 - clamped) * 108
  return (
    <div style={{ overflow: 'hidden', paddingBottom: 6 }}>
      <div
        style={{
          ...style,
          transform: `translateY(${translateY}%)`,
          opacity: interpolate(clamped, [0, 0.3, 1], [0, 0.85, 1]),
        }}
      >
        {text}
      </div>
    </div>
  )
}

function shotCameraAt(
  shotIndex: number,
  frame: number,
  totalFrames: number,
  cuts: TimelineCuts,
  isReelsSafe: boolean,
): ShotCameraState {
  const { cut2, cut3, act4Start, dissolveFrames } = cuts

  if (shotIndex === 0) {
    const f = Math.max(0, Math.min(cut2 + dissolveFrames, frame))
    return {
      shotIndex: 0,
      zoom: interpolate(f, [0, cut2 + dissolveFrames], [1.04, 1.13], {
        easing: Easing.out(Easing.quad),
      }),
      panX: interpolate(f, [0, cut2 + dissolveFrames], [-0.01, 0.01], {
        easing: Easing.inOut(Easing.sin),
      }),
      panY: interpolate(
        f,
        [0, cut2 + dissolveFrames],
        [isReelsSafe ? 0.036 : 0.014, isReelsSafe ? 0.016 : -0.014],
        {
          easing: Easing.inOut(Easing.quad),
        },
      ),
      parallax: 0.55,
      blur: interpolate(f, [0, 14], [0.007, 0], {
        easing: Easing.out(Easing.cubic),
        extrapolateRight: 'clamp',
      }),
    }
  }

  if (shotIndex === 1) {
    const f = Math.max(0, frame - (cut2 - dissolveFrames / 2))
    const dur = cut3 - cut2 + dissolveFrames
    return {
      shotIndex: 1,
      zoom: interpolate(f, [0, dur], [1.12, 1.03], {
        easing: Easing.out(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      panX: interpolate(f, [0, dur], [-0.014, 0.012], {
        easing: Easing.inOut(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      panY: interpolate(f, [0, dur], [-0.01, 0.012], {
        easing: Easing.inOut(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      parallax: 0.7,
      blur: interpolate(f, [0, 12], [0.006, 0], {
        easing: Easing.out(Easing.cubic),
        extrapolateRight: 'clamp',
      }),
    }
  }

  if (shotIndex === 2) {
    const f = Math.max(0, frame - (cut3 - dissolveFrames / 2))
    const dur = act4Start + dissolveFrames - cut3 + dissolveFrames / 2
    return {
      shotIndex: 2,
      zoom: interpolate(f, [0, dur], [1.03, 1.11], {
        easing: Easing.out(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      panX: interpolate(f, [0, dur], [0.012, -0.012], {
        easing: Easing.inOut(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      panY: interpolate(f, [0, dur], [-0.012, 0.01], {
        easing: Easing.inOut(Easing.quad),
        extrapolateRight: 'clamp',
      }),
      parallax: 0.6,
      blur: interpolate(f, [0, 12], [0.005, 0], {
        easing: Easing.out(Easing.cubic),
        extrapolateRight: 'clamp',
      }),
    }
  }

  const f = Math.max(0, frame - (act4Start - dissolveFrames / 2))
  const dur = Math.max(60, totalFrames - (act4Start - dissolveFrames / 2))
  return {
    shotIndex: 3,
    zoom: interpolate(f, [0, dur], [1.1, 1.03], {
      easing: Easing.out(Easing.cubic),
      extrapolateRight: 'clamp',
    }),
    panX: interpolate(f, [0, dur], [-0.008, 0.006], {
      easing: Easing.inOut(Easing.sin),
      extrapolateRight: 'clamp',
    }),
    panY: interpolate(f, [0, dur], [isReelsSafe ? -0.055 : 0.0, isReelsSafe ? -0.042 : 0.01], {
      easing: Easing.out(Easing.quad),
      extrapolateRight: 'clamp',
    }),
    parallax: 0.45,
    blur: interpolate(f, [0, 14], [0.006, 0], {
      easing: Easing.out(Easing.cubic),
      extrapolateRight: 'clamp',
    }),
  }
}

function overlayWindowOpacity(frame: number, start: number, end: number): number {
  const fadeIn = interpolate(frame, [start, start + 10], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })
  const fadeOut = interpolate(frame, [end - 12, end], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })
  return Math.min(fadeIn, fadeOut)
}

export const ProductCommercial3D: React.FC<ProductCommercial3DProps> = ({ config }) => {
  const frame = useCurrentFrame()
  const { fps, width, height, durationInFrames } = useVideoConfig()

  const isCyclesMode = config.finaleMode === 'cycles-3d' && Boolean(config.shots.cyclesVideo3D)
  const hasShot1Video = Boolean(config.shots.heroSunlitVideo)
  const hasMacroVideo = Boolean(config.shots.macroVideo)
  const hasShot3Video = Boolean(config.shots.lifestyleVideo)
  const hasShot4Video = !isCyclesMode && Boolean(config.shots.heroDarkVideo)
  const isAllLiveVideo = hasShot1Video && hasMacroVideo && hasShot3Video && (hasShot4Video || isCyclesMode)
  const isReelsSafe = config.layoutMode === 'reels-safe'
  const cuts = resolveTimeline(config.pacing, isCyclesMode)
  const { cut2, cut3, act4Start, dissolveFrames, cyclesDuration } = cuts
  const hasVoiceover = Boolean(config.shots.voiceoverClips && config.shots.voiceoverClips.length === 4)

  const accentPrimary = config.palette?.accentPrimary ?? config.accentGold
  const accentSecondary = config.palette?.accentSecondary ?? config.accentGold
  const lightText = config.palette?.lightText ?? '#FAF4EA'
  const darkText = config.palette?.darkText ?? '#19130E'
  const darkAccent = config.palette?.darkAccent ?? '#8D5519'
  const bgDark = config.palette?.backgroundDark ?? '#0A0806'

  const imageFiles = useMemo(() => {
    const base = [config.shots.heroSunlit, config.shots.macroDrop, config.shots.lifestyleHand]
    if (!isCyclesMode && config.shots.heroDark) {
      return [...base, config.shots.heroDark]
    }
    return base
  }, [config.shots, isCyclesMode])

  const halfDissolve = dissolveFrames / 2
  let primary: ShotCameraState
  let secondary: ShotCameraState | null = null
  let blend = 0
  let vignetteStrength = 0.34
  let flareX = -0.2
  let flareIntensity = 0.24

  if (frame < cut2 - halfDissolve) {
    primary = shotCameraAt(0, frame, durationInFrames, cuts, isReelsSafe)
    vignetteStrength = 0.34
    flareX = interpolate(frame, [0, cut2], [-0.3, 1.3])
    flareIntensity = 0.26
  } else if (frame < cut2 + halfDissolve) {
    primary = shotCameraAt(0, frame, durationInFrames, cuts, isReelsSafe)
    secondary = shotCameraAt(1, frame, durationInFrames, cuts, isReelsSafe)
    blend = interpolate(frame, [cut2 - halfDissolve, cut2 + halfDissolve], [0, 1], {
      easing: Easing.inOut(Easing.cubic),
    })
    vignetteStrength = 0.32
    flareX = 0.55
    flareIntensity = 0.3
  } else if (frame < cut3 - halfDissolve) {
    primary = shotCameraAt(1, frame, durationInFrames, cuts, isReelsSafe)
    vignetteStrength = 0.3
    flareX = interpolate(frame, [cut2, cut3], [1.2, -0.25])
    flareIntensity = 0.28
  } else if (frame < cut3 + halfDissolve) {
    primary = shotCameraAt(1, frame, durationInFrames, cuts, isReelsSafe)
    secondary = shotCameraAt(2, frame, durationInFrames, cuts, isReelsSafe)
    blend = interpolate(frame, [cut3 - halfDissolve, cut3 + halfDissolve], [0, 1], {
      easing: Easing.inOut(Easing.cubic),
    })
    vignetteStrength = 0.26
    flareX = 0.45
    flareIntensity = 0.24
  } else if (isCyclesMode || frame < act4Start - halfDissolve) {
    primary = shotCameraAt(2, frame, durationInFrames, cuts, isReelsSafe)
    vignetteStrength = 0.22
    flareX = interpolate(frame, [cut3, act4Start + dissolveFrames], [-0.25, 1.25], {
      extrapolateRight: 'clamp',
    })
    flareIntensity = 0.22
  } else if (frame < act4Start + halfDissolve) {
    primary = shotCameraAt(2, frame, durationInFrames, cuts, isReelsSafe)
    secondary = shotCameraAt(3, frame, durationInFrames, cuts, isReelsSafe)
    blend = interpolate(frame, [act4Start - halfDissolve, act4Start + halfDissolve], [0, 1], {
      easing: Easing.inOut(Easing.cubic),
    })
    vignetteStrength = 0.34
    flareX = 0.5
    flareIntensity = 0.26
  } else {
    primary = shotCameraAt(3, frame, durationInFrames, cuts, isReelsSafe)
    vignetteStrength = 0.38
    flareX = interpolate(frame, [act4Start, durationInFrames], [-0.2, 1.15], {
      extrapolateRight: 'clamp',
    })
    flareIntensity = 0.22
  }

  const masterFade = interpolate(frame, [0, 8], [0.15, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  const cyclesOpacity = interpolate(frame, [act4Start, act4Start + dissolveFrames], [0, 1], {
    easing: Easing.inOut(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  // Silky cross-dissolve windows for live video shots (Shot 1, Shot 2 Macro, Shot 3 Lifestyle, Shot 4 Finale)
  const shot1VideoEnd = cut2 + halfDissolve
  const shot1VideoOpacity = hasShot1Video
    ? masterFade *
      interpolate(frame, [cut2 - halfDissolve, shot1VideoEnd], [1, 0], {
        easing: Easing.inOut(Easing.cubic),
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0

  const macroVideoStart = Math.max(0, cut2 - halfDissolve)
  const macroVideoEnd = cut3 + halfDissolve
  const macroVideoOpacity = hasMacroVideo
    ? Math.min(
        interpolate(frame, [macroVideoStart, cut2 + halfDissolve], [0, 1], {
          easing: Easing.inOut(Easing.cubic),
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        }),
        interpolate(frame, [cut3 - halfDissolve, macroVideoEnd], [1, 0], {
          easing: Easing.inOut(Easing.cubic),
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        }),
      )
    : 0

  const shot3VideoStart = Math.max(0, cut3 - halfDissolve)
  const shot3VideoEnd = act4Start + halfDissolve
  const shot3VideoOpacity = hasShot3Video
    ? Math.min(
        interpolate(frame, [shot3VideoStart, cut3 + halfDissolve], [0, 1], {
          easing: Easing.inOut(Easing.cubic),
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        }),
        interpolate(frame, [act4Start - halfDissolve, shot3VideoEnd], [1, 0], {
          easing: Easing.inOut(Easing.cubic),
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        }),
      )
    : 0

  const shot4VideoStart = Math.max(0, act4Start - halfDissolve)
  const shot4VideoOpacity = hasShot4Video
    ? interpolate(frame, [shot4VideoStart, act4Start + halfDissolve], [0, 1], {
        easing: Easing.inOut(Easing.cubic),
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0

  const showStillStage = !isAllLiveVideo && (!isCyclesMode || frame < act4Start + dissolveFrames + 2)

  // Typography windows synced to dynamic cuts
  const s1Opacity = overlayWindowOpacity(frame, 0, cut2 - 2)
  const s1RevealA = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 20, stiffness: 115 } })
  const s1RevealB = spring({ frame: Math.max(0, frame - 12), fps, config: { damping: 20, stiffness: 105 } })

  const s2Opacity = overlayWindowOpacity(frame, cut2, cut3 - 2)
  const s2Local = Math.max(0, frame - cut2)
  const s2Stat = spring({ frame: Math.max(0, s2Local - 4), fps, config: { damping: 18, stiffness: 110 } })
  const s2Label = spring({ frame: Math.max(0, s2Local - 12), fps, config: { damping: 20, stiffness: 100 } })

  const s3Opacity = overlayWindowOpacity(frame, cut3, act4Start + 2)
  const s3Local = Math.max(0, frame - cut3)
  const s3RevealA = spring({ frame: Math.max(0, s3Local - 4), fps, config: { damping: 20, stiffness: 105 } })
  const s3RevealB = spring({ frame: Math.max(0, s3Local - 12), fps, config: { damping: 20, stiffness: 100 } })

  const act4EndDelay = isCyclesMode ? 86 : 18
  const cLocal = Math.max(0, frame - act4Start)
  const cBrand = spring({
    frame: Math.max(0, cLocal - (isCyclesMode ? 20 : 6)),
    fps,
    config: { damping: 22, stiffness: 90 },
  })
  const cEndLocal = Math.max(0, frame - (act4Start + act4EndDelay))
  const cRule = interpolate(cEndLocal, [0, 22], [0, 210], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })
  const cTag = spring({ frame: Math.max(0, cEndLocal - 4), fps, config: { damping: 20, stiffness: 95 } })
  const cFooter = interpolate(cEndLocal, [14, 30], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  const outFade = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0.78], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  const act4OverlayOpacity = isCyclesMode
    ? cyclesOpacity * outFade
    : interpolate(frame, [act4Start, act4Start + 12], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      }) * outFade

  const topSafe = isReelsSafe ? 204 : 118
  const endBottomSafe = isReelsSafe ? 344 : 124
  const horizontalRightSafe = isReelsSafe ? 124 : 64
  const horizontalLeftSafe = isReelsSafe ? 84 : 64

  const voStarts = [6, cut2 + 8, cut3 + 8, act4Start + 10] as const

  return (
    <AbsoluteFill style={{ backgroundColor: bgDark, overflow: 'hidden' }}>
      {/* Ambient bed ducks cleanly when scene-locked VO is active */}
      <Audio src={staticFile(config.shots.ambientAudio)} volume={hasVoiceover ? 0.34 : 0.85} />

      {/* Optional Scene-Locked Voice Over Clips */}
      {hasVoiceover && config.shots.voiceoverClips
        ? config.shots.voiceoverClips.map((clip, idx) => (
            <Sequence key={clip} from={voStarts[idx]}>
              <Audio src={staticFile(clip)} volume={1.0} />
            </Sequence>
          ))
        : null}

      {/* Optical GLSL Stage */}
      {showStillStage ? (
        <AbsoluteFill style={{ opacity: masterFade * (isCyclesMode ? 1 : outFade) }}>
          <CinematicShaderStage
            imageFiles={imageFiles}
            width={width}
            height={height}
            frame={frame}
            primary={primary}
            secondary={secondary}
            blend={blend}
            flareX={flareX}
            flareIntensity={flareIntensity}
            vignetteStrength={vignetteStrength}
          />
        </AbsoluteFill>
      ) : null}

      {/* SHOT 1: Optional Live Video Layer (Sunlit Hero I2V) */}
      {hasShot1Video && config.shots.heroSunlitVideo && frame <= shot1VideoEnd ? (
        <AbsoluteFill style={{ opacity: shot1VideoOpacity }}>
          <Sequence from={0} durationInFrames={shot1VideoEnd + 4}>
            <OffthreadVideo
              src={staticFile(config.shots.heroSunlitVideo)}
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          </Sequence>
        </AbsoluteFill>
      ) : null}

      {/* SHOT 2: Optional Live Macro Oil Drop Video Layer (with silky cross-dissolve) */}
      {hasMacroVideo &&
      config.shots.macroVideo &&
      frame >= macroVideoStart &&
      frame <= macroVideoEnd ? (
        <AbsoluteFill style={{ opacity: macroVideoOpacity }}>
          <Sequence
            from={macroVideoStart}
            durationInFrames={macroVideoEnd - macroVideoStart + 2}
          >
            <OffthreadVideo
              src={staticFile(config.shots.macroVideo)}
              muted={config.shots.macroVideoMuted ?? true}
              volume={config.shots.macroVideoMuted === false ? 0.55 : 0}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          </Sequence>
        </AbsoluteFill>
      ) : null}

      {/* SHOT 3: Optional Live Lifestyle Video Layer (Human Scale I2V) */}
      {hasShot3Video &&
      config.shots.lifestyleVideo &&
      frame >= shot3VideoStart &&
      frame <= shot3VideoEnd ? (
        <AbsoluteFill style={{ opacity: shot3VideoOpacity }}>
          <Sequence
            from={shot3VideoStart}
            durationInFrames={shot3VideoEnd - shot3VideoStart + 4}
          >
            <OffthreadVideo
              src={staticFile(config.shots.lifestyleVideo)}
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          </Sequence>
        </AbsoluteFill>
      ) : null}

      {/* SHOT 4: Optional Live Dark Luxury Finale Video Layer (I2V) */}
      {hasShot4Video && config.shots.heroDarkVideo && frame >= shot4VideoStart ? (
        <AbsoluteFill style={{ opacity: shot4VideoOpacity * outFade }}>
          <Sequence
            from={shot4VideoStart}
            durationInFrames={durationInFrames - shot4VideoStart + 4}
          >
            <OffthreadVideo
              src={staticFile(config.shots.heroDarkVideo)}
              startFrom={config.shots.heroDarkStartFrom ?? 0}
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          </Sequence>
        </AbsoluteFill>
      ) : null}

      {/* ACT 4: Optional Cycles 3D MP4 Video Layer */}
      {isCyclesMode && frame >= act4Start && config.shots.cyclesVideo3D ? (
        <AbsoluteFill style={{ opacity: cyclesOpacity * outFade }}>
          <Sequence from={act4Start} durationInFrames={cyclesDuration}>
            <OffthreadVideo
              src={staticFile(config.shots.cyclesVideo3D)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          </Sequence>
        </AbsoluteFill>
      ) : null}

      {/* ACT 4 FINALE TYPOGRAPHY OVERLAY */}
      {frame >= act4Start ? (
        <AbsoluteFill style={{ opacity: act4OverlayOpacity, pointerEvents: 'none' }}>
          <AbsoluteFill
            style={{
              background: isReelsSafe
                ? 'linear-gradient(180deg, rgba(10,8,6,0.58) 0%, rgba(10,8,6,0) 24%, rgba(10,8,6,0) 56%, rgba(10,8,6,0.88) 84%, rgba(10,8,6,0.92) 100%)'
                : 'linear-gradient(180deg, rgba(8,6,5,0.42) 0%, rgba(8,6,5,0) 24%, rgba(8,6,5,0) 64%, rgba(8,6,5,0.82) 100%)',
              opacity: interpolate(cEndLocal, [0, 22], [0.25, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              }),
            }}
          />

          <div
            style={{
              position: 'absolute',
              top: topSafe,
              left: 0,
              right: 0,
              display: 'flex',
              justifyContent: 'center',
              opacity: cBrand,
            }}
          >
            <div
              style={{
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 44,
                fontWeight: 700,
                letterSpacing: `${interpolate(cBrand, [0, 1], [0.64, 0.42])}em`,
                paddingLeft: `${interpolate(cBrand, [0, 1], [0.64, 0.42])}em`,
                color: lightText,
                textShadow: '0 8px 30px rgba(0,0,0,0.68)',
              }}
            >
              {config.brandName}
            </div>
          </div>

          {frame >= act4Start + act4EndDelay - 2 ? (
            <div
              style={{
                position: 'absolute',
                bottom: endBottomSafe,
                left: horizontalLeftSafe,
                right: horizontalRightSafe,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                textAlign: 'center',
                gap: 16,
              }}
            >
              <div
                style={{
                  width: cRule,
                  height: 1.5,
                  background: `linear-gradient(90deg, transparent 0%, ${accentPrimary} 50%, transparent 100%)`,
                }}
              />

              <MaskedLine
                text={config.endQuote}
                progress={cTag}
                style={{
                  fontFamily: '"Cormorant Garamond", Georgia, serif',
                  fontSize: isReelsSafe ? 60 : 68,
                  fontWeight: 600,
                  fontStyle: 'italic',
                  color: lightText,
                  letterSpacing: '0.01em',
                  lineHeight: 1.05,
                  textShadow: '0 8px 28px rgba(0,0,0,0.85)',
                }}
              />

              <div
                style={{
                  fontFamily: '"Plus Jakarta Sans", sans-serif',
                  fontSize: 19,
                  fontWeight: 700,
                  letterSpacing: '0.22em',
                  color: accentSecondary,
                  opacity: cTag,
                  textShadow: '0 4px 16px rgba(0,0,0,0.85)',
                }}
              >
                {config.endTagline}
              </div>

              <div
                style={{
                  marginTop: 8,
                  fontFamily: '"Plus Jakarta Sans", sans-serif',
                  fontSize: 17,
                  fontWeight: 600,
                  letterSpacing: '0.24em',
                  color: 'rgba(250, 244, 234, 0.78)',
                  opacity: cFooter,
                }}
              >
                {config.endChannels}
              </div>
            </div>
          ) : null}
        </AbsoluteFill>
      ) : null}

      {/* SHOT 1 OVERLAY — Thumb-Stop Hook */}
      {s1Opacity > 0.01 ? (
        <AbsoluteFill style={{ opacity: s1Opacity, pointerEvents: 'none' }}>
          {isReelsSafe ? (
            <>
              <AbsoluteFill
                style={{
                  background:
                    'linear-gradient(180deg, rgba(28,22,15,0.58) 0%, rgba(28,22,15,0.34) 24%, rgba(28,22,15,0) 44%)',
                }}
              />
              <div
                style={{
                  position: 'absolute',
                  top: topSafe - 10,
                  left: 72,
                  right: 72,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  textAlign: 'center',
                  gap: 14,
                }}
              >
                <div
                  style={{
                    fontFamily: '"Plus Jakarta Sans", sans-serif',
                    fontSize: 22,
                    fontWeight: 700,
                    letterSpacing: '0.26em',
                    color: accentPrimary,
                    opacity: s1RevealA,
                    textShadow: '0 4px 18px rgba(15,10,5,0.65)',
                  }}
                >
                  {config.shot1Eyebrow}
                </div>
                <div
                  style={{
                    width: interpolate(s1RevealA, [0, 1], [0, 88]),
                    height: 2,
                    backgroundColor: accentPrimary,
                    opacity: 0.9,
                  }}
                />
                <div style={{ marginTop: 4 }}>
                  <MaskedLine
                    text={config.shot1Headline[0]}
                    progress={s1RevealA}
                    style={{
                      fontFamily: '"Cormorant Garamond", Georgia, serif',
                      fontSize: 94,
                      fontWeight: 700,
                      lineHeight: 0.94,
                      letterSpacing: '0.04em',
                      color: lightText,
                      textShadow: '0 10px 32px rgba(15,10,5,0.55)',
                    }}
                  />
                  <MaskedLine
                    text={config.shot1Headline[1]}
                    progress={s1RevealB}
                    style={{
                      fontFamily: '"Cormorant Garamond", Georgia, serif',
                      fontSize: 94,
                      fontWeight: 600,
                      fontStyle: 'italic',
                      lineHeight: 0.96,
                      letterSpacing: '0.03em',
                      color: accentSecondary,
                      textShadow: '0 10px 32px rgba(15,10,5,0.55)',
                    }}
                  />
                </div>
              </div>
            </>
          ) : (
            <>
              <AbsoluteFill
                style={{
                  background:
                    'linear-gradient(180deg, rgba(14,10,7,0.48) 0%, rgba(14,10,7,0) 28%, rgba(14,10,7,0) 64%, rgba(14,10,7,0.74) 100%)',
                }}
              />
              <div
                style={{
                  position: 'absolute',
                  top: 112,
                  left: 0,
                  right: 0,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: 16,
                  opacity: s1RevealA,
                }}
              >
                <div
                  style={{
                    fontFamily: '"Plus Jakarta Sans", sans-serif',
                    fontSize: 21,
                    fontWeight: 600,
                    letterSpacing: '0.38em',
                    color: config.accentGold,
                  }}
                >
                  {config.shot1Eyebrow}
                </div>
                <div
                  style={{
                    width: interpolate(s1RevealA, [0, 1], [0, 74]),
                    height: 1.5,
                    backgroundColor: config.accentGold,
                    opacity: 0.85,
                  }}
                />
              </div>

              <div
                style={{
                  position: 'absolute',
                  bottom: 126,
                  left: 64,
                  right: 64,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  textAlign: 'center',
                }}
              >
                <MaskedLine
                  text={config.shot1Headline[0]}
                  progress={s1RevealA}
                  style={{
                    fontFamily: '"Cormorant Garamond", Georgia, serif',
                    fontSize: 134,
                    fontWeight: 600,
                    lineHeight: 0.94,
                    letterSpacing: '0.08em',
                    color: lightText,
                    textShadow: '0 10px 36px rgba(0,0,0,0.45)',
                  }}
                />
                <MaskedLine
                  text={config.shot1Headline[1]}
                  progress={s1RevealB}
                  style={{
                    fontFamily: '"Cormorant Garamond", Georgia, serif',
                    fontSize: 134,
                    fontWeight: 600,
                    fontStyle: 'italic',
                    lineHeight: 0.96,
                    letterSpacing: '0.04em',
                    color: '#F2CC8A',
                    textShadow: '0 10px 36px rgba(0,0,0,0.45)',
                  }}
                />
              </div>
            </>
          )}
        </AbsoluteFill>
      ) : null}

      {/* SHOT 2 OVERLAY — Key Stat / Active Proof */}
      {s2Opacity > 0.01 ? (
        <AbsoluteFill style={{ opacity: s2Opacity, pointerEvents: 'none' }}>
          <AbsoluteFill
            style={{
              background:
                'radial-gradient(circle at 24% 22%, rgba(16,12,6,0.58) 0%, rgba(16,12,6,0) 60%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: isReelsSafe ? 235 : 150,
              left: 76,
              right: isReelsSafe ? 160 : 72,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'flex-start',
              gap: 14,
            }}
          >
            <MaskedLine
              text={config.shot2Stat}
              progress={s2Stat}
              style={{
                fontFamily: '"Cormorant Garamond", Georgia, serif',
                fontSize: config.shot2Stat.length > 3 ? 156 : 196,
                fontWeight: 600,
                lineHeight: 0.85,
                color: '#FFF9F0',
                letterSpacing: '-0.02em',
                textShadow: '0 12px 42px rgba(18,10,4,0.55)',
              }}
            />
            <div
              style={{
                width: interpolate(s2Label, [0, 1], [0, 128]),
                height: 2,
                backgroundColor: accentPrimary,
                opacity: 0.9,
                marginTop: 6,
              }}
            />
            <MaskedLine
              text={config.shot2Label}
              progress={s2Label}
              style={{
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 28,
                fontWeight: 700,
                letterSpacing: '0.24em',
                color: '#FFF8EC',
                textShadow: '0 4px 18px rgba(18,10,4,0.65)',
              }}
            />
            <div
              style={{
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 20,
                fontWeight: 600,
                letterSpacing: '0.2em',
                color: 'rgba(255, 246, 232, 0.9)',
                opacity: s2Label,
                textShadow: '0 4px 16px rgba(18,10,4,0.65)',
              }}
            >
              {config.shot2Sub}
            </div>
          </div>
        </AbsoluteFill>
      ) : null}

      {/* SHOT 3 OVERLAY — Ritual & Tangible Benefit */}
      {s3Opacity > 0.01 ? (
        <AbsoluteFill style={{ opacity: s3Opacity, pointerEvents: 'none' }}>
          <AbsoluteFill
            style={{
              background:
                'linear-gradient(180deg, rgba(248,243,234,0.62) 0%, rgba(248,243,234,0.22) 28%, rgba(248,243,234,0) 46%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: isReelsSafe ? 228 : 138,
              left: 68,
              right: 68,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              textAlign: 'center',
              gap: 14,
            }}
          >
            <div
              style={{
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 20,
                fontWeight: 700,
                letterSpacing: '0.3em',
                color: darkAccent,
                opacity: s3RevealA,
              }}
            >
              {config.shot3Tag}
            </div>
            <div style={{ marginTop: 4 }}>
              <MaskedLine
                text={config.shot3Headline[0]}
                progress={s3RevealA}
                style={{
                  fontFamily: '"Cormorant Garamond", Georgia, serif',
                  fontSize: 100,
                  fontWeight: 700,
                  lineHeight: 0.96,
                  letterSpacing: '0.03em',
                  color: darkText,
                }}
              />
              <MaskedLine
                text={config.shot3Headline[1]}
                progress={s3RevealB}
                style={{
                  fontFamily: '"Cormorant Garamond", Georgia, serif',
                  fontSize: 100,
                  fontWeight: 600,
                  fontStyle: 'italic',
                  lineHeight: 0.98,
                  letterSpacing: '0.02em',
                  color: darkAccent,
                }}
              />
            </div>
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  )
}
