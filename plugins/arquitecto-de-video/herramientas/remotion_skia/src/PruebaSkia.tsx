// Prueba de Skia: un shader (efecto calculado pixel a pixel) animado con el numero de cuadro.
import {useMemo} from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {SkiaCanvas} from '@remotion/skia';
import {Fill, Shader, Skia} from '@shopify/react-native-skia';

const CODIGO = `
uniform float t;
uniform float2 res;
half4 main(float2 pos) {
  float2 uv = pos / res;
  float o = sin(uv.x * 9.0 + t * 1.6) * 0.5 + 0.5;
  float w = sin(uv.y * 7.0 - t * 2.2 + o * 3.0) * 0.5 + 0.5;
  float r = length(uv - float2(0.5, 0.5));
  float brillo = smoothstep(0.55, 0.0, r);
  return half4(0.05 + 0.35 * w * o, 0.12 + 0.6 * w * brillo + 0.1, 0.09 + 0.18 * o, 1.0);
}`;

export const PruebaSkia: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const efecto = useMemo(() => Skia.RuntimeEffect.Make(CODIGO), []);
  if (!efecto) {
    throw new Error('El shader de Skia no compilo');
  }
  const t = frame / fps;
  const entra = spring({frame, fps, config: {damping: 14}});
  const sale = interpolate(frame, [120, 150], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill>
      <SkiaCanvas width={width} height={height}>
        <Fill>
          <Shader source={efecto} uniforms={{t, res: [width, height]}} />
        </Fill>
      </SkiaCanvas>
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', fontFamily: 'Segoe UI, Arial, sans-serif'}}>
        <div style={{color: '#f4f1e8', fontSize: width * 0.06, fontWeight: 900, transform: `scale(${entra})`, opacity: sale}}>Skia en Remotion</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
