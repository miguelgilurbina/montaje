import type React from 'react';
import {useContext} from 'react';
import {AbsoluteFill, Easing, Img, interpolate, Loop, OffthreadVideo, Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import Dial from '@/components/Dial';
import Tira from '@/components/Tira';
import type {Tipo} from '@/lib/consola-auto';
import type {Musica} from '@/lib/proyectos';
import {Planos} from '../Planos';
import type {Timeline} from '../tipos';
import {MarcaAnimada} from './MarcaAnimada';
import {BaseMedios, useMedio} from './medio';
import {colorAparato} from './sala';
import type {Escena, Pieza} from './tipos';

const fijo = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const cubrir: React.CSSProperties = {position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'};
const nada = () => {};
/** Lo que va sobre la imagen se apoya en una placa de la sala (sin sombras: MARCA.md). */
const PLACA: React.CSSProperties = {background: 'rgba(10, 10, 10, 0.84)', padding: '12px 16px'};
const SERIGRAFIA: React.CSSProperties = {
  fontFamily: 'var(--font-dato)',
  fontWeight: 600,
  letterSpacing: '0.08em',
  textTransform: 'uppercase',
};
// Los aparatos se llaman como en el motor; en pantalla, con sus tildes.
const TILDES: Record<string, string> = {camara: 'cámara', pelicula: 'película', compresion: 'compresión', iman: 'imán', optica: 'óptica'};
const nombreAparato = (a: string) => TILDES[a] ?? a;

type Ctx = {fpc: number; veredicto: Record<string, string>; analisis: Musica | null; inicio: number};

// ── Piezas comunes ──────────────────────────────────────────────────────────────────────────────────────────────────

/** El rótulo de una sección: grande sobre la imagen velada al entrar, y después chico en la esquina. La frase se queda
 *  abajo como subtítulo `sigue` cuadros más: en los dos segundos del rótulo no se alcanza a leer. `pie`: cuánto se
 *  separa el subtítulo del borde de abajo (en «Al pulso» va sobre la imagen, por encima de la tira). */
function Rotulo({titulo, frase, dura, sigue = 0, pie = 44}: {titulo: string[]; frase?: string; dura: number; sigue?: number; pie?: number}) {
  const f = useCurrentFrame();
  const entra = interpolate(f, [0, 10], [0, 1], {...fijo, easing: Easing.out(Easing.cubic)});
  const sale = interpolate(f, [dura - 8, dura], [1, 0], fijo);
  const etiqueta = interpolate(f, [dura - 4, dura + 6], [0, 1], fijo);
  const fin = dura + sigue;
  const sub = sigue > 0 ? Math.min(interpolate(f, [dura - 4, dura + 6], [0, 1], fijo), interpolate(f, [fin - 10, fin], [1, 0], fijo)) : 0;
  return (
    <>
      {f < dura ? (
        <AbsoluteFill style={{background: `rgba(10, 10, 10, ${0.8 * sale})`, justifyContent: 'center', paddingLeft: 140, paddingRight: 140}}>
          <div style={{opacity: entra * sale, transform: `translateY(${(1 - entra) * 26}px)`}}>
            {titulo.map((linea) => (
              <div key={linea} style={{fontFamily: 'var(--font-marca)', fontWeight: 800, fontSize: 156, lineHeight: 0.9, textTransform: 'uppercase', letterSpacing: '0.01em'}}>
                {linea}
              </div>
            ))}
            {frase ? <div style={{fontSize: 38, lineHeight: 1.3, color: 'var(--texto-2)', marginTop: 30, maxWidth: 1180}}>{frase}</div> : null}
          </div>
        </AbsoluteFill>
      ) : null}
      {f >= dura - 4 ? (
        <div style={{position: 'absolute', left: 60, top: 52, opacity: etiqueta, ...PLACA, ...SERIGRAFIA, fontSize: 20}}>{titulo.join(' ')}</div>
      ) : null}
      {frase && sub > 0 ? (
        <div style={{position: 'absolute', left: 0, right: 0, bottom: pie, display: 'flex', justifyContent: 'center', opacity: sub}}>
          <div style={{...PLACA, padding: '12px 24px', fontSize: 34, lineHeight: 1.25, maxWidth: 1640, textAlign: 'center'}}>{frase}</div>
        </div>
      ) : null}
    </>
  );
}

/** El sello de los aparatos de una cadena: la barra de su mundo y su nombre serigrafiado (como en la galería). */
function Sello({aparatos, tam = 15}: {aparatos: string[]; tam?: number}) {
  return (
    <div style={{display: 'flex', gap: tam * 1.2, flexWrap: 'wrap'}}>
      {aparatos.map((a, i) => (
        <span key={`${a}${i}`} style={{display: 'inline-flex', alignItems: 'center', gap: tam * 0.55}}>
          <span style={{width: tam * 1.5, height: Math.max(3, tam * 0.3), background: colorAparato(a)}} />
          <span style={{...SERIGRAFIA, fontSize: tam, color: 'var(--texto-2)'}}>{nombreAparato(a)}</span>
        </span>
      ))}
    </div>
  );
}

/** La etiqueta de una pieza sobre su imagen: su cadena, su nombre y su veredicto. */
function Etiqueta({p, veredicto, desde = 6, numero}: {p: Pieza; veredicto?: Record<string, string>; desde?: number; numero?: string}) {
  const f = useCurrentFrame();
  const e = interpolate(f, [desde, desde + 8], [0, 1], {...fijo, easing: Easing.out(Easing.cubic)});
  return (
    <>
      <div style={{position: 'absolute', left: 60, bottom: 56, opacity: e, transform: `translateX(${(1 - e) * -20}px)`, ...PLACA, padding: '16px 20px'}}>
        <Sello aparatos={p.aparatos} />
        <div style={{display: 'flex', alignItems: 'baseline', gap: 18, marginTop: 10}}>
          <span style={{fontSize: 46, fontWeight: 600, lineHeight: 1.05}}>{p.nombre}</span>
          {veredicto ? <span style={{fontFamily: 'var(--font-dato)', fontSize: 19, color: 'var(--texto-2)'}}>{veredicto[p.estado] ?? p.estado}</span> : null}
        </div>
      </div>
      {numero ? (
        <div style={{position: 'absolute', right: 60, top: 52, opacity: e, ...PLACA, fontFamily: 'var(--font-dato)', fontSize: 20, color: 'var(--texto-2)'}}>{numero}</div>
      ) : null}
    </>
  );
}

const dos = (n: number) => String(n).padStart(2, '0');

function valorEn(puntos: [number, number][], t: number): number {
  if (!puntos.length) return 0;
  if (t <= puntos[0][0]) return puntos[0][1];
  for (let i = 1; i < puntos.length; i++) {
    const [t1, v1] = puntos[i];
    const [t0, v0] = puntos[i - 1];
    if (t <= t1) return v0 + ((v1 - v0) * (t - t0)) / Math.max(1e-6, t1 - t0);
  }
  return puntos[puntos.length - 1][1];
}

// ── Las escenas ─────────────────────────────────────────────────────────────────────────────────────────────────────

function Video({e}: {e: Extract<Escena, {tipo: 'video'}>}) {
  const medio = useMedio();
  return (
    <AbsoluteFill style={{background: 'var(--sala-hondo)'}}>
      <OffthreadVideo src={medio(e.archivo)} volume={e.volumen ?? 1} style={cubrir} />
    </AbsoluteFill>
  );
}

function LaMarca({e}: {e: Extract<Escena, {tipo: 'marca'}>}) {
  const f = useCurrentFrame();
  const version = interpolate(f, [26, 38], [0, 1], fijo);
  return (
    <AbsoluteFill style={{background: 'var(--sala-hondo)', alignItems: 'center', justifyContent: 'center', gap: 46}}>
      <MarcaAnimada cuadro={f} alto={236} id="marca" />
      <div style={{...SERIGRAFIA, fontSize: 22, color: 'var(--dato)', opacity: version}}>{e.version ?? ''}</div>
    </AbsoluteFill>
  );
}

function Aparatos({e, c}: {e: Extract<Escena, {tipo: 'aparatos'}>; c: Ctx}) {
  const medio = useMedio();
  const {fps} = useVideoConfig();
  const dura = Math.round(c.fpc * 0.6);
  return (
    <AbsoluteFill style={{background: 'var(--sala-hondo)'}}>
      {e.piezas.map((p, i) => (
        <Sequence key={p.archivo} from={i * c.fpc} durationInFrames={c.fpc}>
          <OffthreadVideo src={medio(p.archivo)} startFrom={Math.round(e.calentar * fps)} volume={0.5} style={cubrir} />
          {/* Sin veredicto: el «sí» todavía no significa nada (lo explica la galería). */}
          <Etiqueta p={p} desde={i === 0 ? dura : 4} numero={`${dos(i + 1)} / ${dos(e.piezas.length)}`} />
        </Sequence>
      ))}
      <Rotulo titulo={e.rotulo} dura={dura} />
    </AbsoluteFill>
  );
}

function Consola({e, c}: {e: Extract<Escena, {tipo: 'consola'}>; c: Ctx}) {
  const medio = useMedio();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const total = e.compases * c.fpc;
  const t = f / fps;
  const {puntos, rango} = e.perilla;
  const valor = valorEn(puntos, t);
  const gira = Math.abs(valorEn(puntos, t + 0.12) - valorEn(puntos, t - 0.12)) > 0.012;
  const tipo: Tipo = {clase: 'numero', min: rango[0], max: rango[1], entero: false, bipolar: rango[0] < 0};
  const rects = e.rects;
  const video = rects?.video ?? [80, 200, 1100, 620];
  const dial = rects?.dial ?? [1400, 420, 120, 120];
  // La cámara se acerca despacio al espacio entre la imagen y el dial.
  const ox = (video[0] + video[2] + dial[0]) / 2;
  const oy = (Math.min(video[1], dial[1]) + Math.max(video[1] + video[3], dial[1] + dial[3])) / 2;
  const zoom = interpolate(f, [0, 2 * c.fpc], [1, 1.08], {...fijo, easing: Easing.inOut(Easing.quad)});
  const n = (valor - rango[0]) / (rango[1] - rango[0]);
  const cursor = interpolate(Number(gira), [0, 1], [0, 1]);
  const detalle = 2 * c.fpc;
  // El paso encendido: girando, el segundo; quieto, el primero hasta que gire por primera vez en el plano detalle, y
  // después el tercero (lo girado ya quedó grabado).
  let giro = false;
  for (let s = detalle / fps; s < t && !giro; s += 0.1) giro = Math.abs(valorEn(puntos, s + 0.12) - valorEn(puntos, s - 0.12)) > 0.012;
  const pasoVivo = gira ? 1 : giro ? 2 : 0;
  const dialDe = (escala: number) => (
    <div style={{transform: `scale(${escala})`, transformOrigin: 'top center', ['--mundo' as string]: colorAparato(e.aparato)}}>
      <Dial
        nombre={e.perilla.nombre}
        tipo={tipo}
        valor={valor}
        defecto={rango[0]}
        automatizada
        tocada={gira}
        aprendiendo={false}
        atada={false}
        onTocar={nada}
        onCambio={nada}
        onSoltar={nada}
        onAprender={nada}
      />
    </div>
  );
  return (
    <AbsoluteFill style={{background: 'var(--sala)'}}>
      {/* El plano detalle: la imagen grande y el dial de cerca, girando con lo grabado. */}
      <Sequence from={detalle}>
        <AbsoluteFill style={{background: 'var(--sala)'}}>
          <div style={{position: 'absolute', left: 60, top: 150, width: 1240, height: 780, background: '#000', border: '1px solid var(--filete)'}}>
            <OffthreadVideo
              src={medio(e.video)}
              startFrom={Math.round(e.calentar * fps) + detalle}
              volume={0.55}
              style={{...cubrir, objectFit: 'contain'}}
            />
          </div>
          <div style={{position: 'absolute', left: 1340, top: 150, width: 520, height: 780, background: 'var(--sala-panel)', border: '1px solid var(--filete)'}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '22px 26px', borderBottom: '1px solid var(--filete)'}}>
              <span style={{width: 16, height: 16, borderRadius: 8, background: colorAparato(e.aparato), boxShadow: `0 0 12px ${colorAparato(e.aparato)}`}} />
              <span style={{...SERIGRAFIA, fontSize: 22}}>{nombreAparato(e.aparato)}</span>
              <span style={{marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8, fontSize: 18, color: gira ? 'var(--texto)' : 'var(--dato)'}}>
                <span style={{width: 10, height: 10, borderRadius: 5, background: gira ? 'var(--al-aire)' : 'var(--filete-fuerte)'}} />
                {gira ? 'grabando' : 'grabado'}
              </span>
            </div>
            <div style={{position: 'absolute', left: 0, right: 0, top: 150, display: 'flex', justifyContent: 'center'}}>{dialDe(4.4)}</div>
            <svg
              width="44"
              height="60"
              viewBox="0 0 22 30"
              style={{position: 'absolute', left: 300, top: 250 - n * 120, opacity: cursor}}
            >
              <path d="M1 1 L1 23 L7 17.5 L11.5 28 L15 26.5 L10.5 16.5 L18.5 16.5 Z" fill="#ececec" stroke="#0a0a0a" strokeWidth="1.5" strokeLinejoin="round" />
            </svg>
            {/* Los pasos, abajo del dial: se enciende el que está pasando. */}
            <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, borderTop: '1px solid var(--filete)', padding: '22px 26px', display: 'flex', flexDirection: 'column', gap: 16}}>
              {(e.pasos ?? []).map((paso, i) => {
                const vivo = i === pasoVivo;
                return (
                  <div key={paso} style={{display: 'flex', alignItems: 'center', gap: 16, color: vivo ? 'var(--texto)' : 'var(--dato)'}}>
                    <span
                      style={{
                        flex: 'none',
                        width: 38,
                        height: 38,
                        borderRadius: 19,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontFamily: 'var(--font-dato)',
                        fontSize: 18,
                        background: vivo ? 'var(--al-aire)' : 'transparent',
                        border: `1px solid ${vivo ? 'var(--al-aire)' : 'var(--filete-fuerte)'}`,
                        color: vivo ? '#fff' : 'var(--dato)',
                      }}
                    >
                      {i + 1}
                    </span>
                    <span style={{fontSize: 27, lineHeight: 1.2, fontWeight: vivo ? 600 : 400}}>{paso}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </AbsoluteFill>
      </Sequence>
      <Sequence durationInFrames={detalle}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: `${ox}px ${oy}px`}}>
        {rects ? <Img src={medio(e.captura)} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} /> : null}
        {(rects?.tapar ?? []).map((r) => (
          <div key={r.join()} style={{position: 'absolute', left: r[0], top: r[1], width: r[2], height: r[3], background: 'var(--sala)'}} />
        ))}
        <div style={{position: 'absolute', left: video[0], top: video[1], width: video[2], height: video[3], background: '#000', overflow: 'hidden'}}>
          <OffthreadVideo src={medio(e.video)} startFrom={Math.round(e.calentar * fps)} volume={0.55} style={{...cubrir, objectFit: 'contain'}} />
        </div>
        <div
          style={{
            position: 'absolute',
            left: dial[0],
            top: dial[1],
            width: dial[2],
            height: dial[3],
            background: 'var(--sala-panel)',
            display: 'flex',
            justifyContent: 'center',
            ['--mundo' as string]: colorAparato(e.aparato),
          }}
        >
          <Dial
            nombre={e.perilla.nombre}
            tipo={tipo}
            valor={valor}
            defecto={rango[0]}
            automatizada
            tocada={gira}
            aprendiendo={false}
            atada={false}
            onTocar={nada}
            onCambio={nada}
            onSoltar={nada}
            onAprender={nada}
          />
        </div>
        {rects?.grabar && gira ? (
          <div
            style={{
              position: 'absolute',
              left: rects.grabar[0],
              top: rects.grabar[1],
              width: rects.grabar[2],
              height: rects.grabar[3],
              border: '1px solid var(--al-aire)',
              color: 'var(--texto)',
              background: 'var(--sala)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 6,
              fontSize: 14,
            }}
          >
            <span style={{width: 8, height: 8, borderRadius: 4, background: 'var(--al-aire)'}} />
            grabar
          </div>
        ) : null}
        {/* La mano: el cursor que arrastra el dial hacia arriba. */}
        <svg
          width="22"
          height="30"
          viewBox="0 0 22 30"
          style={{position: 'absolute', left: dial[0] + dial[2] / 2 + 8, top: dial[1] + 30 - n * 34, opacity: cursor}}
        >
          <path d="M1 1 L1 23 L7 17.5 L11.5 28 L15 26.5 L10.5 16.5 L18.5 16.5 Z" fill="#ececec" stroke="#0a0a0a" strokeWidth="1.5" strokeLinejoin="round" />
        </svg>
      </div>
      </Sequence>
      <Rotulo titulo={[e.rotulo[0]]} frase={e.rotulo[1]} dura={c.fpc} sigue={2 * c.fpc} />
    </AbsoluteFill>
  );
}

