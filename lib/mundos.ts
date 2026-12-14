/**
 * Los siete mundos de aparatos del Manual de montaje: cada uno toma la barra de la franja que le toca, en el orden de
 * la carta. El color marca (el arco del dial, el LED del módulo, el sello de una tarjeta); nunca es color de texto.
 * Un aparato nuevo entra en uno de los siete: no hay octavo color.
 */
export const MUNDOS = ['senal', 'pelicula', 'camara', 'consola', 'luz', 'papel', 'aire'] as const;
export type Mundo = (typeof MUNDOS)[number];

export const NOMBRE_MUNDO: Record<Mundo, string> = {
  senal: 'la señal',
  pelicula: 'la película',
  camara: 'la cámara',
  consola: 'la consola',
  luz: 'la luz',
  papel: 'el papel',
  aire: 'el aire',
};

const DE: Record<string, Mundo> = {
  cinta: 'senal', antena: 'senal', pantalla: 'senal', casetera: 'senal', tbc: 'senal', osd: 'senal', teletexto: 'senal',
  vitrina: 'senal', lectura: 'senal',
  pelicula: 'pelicula', rollo: 'pelicula', tinte: 'pelicula', proyector: 'pelicula', juguete: 'pelicula',
  camara: 'camara', sensor: 'camara', compresion: 'camara', vigilancia: 'camara', regrabado: 'camara', camarita: 'camara',
  consola: 'consola', cruce: 'consola', iman: 'consola', realimentacion: 'consola', colorizador: 'consola', relieve: 'consola',
  maqueta: 'camara', mano: 'camara',
  oscilador: 'consola', pliegue: 'consola', contorno: 'consola', tiempo: 'consola', otra: 'consola', orden: 'consola',
  ventana: 'consola', reaccion: 'consola',
  desplazar: 'luz', lente: 'luz', color: 'luz', cinetico: 'luz', tablero: 'luz', cristal: 'luz', sombra: 'luz', buceo: 'luz',
  haz: 'luz',
  imprenta: 'papel', placa: 'papel', copia: 'papel', letras: 'papel', escaner: 'papel', grabado: 'papel', estencil: 'papel',
  afiche: 'papel', multigrafo: 'papel', recorte: 'papel', picado: 'papel', coloreada: 'papel', autocromo: 'papel',
  lluvia: 'aire', nipkow: 'aire', vectores: 'aire',
  radiofoto: 'aire', dial: 'aire', osciloscopio: 'aire', satelite: 'aire', hell: 'aire', cascada: 'aire',
};

/** El mundo de un aparato del motor (los que no están en la lista caen en la señal). */
export function mundoDe(aparato: string): Mundo {
  return DE[aparato] ?? 'senal';
}

/** El color de un aparato como variable CSS, para `--mundo`. */
export function colorDe(aparato: string): string {
  return `var(--mundo-${mundoDe(aparato)})`;
}

/** Los aparatos que conoce el mapa (para la prueba que compara con el motor). */
export const APARATOS_CON_MUNDO = Object.keys(DE);
