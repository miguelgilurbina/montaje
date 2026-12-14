'use client';

import {useId} from 'react';
import {EME, MARCA} from './marca-trazos';

type Props = {
  /** La palabra entera o la M sola. */
  forma?: 'palabra' | 'eme';
  /** Alto en px; el ancho sale de la proporción. */
  alto?: number;
  className?: string;
};

/**
 * La marca de montaje (Manual de montaje, dirección E): MONTAJE cortado y empalmado, con la franja de la carta
 * corriendo sólo dentro de las letras. Las letras toman `currentColor`; la franja no cambia nunca de color.
 * Los trazos los genera `python montaje.py identidad` en components/marca-trazos.ts.
 */
export default function Marca({forma = 'palabra', alto = 28, className}: Props) {
  const id = useId().replace(/:/g, '');
  const g = forma === 'eme' ? EME : MARCA;
  const [x, y, w, h] = g.vista;
  const medio = g.desfase / 2;
  return (
    <svg
      className={className}
      viewBox={`${x} ${y} ${w} ${h}`}
      height={alto}
      width={(alto * w) / h}
      role="img"
      aria-label="montaje"
      style={{display: 'block'}}
    >
      <defs>
        <path id={`${id}l`} d={g.d} />
        <clipPath id={`${id}ar`}>
          <rect x={x - w} y={y - h} width={3 * w} height={g.corteArriba - y + h} />
        </clipPath>
        <clipPath id={`${id}ab`}>
          <rect x={x - w} y={g.corteAbajo} width={3 * w} height={y + 2 * h - g.corteAbajo} />
        </clipPath>
        <clipPath id={`${id}le`}>
          <use href={`#${id}l`} transform={`translate(${medio} 0)`} />
        </clipPath>
      </defs>
      <g fill="currentColor">
        <g clipPath={`url(#${id}ar)`}>
          <use href={`#${id}l`} transform={`translate(${g.desfase} 0)`} />
        </g>
        <g clipPath={`url(#${id}ab)`}>
          <use href={`#${id}l`} />
        </g>
      </g>
      <g clipPath={`url(#${id}le)`}>
        {g.barras.map((b) => (
          <rect key={b.x} x={b.x} y={g.corteArriba} width={b.ancho + 0.5} height={g.corteAbajo - g.corteArriba} fill={b.color} />
        ))}
      </g>
    </svg>
  );
}