function Agente({e, c}: {e: Extract<Escena, {tipo: 'agente'}>; c: Ctx}) {
  const medio = useMedio();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t0 = c.fpc + 6;
  const escritas = Math.floor(interpolate(f, [t0, t0 + 54], [0, e.pedido.length], fijo));
  const linea = (k: number) => interpolate(f, [t0 + 66 + k * 9, t0 + 72 + k * 9], [0, 1], fijo);
  const clip = e.clip.length > 34 ? `${e.clip.slice(0, 30)}….mp4` : e.clip;
  // Como lo nombra el motor: «<entrada>-<cadena>.mp4».
  const salida = `${e.clip.replace(/\.mp4$/, '')}-${e.cadena}.mp4`;
  // Lo pedido y lo que salió, juntos: cuando termina el comando, el resultado entra al lado de la terminal; en el último
  // compás se agranda a la pantalla entera.
  const lado = 3 * c.fpc;
  const grande = 5 * c.fpc;
  const a = interpolate(f, [lado, lado + 14], [0, 1], {...fijo, easing: Easing.inOut(Easing.cubic)});
  const b = interpolate(f, [grande, grande + 12], [0, 1], {...fijo, easing: Easing.inOut(Easing.cubic)});
  const mezcla = (x: number, y: number, t: number) => x + (y - x) * t;
  const caja = [0, 1, 2, 3].map((k) => mezcla([1000, 200, 840, 473][k], [0, 0, 1920, 1080][k], b));
  const cursor = Math.floor(f / 15) % 2 === 0;
  // Con la terminal angosta, la letra baja para que el pedido y el comando entren sin cortarse.
  const mono: React.CSSProperties = {fontFamily: 'var(--font-dato)', fontSize: mezcla(31, 24, a), lineHeight: 1.6};
  return (
    <AbsoluteFill style={{background: 'var(--sala)'}}>
      <div
        style={{
          position: 'absolute',
          left: mezcla(140, 60, a),
          top: 150,
          width: mezcla(1640, 900, a),
          height: 780,
          overflow: 'hidden',
          background: 'var(--sala-hondo)',
          border: '1px solid var(--filete)',
        }}
      >
        <div style={{...SERIGRAFIA, fontSize: 14, color: 'var(--dato)', padding: '14px 26px', borderBottom: '1px solid var(--filete)'}}>montaje · terminal</div>
        <div style={{padding: '30px 40px', ...mono}}>
          <div>
            <span style={{color: 'var(--dato)'}}>› </span>
            {e.pedido.slice(0, escritas)}
            {escritas < e.pedido.length || f < t0 + 66 ? <span style={{opacity: cursor ? 1 : 0}}>▍</span> : null}
          </div>
          <div style={{height: 26}} />
          <div style={{opacity: linea(0), color: 'var(--texto-2)'}}>
            La galería tiene «{e.estilo.nombre}» · {c.veredicto[e.estilo.estado] ?? e.estilo.estado}
          </div>
          <div style={{opacity: linea(1), color: 'var(--dato)', fontFamily: 'var(--font-texto)', fontSize: mezcla(30, 23, a), lineHeight: 1.4, maxWidth: '100%', margin: '8px 0 0'}}>
            {e.frase}
          </div>
          <div style={{height: 26}} />
          <div style={{opacity: linea(3)}}>
            <span style={{color: 'var(--dato)'}}>$ </span>python montaje.py analogo {clip} --cadena {e.cadena}
          </div>
          <div style={{opacity: linea(5), color: 'var(--texto-2)'}}>→ {salida}</div>
        </div>
      </div>
      <Sequence from={lado}>
        <div style={{position: 'absolute', left: caja[0], top: caja[1], width: caja[2], height: caja[3], opacity: a, background: '#000', overflow: 'hidden'}}>
          <OffthreadVideo src={medio(e.estilo.archivo)} volume={0.6} style={cubrir} />
        </div>
        {b < 0.5 ? (
          <div style={{position: 'absolute', left: 1000, top: 200 + 473 + 18, width: 840, opacity: a * (1 - 2 * b), display: 'flex', flexDirection: 'column', gap: 10}}>
            <Sello aparatos={e.estilo.aparatos} />
            <div style={{display: 'flex', alignItems: 'baseline', gap: 16}}>
              <span style={{fontSize: 34, fontWeight: 600}}>{e.estilo.nombre}</span>
              <span style={{fontFamily: 'var(--font-dato)', fontSize: 18, color: 'var(--texto-2)'}}>{c.veredicto[e.estilo.estado] ?? e.estilo.estado}</span>
            </div>
          </div>
        ) : null}
      </Sequence>
      <Sequence from={grande}>
        <Etiqueta p={e.estilo} veredicto={c.veredicto} desde={10} />
      </Sequence>
      <Rotulo titulo={[e.rotulo[0]]} frase={e.rotulo[1]} dura={c.fpc} sigue={2 * c.fpc} />
    </AbsoluteFill>
  );
}

