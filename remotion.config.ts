import path from 'node:path';
import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
// `@/` es la raíz del repo, como en el panel (tsconfig.json): así una composición puede dibujar con los componentes
// del panel (la presentación usa el dial de la consola y la tira de la canción).
Config.overrideWebpackConfig((c) => ({
  ...c,
  resolve: {...c.resolve, alias: {...(c.resolve?.alias ?? {}), '@': path.resolve(process.cwd())}},
}));
