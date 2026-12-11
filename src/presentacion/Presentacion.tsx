import type React from 'react';
import {AbsoluteFill, Audio, Sequence} from 'remotion';
import {useFuentes} from '../fuentes';
import {EscenaDe} from './escenas';
import {BaseMedios, useMedio} from './medio';
import {CSS, FAMILIAS, VARIABLES} from './sala';
import {cuadrosPorCompas, type PropsPresentacion} from './tipos';

/**
 * La presentación de montaje (experimento 41): las escenas una tras otra, cada una un número entero de compases de la
 * música compuesta, así los cortes caen en el «uno». La interfaz la dibujan los componentes del panel con los colores
 * de la sala (MARCA.md); lo que hace la mesa llega ya renderizado por el motor. Con `base`, se dibuja en el panel
 * (/presentacion) sin renderizar.
 */
export const Presentacion: React.FC<PropsPresentacion> = (p) => (
  <BaseMedios.Provider value={p.base ?? ''}>
    <Escenas {...p} />
  </BaseMedios.Provider>
);

function Escenas(p: PropsPresentacion) {
  useFuentes(FAMILIAS, Boolean(p.base));
  const medio = useMedio();
  const fpc = cuadrosPorCompas(p.fps, p.bpm);
  let desde = 0;
  return (
    <AbsoluteFill style={{...VARIABLES, background: 'var(--sala)', color: 'var(--texto)', fontFamily: 'var(--font-texto)'}}>
      <style>{CSS}</style>
      {p.escenas.map((e, i) => {
        const dura = e.compases * fpc;
        const inicio = desde;
        desde += dura;
        return (
          <Sequence key={i} from={inicio} durationInFrames={dura} name={e.tipo}>
            <EscenaDe e={e} c={{fpc, veredicto: p.veredicto, analisis: p.analisis, inicio: inicio / p.fps}} />
          </Sequence>
        );
      })}
      {p.musica ? <Audio src={medio(p.musica)} /> : null}
    </AbsoluteFill>
  );
}

export const duracionPresentacion = (p: PropsPresentacion) => Math.max(1, p.escenas.reduce((s, e) => s + e.compases, 0) * cuadrosPorCompas(p.fps, p.bpm));
