import type {Musica} from '@/lib/proyectos';
import type {Plano} from '../tipos';

/** Lo que `proyectos/41-presentacion-de-montaje/armar.py` le pasa a la composición `Presentacion`. */

export type Pieza = {archivo: string; nombre: string; estado: string; aparatos: string[]};

export type Rect = [number, number, number, number];

export type Escena =
  | {tipo: 'video'; compases: number; archivo: string; volumen?: number}
  | {tipo: 'marca'; compases: number; version?: string}
  | {tipo: 'aparatos'; compases: number; rotulo: string[]; calentar: number; piezas: Pieza[]}
  | {
      tipo: 'consola';
      compases: number;
      rotulo: string[];
      captura: string;
      calentar: number;
      video: string;
      /** Cajas en px de la captura a 1920 × 1080: la imagen, el dial que gira y el botón de grabar. */
      rects: {video: Rect; dial: Rect; grabar?: Rect; tapar?: Rect[]} | null;
      perilla: {paso: number; nombre: string; rango: [number, number]; puntos: [number, number][]};
      aparato: string;
      /** Los pasos de la edición a mano, que se encienden en el plano detalle: elegir, girar, queda grabado. */
      pasos?: string[];
    }
  | {tipo: 'agente'; compases: number; rotulo: string[]; pedido: string; cadena: string; estilo: Pieza; clip: string; frase: string}
  | {tipo: 'pulso'; compases: number; rotulo: string[]; clips: string[]}
  /** Una toma por transición, dibujadas con Planos.tsx; `nombres`: el de cada transición, desde la segunda toma. */
  | {tipo: 'transiciones'; compases: number; rotulo: string[]; planos: Plano[]; nombres: string[]}
  | {tipo: 'galeria'; compases: number; rotulo: string[]; piezas: Pieza[]}
  | {tipo: 'carton'; compases: number; lineas: string[]; repo: string};

export type PropsPresentacion = {
  /** En el panel: el prefijo de los medios (`/medios/41-…/.publico/`); en el render no va y sale de --public-dir. */
  base?: string;
  ancho: number;
  alto: number;
  fps: number;
  bpm: number;
  idioma: string;
  musica: string;
  analisis: Musica | null;
  veredicto: Record<string, string>;
  escenas: Escena[];
};

export const PRESENTACION_VACIA: PropsPresentacion = {
  ancho: 1920,
  alto: 1080,
  fps: 30,
  bpm: 120,
  idioma: 'es',
  musica: '',
  analisis: null,
  veredicto: {},
  escenas: [{tipo: 'marca', compases: 2}],
};

/** Cuadros por compás (4/4). */
export const cuadrosPorCompas = (fps: number, bpm: number) => Math.round((fps * 240) / bpm);
