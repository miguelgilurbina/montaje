import {MARCA} from '@/components/marca-trazos';

/**
 * La marca en video, como dice el Manual de montaje («Movimiento»): la mitad de abajo está, la de arriba llega dos
 * cuadros tarde y se clava en su desfase (en el golpe de la música: la escena empieza en el «uno»), y la franja
 * parpadea una vez al clavarse. No hay otra animación de la marca. Misma geometría que `components/Marca.tsx` (los
 * trazos de `python montaje.py identidad`); con `cuadro` alto ya está armada y quieta.
 */
export function MarcaAnimada({cuadro, alto, id = 'mv'}: {cuadro: number; alto: number; id?: string}) {
  const g = MARCA;
  const [x, y, w, h] = g.vista;
  const medio = g.desfase / 2;
  const arriba = cuadro >= 2;
  // Se clava: el cuadro en que llega todavía viene un poco corrida, al siguiente ya está en su lugar.
  const corrida = cuadro === 2 ? g.desfase * 0.6 : 0;
  // La franja aparece al clavarse y parpadea una vez (se apaga un cuadro).
  const franja = arriba && cuadro !== 5;
  return (
    <svg viewBox={`${x} ${y} ${w} ${h}`} height={alto} width={(alto * w) / h} style={{display: 'block', overflow: 'visible'}}>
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
      <g fill="var(--texto)">
        {arriba ? (
          <g clipPath={`url(#${id}ar)`}>
            <use href={`#${id}l`} transform={`translate(${g.desfase + corrida} 0)`} />
          </g>
        ) : null}
        <g clipPath={`url(#${id}ab)`}>
          <use href={`#${id}l`} />
        </g>
      </g>
      {franja ? (
        <g clipPath={`url(#${id}le)`}>
          {g.barras.map((b) => (
            <rect key={b.x} x={b.x} y={g.corteArriba} width={b.ancho + 0.5} height={g.corteAbajo - g.corteArriba} fill={b.color} />
          ))}
        </g>
      ) : null}
    </svg>
  );
}
