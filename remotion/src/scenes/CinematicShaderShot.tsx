import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useThree } from '@react-three/fiber'
import { ThreeCanvas } from '@remotion/three'
import { continueRender, delayRender, staticFile } from 'remotion'
import * as THREE from 'three'

export interface ShotCameraState {
  readonly shotIndex: number
  readonly zoom: number
  readonly panX: number
  readonly panY: number
  readonly parallax: number
  readonly blur: number
}

export interface CinematicShaderStageProps {
  readonly imageFiles: readonly string[]
  readonly width: number
  readonly height: number
  readonly frame: number
  readonly primary: ShotCameraState
  readonly secondary: ShotCameraState | null
  readonly blend: number // 0 = 100% primary, 1 = 100% secondary
  readonly flareX: number
  readonly flareIntensity: number
  readonly vignetteStrength: number
}

interface LoadedShotTexture {
  readonly texture: THREE.Texture
  readonly aspect: number
}

const VERTEX_SHADER = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`

const FRAGMENT_SHADER = /* glsl */ `
  precision highp float;

  uniform sampler2D uTexA;
  uniform float uAspectA;
  uniform float uZoomA;
  uniform vec2 uPanA;
  uniform float uParallaxA;
  uniform float uBlurA;

  uniform sampler2D uTexB;
  uniform float uAspectB;
  uniform float uZoomB;
  uniform vec2 uPanB;
  uniform float uParallaxB;
  uniform float uBlurB;

  uniform float uBlend;
  uniform float uCanvasAspect;
  uniform float uFlareX;
  uniform float uFlareIntensity;
  uniform float uVignette;
  uniform float uSeed;

  varying vec2 vUv;

  vec2 coverUv(vec2 uv, float imgAspect) {
    vec2 centered = uv - 0.5;
    if (imgAspect > uCanvasAspect) {
      centered.x *= uCanvasAspect / imgAspect;
    } else {
      centered.y *= imgAspect / uCanvasAspect;
    }
    return centered + 0.5;
  }

  float filmHash(vec2 p, float seed) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031 + seed * 0.0173);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
  }

  // Branchless-safe optical bokeh sampler (zero HLSL X4000 warnings)
  vec3 sampleShot(
    sampler2D tex,
    float imgAspect,
    float zoom,
    vec2 pan,
    float parallax,
    float blurRadius
  ) {
    vec2 centered = vUv - 0.5;
    float radialDist = length(centered);
    float depthFactor = smoothstep(0.14, 0.72, radialDist);
    vec2 parallaxShift = pan * (1.0 + depthFactor * parallax);
    vec2 uv = coverUv(centered / zoom + 0.5 + parallaxShift, imgAspect);

    vec3 sharp = texture2D(tex, clamp(uv, 0.001, 0.999)).rgb;
    vec3 result = sharp;

    if (blurRadius > 0.00025) {
      float r = blurRadius;
      float d = r * 0.7071;
      vec3 acc = sharp * 0.24;
      acc += texture2D(tex, clamp(uv + vec2(r, 0.0), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(-r, 0.0), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(0.0, r), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(0.0, -r), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(d, d), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(-d, d), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(d, -d), 0.001, 0.999)).rgb * 0.095;
      acc += texture2D(tex, clamp(uv + vec2(-d, -d), 0.001, 0.999)).rgb * 0.095;
      result = acc;
    }

    return result;
  }

  void main() {
    vec3 colA = sampleShot(uTexA, uAspectA, uZoomA, uPanA, uParallaxA, uBlurA);
    vec3 col = colA;

    if (uBlend > 0.001) {
      vec3 colB = sampleShot(uTexB, uAspectB, uZoomB, uPanB, uParallaxB, uBlurB);
      col = mix(colA, colB, uBlend);
    }

    // Subtle warm anamorphic golden sunlight sweep
    float diag = (vUv.x * 0.85 + vUv.y * 0.35) - uFlareX;
    float leakCore = exp(-diag * diag * 15.0);
    float leakWide = exp(-diag * diag * 3.5);
    vec3 warmGold = vec3(1.0, 0.82, 0.54);
    vec3 amberLeak = vec3(0.92, 0.58, 0.24);
    col += (warmGold * leakCore * 0.26 + amberLeak * leakWide * 0.14) * uFlareIntensity;

    // Gentle luxury filmic contrast curve
    col = mix(col, col * col * (3.0 - 2.0 * col), 0.1);

    // Subtle cinema edge vignette
    float radialDist = length(vUv - 0.5);
    float vig = 1.0 - smoothstep(0.35, 0.98, radialDist) * uVignette;
    col *= vig;

    // Ultra-fine 35mm film grain (subtle so zero noisy flicker)
    float grain = (filmHash(gl_FragCoord.xy, uSeed) - 0.5) * 0.018;
    col += grain;

    gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
  }