/** La canción de la escena, recortada y vuelta a contar desde cero (la tira la dibuja entera en su ancho). */
function tramo(m: Musica, desde: number, dura: number): Musica {
  const dentro = m.beats.map((b, i) => [b, i] as const).filter(([b]) => b >= desde - 1e-6 && b < desde + dura - 1e-6);
  return {
    ...m,
    duracion: dura,
    beats: dentro.map(([b]) => b - desde),
    energia: dentro.map(([, i]) => m.energia[i]),
    primeros_tiempos: m.primeros_tiempos.filter((b) => b >= desde - 1e-6 && b < desde + dura - 1e-6).map((b) => b - desde),
    secciones: [],
  };
}

function Pulso({e, c}: {e: Extract<Escena, {tipo: 'pulso'}>; c: Ctx}) {
  const medio = useMedio();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const golpe = c.fpc / 4;
  // Dos compases cortando cada dos golpes y el resto en cada golpe: el corte sube con la canción.
  const cortes: number[] = [];
  for (let k = 0; k < 4; k++) cortes.push(Math.round(k * 2 * golpe));
  for (let k = 0; cortes.length < e.clips.length && 2 * c.fpc + k * golpe < e.compases * c.fpc; k++) cortes.push(Math.round(2 * c.fpc + k * golpe));
  const total = e.compases * c.fpc;
  const musica = c.analisis ? tramo(c.analisis, c.inicio, total / fps) : null;
  const momentos = [
    {compas: 0, tipo: 'rafaga', compases: 2, por_compas: 2},
    {compas: 2, tipo: 'rafaga', compases: e.compases - 2, por_compas: 4},
  ];
  return (
    <AbsoluteFill style={{background: 'var(--sala)'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 760, overflow: 'hidden', background: '#000'}}>
        {cortes.map((ini, i) => (
          <Sequence key={ini} from={ini} durationInFrames={(cortes[i + 1] ?? total) - ini}>
            <OffthreadVideo src={medio(e.clips[i % e.clips.length])} muted style={cubrir} />
          </Sequence>
        ))}
      </div>
      {/* La tira del panel, de cerca (en un video a 1080 se ve chica a su tamaño). */}
      <div style={{position: 'absolute', left: 72, top: 786, width: 1776 / 1.45, transform: 'scale(1.45)', transformOrigin: '0 0'}}>
        <Tira
          musica={musica}
          duracion={total / fps}
          fps={fps}
          frame={f}
          momentos={momentos}
          salvapantallas={[]}
          seleccion={null}
          onBuscar={nada}
          onSeleccionar={nada}
          onAgregar={nada}
          onMover={nada}
          ancho={Math.round(1776 / 1.45)}
        />
        <div style={{display: 'flex', justifyContent: 'space-between', marginTop: 6, fontFamily: 'var(--font-dato)', fontSize: 11, color: 'var(--dato)'}}>
          <span>energía por golpe · compases · cortes</span>
          <span>{c.analisis ? `${c.analisis.bpm} BPM` : ''}</span>
        </div>
      </div>
      <Rotulo titulo={[e.rotulo[0]]} frase={e.rotulo[1]} dura={c.fpc} sigue={2 * c.fpc} pie={1080 - 760 + 24} />
    </AbsoluteFill>
  );
}

