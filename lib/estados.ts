/**
 * El estado de un estilo o un letrero se dice con forma y palabra (Manual de montaje): ● sí, ◐ a medias, ○ no.
 * Nunca con color: el color es de los mundos de aparatos.
 */
export const ROTULO_ESTADO: Record<string, string> = {
  aprobado: '● sí',
  'a medias': '◐ a medias',
  rechazado: '○ no',
  propuesta: '○ por juzgar',
};

export function rotuloEstado(estado: string): string {
  return ROTULO_ESTADO[estado] ?? estado;
}
