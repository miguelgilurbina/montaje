// Lo que suena en una fuente (las bandas y los golpes), para que las clavijas se muevan en la vista previa con lo mismo
// que las va a mover en el render: lo oye el motor (`analogo --oir`).
import {execFile} from 'node:child_process';
import fs from 'node:fs';
import {RAIZ} from '@/lib/proyectos';
import {PYTHON, fuenteSegura} from '@/lib/consola';

export const dynamic = 'force-dynamic';

const guardados = new Map<string, string>();

export async function GET(req: Request) {
  const fuente = fuenteSegura(new URL(req.url).searchParams.get('fuente'));
  if (!fuente) return new Response('esa fuente no está en los medios', {status: 400});
  const clave = `${fuente}@${fs.statSync(fuente).mtimeMs}`;
  const hay = guardados.get(clave);
  if (hay) return new Response(hay, {headers: {'Content-Type': 'application/json'}});
  try {
    const json = await new Promise<string>((ok, mal) =>
      execFile(
        PYTHON,
        ['montaje.py', 'analogo', fuente, '--oir'],
        {cwd: RAIZ, env: {...process.env, PYTHONIOENCODING: 'utf-8'}, maxBuffer: 64 * 1024 * 1024},
        (err, stdout, stderr) => (err ? mal(new Error(stderr || err.message)) : ok(stdout)),
      ),
    );
    if (guardados.size > 12) guardados.clear();
    guardados.set(clave, json);
    return new Response(json, {headers: {'Content-Type': 'application/json'}});
  } catch (e) {
    return new Response(`el motor no pudo oír la fuente: ${(e as Error).message}`, {status: 500});
  }
}