/**
 * La galería de transiciones: cada toma entra con una transición distinta, dibujada por Planos.tsx (las mismas que usa
 * el motor al cortar), y su nombre abajo como el de un aparato.
 */
function Transiciones({e, c}: {e: Extract<Escena, {tipo: 'transiciones'}>; c: Ctx}) {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const base = useContext(BaseMedios);
  const total = e.compases * c.fpc;
  const tl: Timeline = {version: 1, base: base || undefined, proyecto: 'presentacion', ancho: 1920, alto: 1080, fps, fondo: '#000000',
    duracion: total / fps, audio: null, capas: [], planos: e.planos};
  const n = e.planos.length - 1;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Planos tl={tl} frame={f} />
      {e.planos.slice(1).map((p, i) => (
        <Sequence key={p.id} from={p.ini} durationInFrames={(e.planos[i + 2]?.ini ?? total) - p.ini}>
          <Etiqueta p={{archivo: '', nombre: e.nombres[i] ?? '', estado: '', aparatos: []}} desde={4} numero={`${dos(i + 1)} / ${dos(n)}`} />
        </Sequence>
      ))}
      <Rotulo titulo={e.rotulo} dura={c.fpc} />
    </AbsoluteFill>
  );
}

function Galeria({e, c}: {e: Extract<Escena, {tipo: 'galeria'}>; c: Ctx}) {
  const medio = useMedio();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const W = 400;
  const H = 225;
  const PIE = 66;
  const HUECO = 20;
  const ancho = 4 * W + 3 * HUECO;
  const alto = 4 * (H + PIE) + 3 * HUECO;
  const total = e.compases * c.fpc;
  const a = interpolate(f, [8, c.fpc * 1.3], [0, 1], {...fijo, easing: Easing.inOut(Easing.cubic)});
  const escala = 2.3 + (1.06 - 2.3) * a;
  // De cerca en la primera tarjeta a la grilla, que después baja despacio hasta la última fila.
  const baja = interpolate(f, [c.fpc * 1.3, total], [0.36, 0.64], {...fijo, easing: Easing.inOut(Easing.quad)});
  const foco = {x: W / 2 + (ancho / 2 - W / 2) * a, y: (H + PIE) / 2 + (alto * baja - (H + PIE) / 2) * a};
  return (
    <AbsoluteFill style={{background: 'var(--sala)'}}>
      <div
        style={{
          position: 'absolute',
          left: 960 - foco.x * escala,
          top: 540 - foco.y * escala,
          width: ancho,
          height: alto,
          transform: `scale(${escala})`,
          transformOrigin: '0 0',
          display: 'grid',
          gridTemplateColumns: `repeat(4, ${W}px)`,
          gap: HUECO,
        }}
      >
        {e.piezas.map((p) => (
          <div key={p.archivo} style={{background: 'var(--sala-panel)', border: '1px solid var(--filete)'}}>
            <div style={{position: 'relative', width: W - 2, height: H, overflow: 'hidden', background: '#000'}}>
              <Loop durationInFrames={Math.round(3.2 * fps)}>
                <OffthreadVideo src={medio(p.archivo)} muted startFrom={6} style={cubrir} />
              </Loop>
            </div>
            <div style={{padding: '8px 12px', display: 'flex', flexDirection: 'column', gap: 5}}>
              <Sello aparatos={p.aparatos} tam={10} />
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
                <span style={{fontSize: 20, fontWeight: 600}}>{p.nombre}</span>
                <span style={{fontFamily: 'var(--font-dato)', fontSize: 15, color: 'var(--texto)'}}>{c.veredicto[p.estado] ?? p.estado}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      <Rotulo titulo={[e.rotulo[0]]} frase={e.rotulo[1]} dura={Math.round(c.fpc * 0.9)} sigue={2 * c.fpc} />
    </AbsoluteFill>
  );
}

function Carton({e, c}: {e: Extract<Escena, {tipo: 'carton'}>; c: Ctx}) {
  const f = useCurrentFrame();
  const total = e.compases * c.fpc;
  const entra = (k: number) => interpolate(f, [22 + k * 9, 32 + k * 9], [0, 1], fijo);
  const apaga = interpolate(f, [total - 24, total - 2], [1, 0], fijo);
  return (
    <AbsoluteFill style={{background: 'var(--sala-hondo)', alignItems: 'center', justifyContent: 'center', opacity: apaga}}>
      <MarcaAnimada cuadro={f} alto={176} id="carton" />
      <div style={{marginTop: 54, textAlign: 'center', display: 'flex', flexDirection: 'column', gap: 12}}>
        <div style={{fontSize: 46, fontWeight: 600, opacity: entra(0)}}>{e.lineas[0]}</div>
        <div style={{fontSize: 34, color: 'var(--texto-2)', opacity: entra(1)}}>{e.lineas[1]}</div>
        <div style={{...SERIGRAFIA, fontSize: 20, color: 'var(--dato)', marginTop: 14, opacity: entra(2)}}>{e.lineas[2]}</div>
      </div>
      <div style={{marginTop: 46, fontFamily: 'var(--font-dato)', fontSize: 30, padding: '14px 26px', border: '1px solid var(--filete-fuerte)', opacity: entra(3)}}>
        {e.repo}
      </div>
    </AbsoluteFill>
  );
}

export function EscenaDe({e, c}: {e: Escena; c: Ctx}) {
  switch (e.tipo) {
    case 'video':
      return <Video e={e} />;
    case 'marca':
      return <LaMarca e={e} />;
    case 'aparatos':
      return <Aparatos e={e} c={c} />;
    case 'consola':
      return <Consola e={e} c={c} />;
    case 'agente':
      return <Agente e={e} c={c} />;
    case 'pulso':
      return <Pulso e={e} c={c} />;
    case 'transiciones':
      return <Transiciones e={e} c={c} />;
    case 'galeria':
      return <Galeria e={e} c={c} />;
    case 'carton':
      return <Carton e={e} c={c} />;
  }
}