`

interface DualShotQuadProps {
  readonly textures: readonly LoadedShotTexture[]
  readonly canvasAspect: number
  readonly props: CinematicShaderStageProps
}

const DualShotQuad: React.FC<DualShotQuadProps> = ({ textures, canvasAspect, props }) => {
  const { gl, scene, camera } = useThree()
  const matRef = useRef<THREE.ShaderMaterial>(null)

  const texA = textures[props.primary.shotIndex] ?? textures[0]
  const texB =
    props.secondary !== null
      ? (textures[props.secondary.shotIndex] ?? texA)
      : texA

  const initialUniforms = useMemo(
    () => ({
      uTexA: { value: texA.texture },
      uAspectA: { value: texA.aspect },
      uZoomA: { value: props.primary.zoom },
      uPanA: { value: new THREE.Vector2(props.primary.panX, props.primary.panY) },
      uParallaxA: { value: props.primary.parallax },
      uBlurA: { value: props.primary.blur },

      uTexB: { value: texB.texture },
      uAspectB: { value: texB.aspect },
      uZoomB: { value: props.secondary?.zoom ?? 1.0 },
      uPanB: { value: new THREE.Vector2(props.secondary?.panX ?? 0, props.secondary?.panY ?? 0) },
      uParallaxB: { value: props.secondary?.parallax ?? 0 },
      uBlurB: { value: props.secondary?.blur ?? 0 },

      uBlend: { value: props.blend },
      uCanvasAspect: { value: canvasAspect },
      uFlareX: { value: props.flareX },
      uFlareIntensity: { value: props.flareIntensity },
      uVignette: { value: props.vignetteStrength },
      uSeed: { value: props.frame },
    }),
    // Create uniforms container ONCE on mount; mutate values deterministically in useLayoutEffect
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  )

  useLayoutEffect(() => {
    const mat = matRef.current
    if (!mat) return
    const u = mat.uniforms
    u.uTexA.value = texA.texture
    u.uAspectA.value = texA.aspect
    u.uZoomA.value = props.primary.zoom
    u.uPanA.value.set(props.primary.panX, props.primary.panY)
    u.uParallaxA.value = props.primary.parallax
    u.uBlurA.value = props.primary.blur

    u.uTexB.value = texB.texture
    u.uAspectB.value = texB.aspect
    u.uZoomB.value = props.secondary?.zoom ?? props.primary.zoom
    u.uPanB.value.set(props.secondary?.panX ?? 0, props.secondary?.panY ?? 0)
    u.uParallaxB.value = props.secondary?.parallax ?? 0
    u.uBlurB.value = props.secondary?.blur ?? 0

    u.uBlend.value = props.blend
    u.uCanvasAspect.value = canvasAspect
    u.uFlareX.value = props.flareX
    u.uFlareIntensity.value = props.flareIntensity
    u.uVignette.value = props.vignetteStrength
    u.uSeed.value = props.frame

    // Force an immediate synchronous WebGL draw for the exact current Remotion frame
    gl.render(scene, camera)
  }, [gl, scene, camera, texA, texB, canvasAspect, props])

  return (
    <mesh frustumCulled={false}>
      <planeGeometry args={[2, 2]} />
      <shaderMaterial
        ref={matRef}
        vertexShader={VERTEX_SHADER}
        fragmentShader={FRAGMENT_SHADER}
        uniforms={initialUniforms}
        depthTest={false}
        depthWrite={false}
      />
    </mesh>
  )
}

/**
 * Preloads ALL shot textures once on mount (guaranteed zero stale-frame lag on cuts),
 * then renders frame-accurate 2.5D parallax & silky GLSL cross-dissolves.
 */
export const CinematicShaderStage: React.FC<CinematicShaderStageProps> = (props) => {
  const [textures, setTextures] = useState<readonly LoadedShotTexture[] | null>(null)
  const filesKey = props.imageFiles.join('|')

  useEffect(() => {
    let active = true
    const handle = delayRender('Preloading all commercial shot textures')
    const loader = new THREE.TextureLoader()
    const created: THREE.Texture[] = []

    Promise.all(
      props.imageFiles.map(
        (file) =>
          new Promise<LoadedShotTexture>((resolve, reject) => {
            loader.load(
              staticFile(file),
              (tex) => {
                tex.minFilter = THREE.LinearFilter
                tex.magFilter = THREE.LinearFilter
                tex.generateMipmaps = false
                tex.colorSpace = THREE.NoColorSpace
                created.push(tex)
                const img = tex.image as { width?: number; height?: number } | undefined
                const w = img?.width || 1080
                const h = img?.height || 1920
                resolve({ texture: tex, aspect: w / h })
              },
              undefined,
              reject,
            )
          }),
      ),
    )
      .then((loaded) => {
        if (active) {
          setTextures(loaded)
        } else {
          loaded.forEach((item) => item.texture.dispose())
        }
        continueRender(handle)
      })
      .catch(() => {
        continueRender(handle)
      })

    return () => {
      active = false
      created.forEach((tex) => tex.dispose())
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filesKey])

  if (!textures || textures.length === 0) {
    return null
  }

  return (
    <ThreeCanvas
      width={props.width}
      height={props.height}
      orthographic
      camera={{ position: [0, 0, 1], zoom: 1 }}
      gl={{
        antialias: true,
        preserveDrawingBuffer: true,
        toneMapping: THREE.NoToneMapping,
      }}
    >
      <DualShotQuad
        textures={textures}
        canvasAspect={props.width / props.height}
        props={props}
      />
    </ThreeCanvas>
  )
}
