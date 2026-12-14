import type React from 'react';
import {mundoDe} from '@/lib/mundos';

/**
 * La sala del Manual de montaje dentro de un video. Los valores son los de `app/globals.css` (MARCA.md): el panel los
 * lee de ahí y Remotion no carga esa hoja (cambiaría el dibujo de las otras composiciones), así que se repiten aquí.
 * Si cambian allá, aquí también.
 */
export const VARIABLES = {
  '--sala-hondo': '#0a0a0a',
  '--sala': '#101010',
  '--sala-panel': '#171717',
  '--sala-alto': '#202020',
  '--filete': '#2a2a2a',
  '--filete-fuerte': '#707070',
  '--texto': '#ececec',
  '--texto-2': '#b4b4b4',
  '--dato': '#8a8a8a',
  '--sobre-texto': '#101010',
  '--foco': '#ececec',
  '--al-aire': '#ec3a2e',
  '--mundo-senal': '#b4b4b4',
  '--mundo-pelicula': '#b4b410',
  '--mundo-camara': '#10b4b4',
  '--mundo-consola': '#10b410',
  '--mundo-luz': '#b410b4',
  '--mundo-papel': '#e0453a',
  '--mundo-aire': '#5b6cff',
  '--font-marca': "'Big Shoulders', 'Arial Narrow', sans-serif",
  '--font-texto': "'Instrument Sans', system-ui, sans-serif",
  '--font-dato': "'Martian Mono', ui-monospace, Consolas, monospace",
} as React.CSSProperties;

export const FAMILIAS = ['Big Shoulders', 'Instrument Sans', 'Martian Mono'];

/** El color de un aparato: el de su mundo (marca, nunca texto). */
export const colorAparato = (aparato: string) => `var(--mundo-${mundoDe(aparato)})`;

/** Las reglas del panel que usan los componentes que el video dibuja (el dial y la tira), copiadas de globals.css. */
export const CSS = `
.dial { display: flex; flex-direction: column; align-items: center; gap: 1px; padding: 2px 0 4px; }
.dial-pista { fill: none; stroke: var(--filete-fuerte); stroke-width: 3; stroke-linecap: butt; }
.dial-lleno { fill: none; stroke: var(--mundo, var(--mundo-senal)); stroke-width: 3; stroke-linecap: butt; }
.dial.tocada .dial-lleno { stroke: var(--texto); }
.dial-marca { fill: var(--filete-fuerte); }
.dial-cuerpo { fill: var(--sala-alto); stroke: var(--filete-fuerte); stroke-width: 1; }
.dial-aguja { stroke: var(--texto); stroke-width: 2.2; stroke-linecap: round; }
.dial-grabada { fill: var(--al-aire); }
.dial-nombre { font-size: 11px; color: var(--texto-2); text-align: center; line-height: 1.15; max-width: 76px; }
.dial-valor { font-family: var(--font-dato); font-size: 10.5px; color: var(--dato); max-width: 76px; white-space: nowrap; }
.tira { width: 100%; border: 1px solid var(--filete); border-radius: 4px; overflow: hidden; }
`;
