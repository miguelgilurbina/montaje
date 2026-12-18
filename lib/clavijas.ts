// Las clavijas en el navegador: lo que mueve una perilla por su cuenta, en la vista previa de la consola.
// Lo mismo que `valor` y `mover` del motor (py/montaje/clavijas.py): si cambia allá, cambia aquí (`test_clavijas.py`
// corre los dos y los compara).

export type Clavijas = Record<string, Record<string, number>>;
/** Lo que el motor oyó en la fuente (`analogo --oir`): las bandas cada `paso` segundos y los golpes. */
export type Sonido = {
  paso: number;
  bajo: number[];
  medio: number[];
  agudo: number[];
  volumen: number[];
  beats: number[] | null;
  primeros_tiempos: number[] | null;
  bpm: number | null;
};
export type Instante = {t: number; semilla: number; sonido: Sonido | null; brillo: number; tramo: number};

/** Lo que se puede conectar: su nombre, lo que hace y, si lleva, los segundos (o golpes) con que sale de fábrica. */
export const FUENTES: {nombre: string; que: string; valor?: number; minimo?: number; unidad?: string}[] = [
  {nombre: 'bajo', que: 'los graves de la fuente'},
  {nombre: 'medio', que: 'las voces y casi todo lo demás'},
  {nombre: 'agudo', que: 'los platillos, las eses'},
  {nombre: 'volumen', que: 'cuánto suena todo'},
  {nombre: 'golpe', que: 'sube en el golpe y se apaga', valor: 1, minimo: 1, unidad: 'golpes'},
  {nombre: 'turno', que: '0 y 1 por turnos, en el golpe', valor: 1, minimo: 1, unidad: 'golpes'},
  {nombre: 'compas', que: 'lo mismo, en el uno del compás'},
  {nombre: 'lento', que: 'un vaivén de 14 s'},
  {nombre: 'rapido', que: 'un vaivén de 2,2 s'},
  {nombre: 'vaiven', que: 'un vaivén a medida', valor: 8, minimo: 0.1, unidad: 's'},
  {nombre: 'azar', que: 'un valor nuevo cada tanto', valor: 2, minimo: 0.1, unidad: 's'},
  {nombre: 'brillo', que: 'la luz del cuadro que entra'},
  {nombre: 'tramo', que: 'de 0 al empezar a 1 al terminar'},
];
const VAIVENES = new Set(['lento', 'rapido', 'vaiven', 'azar']);
export const CON_SONIDO = new Set(['bajo', 'medio', 'agudo', 'volumen', 'golpe', 'turno', 'compas']);

/** «vaiven(8, triangulo)» → {nombre: 'vaiven', args: ['8', 'triangulo']}. */
export function partes(fuente: string): {nombre: string; args: string[]} {
  const m = /^\s*([a-zá-ú]+)\s*(?:\(([^()]*)\))?\s*$/.exec(fuente);
  if (!m) return {nombre: fuente, args: []};
  return {nombre: m[1], args: (m[2] ?? '').split(',').map((x) => x.trim()).filter(Boolean)};
}

function onda(forma: string, vueltas: number): number {
  const u = vueltas - Math.floor(vueltas);
  if (forma === 'triangulo') return u < 0.25 ? 4 * u : u < 0.75 ? 2 - 4 * u : 4 * u - 4;
  if (forma === 'sierra') return 2 * u - 1;
  if (forma === 'cuadrada') return u < 0.5 ? 1 : -1;
  return Math.sin(2 * Math.PI * u);
}

/** Un número entre −1 y 1 para el turno `n`, con cuentas de enteros de 32 bits (las mismas del motor). */
function dado(semilla: number, n: number): number {
  let x = (Math.imul(semilla, 374761393) + Math.imul(n, 668265263)) >>> 0;
  x = Math.imul(x ^ (x >>> 13), 1274126177) >>> 0;
  return (((x ^ (x >>> 16)) >>> 0) / 0xffffffff) * 2 - 1;
}

function desdeElGolpe(golpes: number[] | null, cada: number, t: number, periodo: number): number {
  if (!golpes?.length || !(periodo > 0)) return 0;
  let ultimo = -1;
  for (let i = 0; i < golpes.length && golpes[i] <= t + 1e-6; i += cada) ultimo = golpes[i];
  return ultimo < 0 ? 0 : Math.exp((-4.6 * (t - ultimo)) / periodo);
}

export function valorDe(fuente: string, {t, semilla, sonido, brillo, tramo}: Instante): number {
  const {nombre, args} = partes(fuente);
  switch (nombre) {
    case 'lento':
      return onda('seno', t / 14);
    case 'rapido':
      return onda('seno', t / 2.2);
    case 'vaiven':
      return onda(args[1] ?? 'seno', t / Number(args[0] ?? 8));
    case 'azar': {
      const cada = Number(args[0] ?? 2);
      const n = Math.floor(t / cada);
      let u = Math.min(1, (t / cada - n) / 0.4);
      u = u * u * (3 - 2 * u);
      const a = dado(semilla, n - 1);
      return a + (dado(semilla, n) - a) * u;
    }
    case 'golpe': {
      const cada = Number(args[0] ?? 1);
      return sonido?.bpm ? desdeElGolpe(sonido.beats, cada, t, (cada * 60) / sonido.bpm) : 0;
    }
    case 'turno': {
      let n = -1;
      for (const b of sonido?.beats ?? []) if (b <= t + 1e-6) n++;
      return Math.floor(Math.max(n, 0) / Number(args[0] ?? 1)) % 2;
    }
    case 'compas':
      return sonido?.bpm ? desdeElGolpe(sonido.primeros_tiempos, 1, t, 240 / sonido.bpm) : 0;
    case 'brillo':
      return brillo;
    case 'tramo':
      return tramo;
    case 'bajo':
    case 'medio':
    case 'agudo':
    case 'volumen': {
      const e = sonido?.[nombre];
      if (!sonido || !e?.length) return 0;
      const x = Math.min(Math.max(t / sonido.paso, 0), e.length - 1);
      const i = Math.floor(x);
      return e[i] + (e[Math.min(i + 1, e.length - 1)] - e[i]) * (x - i);
    }
    default:
      return 0;
  }
}

/** La perilla con lo que la mueve encima, sin salirse de su rango. */
export function movida(base: number | null, min: number, max: number, entero: boolean, mueven: Record<string, number>, ahora: Instante): number {
  let v = typeof base === 'number' ? base : min <= 0 && max >= 0 ? 0 : (min + max) / 2;
  for (const [fuente, cuanto] of Object.entries(mueven)) {
    v += cuanto * (VAIVENES.has(partes(fuente).nombre) ? 0.5 : 1) * (max - min) * valorDe(fuente, ahora);
  }
  v = Math.min(max, Math.max(min, v));
  return entero ? Math.floor(v + 0.5) : v;
}

export function pideSonido(todas: (Clavijas | undefined)[]): boolean {
  return todas.some((c) => Object.values(c ?? {}).some((m) => Object.keys(m).some((f) => CON_SONIDO.has(partes(f).nombre))));
}

export function pideBrillo(todas: (Clavijas | undefined)[]): boolean {
  return todas.some((c) => Object.values(c ?? {}).some((m) => Object.keys(m).some((f) => partes(f).nombre === 'brillo')));
}
