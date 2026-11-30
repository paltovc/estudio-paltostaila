// Skia necesita cargar su motor (WebAssembly) antes de registrar las composiciones.
import {LoadSkia} from '@shopify/react-native-skia/src/web';
import {registerRoot} from 'remotion';

(async () => {
  await LoadSkia();
  const {Raiz} = await import('./Raiz');
  registerRoot(Raiz);
})();
