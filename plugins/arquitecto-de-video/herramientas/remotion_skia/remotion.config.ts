// Configuracion del Remotion con Skia: mismas reglas que EstudioPaltostaila\remotion.
import {Config} from '@remotion/cli/config';
import {enableSkia} from '@remotion/skia/enable';

Config.overrideWebpackConfig((actual) => {
  const conSkia = enableSkia(actual);
  return {
    ...conSkia,
    resolve: {
      ...conSkia.resolve,
      alias: {
        ...conSkia.resolve?.alias,
        'react-native$': 'react-native-web', // en el navegador, React Native = react-native-web
      },
    },
  };
});
Config.setOverwriteOutput(false); // nunca pisar un render
Config.setCodec('h264');
Config.setPixelFormat('yuv420p');
Config.setColorSpace('bt709');
Config.setVideoImageFormat('jpeg');
Config.setChromiumOpenGlRenderer('angle'); // Skia va mucho mas rapido con la GPU

// Sin metadatos (regla T1 del estudio)
Config.overrideFfmpegCommand(({type, args}) => {
  if (type !== 'stitcher') {
    return args;
  }
  const salida: string[] = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '-metadata') {
      i++;
      continue;
    }
    salida.push(args[i]);
  }
  salida.splice(salida.length - 1, 0, '-map_metadata', '-1', '-map_chapters', '-1');
  return salida;
});
