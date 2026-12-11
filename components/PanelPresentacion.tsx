'use client';

import {Player, type PlayerRef} from '@remotion/player';
import Link from 'next/link';
import {useRef} from 'react';
import Marca from '@/components/Marca';
import {duracionPresentacion, Presentacion} from '@/src/presentacion/Presentacion';
import {cuadrosPorCompas, type PropsPresentacion} from '@/src/presentacion/tipos';

const NOMBRE: Record<string, string> = {
  video: 'La sintonía',
  marca: 'La marca',
  aparatos: 'Galería de filtros',
  consola: 'Edición a mano',
  agente: 'O se lo pides',
  pulso: 'Al pulso',
  transiciones: 'Galería de transiciones',
  galeria: 'La galería',
  carton: 'El cartón',
};

const reloj = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

/** La presentación de montaje (experimento 41) dibujada en el panel, sin renderizar: lo que se ve es lo que sale. */
export default function PanelPresentacion({props, idioma}: {props: PropsPresentacion; idioma: string}) {
  const ref = useRef<PlayerRef | null>(null);
  const fpc = cuadrosPorCompas(props.fps, props.bpm);
  let compas = 0;
  const escenas = props.escenas.map((e, i) => {
    const desde = compas * fpc;
    compas += e.compases;
    return {i, tipo: e.tipo, desde, compases: e.compases};
  });
  return (
    <main className="galeria">
      <nav className="migas">
        <Link href="/">
          <Marca alto={14} className="migas-marca" />
        </Link>{' '}
        / presentación
      </nav>
      <h1>La presentación</h1>
      <p className="dato">
        El video del experimento 41, dibujado aquí sin renderizar. Cada escena dura compases enteros de la música ({props.bpm} BPM).{' '}
        <Link href="/presentacion">español</Link> · <Link href="/presentacion?idioma=en">inglés</Link>
        {idioma === 'en' ? ' (viendo el inglés)' : ''}
      </p>
      <div style={{display: 'flex', flexWrap: 'wrap', gap: 6, margin: '14px 0'}}>
        {escenas.map((e) => (
          <button
            key={e.i}
            type="button"
            onClick={() => {
              ref.current?.seekTo(e.desde);
              ref.current?.play();
            }}
          >
            <span className="dato">{reloj(e.desde / props.fps)}</span> {NOMBRE[e.tipo] ?? e.tipo}
          </button>
        ))}
      </div>
      <Player
        ref={ref}
        component={Presentacion}
        inputProps={props}
        durationInFrames={duracionPresentacion(props)}
        fps={props.fps}
        compositionWidth={props.ancho}
        compositionHeight={props.alto}
        controls
        clickToPlay
        spaceKeyToPlayOrPause
        style={{width: '100%', background: '#000'}}
        acknowledgeRemotionLicense
      />
    </main>
  );
}
