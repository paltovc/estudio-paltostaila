import {Composition} from 'remotion';
import {PruebaSkia} from './PruebaSkia';

export const Raiz: React.FC = () => {
  return (
    <>
      <Composition id="PruebaSkia" component={PruebaSkia} durationInFrames={150} fps={30} width={1920} height={1080} />
      <Composition id="PruebaSkiaVertical" component={PruebaSkia} durationInFrames={150} fps={30} width={1080} height={1920} />
    </>
  );
};
