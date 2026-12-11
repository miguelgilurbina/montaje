import {createContext, useContext} from 'react';
import {staticFile} from 'remotion';

/**
 * De dónde salen los archivos de la presentación: en el render, de la carpeta pública (`staticFile`); en el panel, del
 * servidor de medios, con el prefijo que pone la página (como `base` en el timeline de Montaje.tsx).
 */
export const BaseMedios = createContext('');

export function useMedio(): (ruta: string) => string {
  const base = useContext(BaseMedios);
  return (ruta) => (base ? base + ruta.split('/').map(encodeURIComponent).join('/') : staticFile(ruta));
}
