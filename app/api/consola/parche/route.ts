// El parche de la consola, de ida y de vuelta: {cadena} → el texto, {texto} → la cadena. Lo lee y lo escribe el motor
// (`montaje.py parche -`): una sola gramática.
import {spawn} from 'node:child_process';
import {RAIZ} from '@/lib/proyectos';
import {PYTHON} from '@/lib/consola';

export const dynamic = 'force-dynamic';

export async function POST(req: Request) {
  const p = (await req.json()) as {texto?: unknown; cadena?: unknown};
  const deTexto = typeof p.texto === 'string';
  const entra = deTexto ? (p.texto as string) : JSON.stringify(p.cadena ?? null);
  if (entra.length > 200_000) return new Response('el parche es demasiado largo', {status: 400});
  const hijo = spawn(PYTHON, ['montaje.py', 'parche', '-', ...(deTexto ? ['--json'] : [])], {
    cwd: RAIZ,
    env: {...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1'},
  });
  let sale = '';
  let mal = '';
  hijo.stdout.on('data', (d: Buffer) => (sale += d.toString('utf-8')));
  hijo.stderr.on('data', (d: Buffer) => (mal += d.toString('utf-8')));
  const codigo = await new Promise<number>((ok) => {
    hijo.on('error', () => ok(-1));
    hijo.on('close', (c) => ok(c ?? -1));
    // Si el motor termina antes de leer todo, escribir falla: el código de salida ya dice qué pasó.
    hijo.stdin.on('error', () => undefined);
    hijo.stdin.end(entra);
  });
  if (codigo !== 0) return new Response(mal.trim().replace(/^montaje: /, '') || 'el motor no contestó', {status: 400});
  return deTexto ? new Response(sale, {headers: {'Content-Type': 'application/json'}}) : new Response(sale, {headers: {'Content-Type': 'text/plain; charset=utf-8'}});
}
