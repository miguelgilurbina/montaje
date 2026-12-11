// La presentación de montaje (experimento 41) en el panel, sin renderizar. Los datos los deja
// `python proyectos/41-presentacion-de-montaje/armar.py props [--idioma en]` en los medios.
import fs from 'node:fs';
import path from 'node:path';
import PanelPresentacion from '@/components/PanelPresentacion';
import {MEDIOS} from '@/lib/proyectos';
import type {PropsPresentacion} from '@/src/presentacion/tipos';

export const dynamic = 'force-dynamic';

export const metadata = {title: 'presentación · montaje'};

const CARPETA = '41-presentacion-de-montaje';

export default async function PaginaPresentacion({searchParams}: {searchParams: Promise<{idioma?: string}>}) {
  const idioma = (await searchParams).idioma === 'en' ? 'en' : 'es';
  const archivo = path.join(MEDIOS, CARPETA, `props-${idioma}.json`);
  if (!fs.existsSync(archivo)) {
    return (
      <main className="galeria">
        <h1>La presentación</h1>
        <p>
          Falta armarla: <code>python proyectos/41-presentacion-de-montaje/armar.py props{idioma === 'en' ? ' --idioma en' : ''}</code>
        </p>
      </main>
    );
  }
  const props = {...(JSON.parse(fs.readFileSync(archivo, 'utf-8')) as PropsPresentacion), base: `/medios/${CARPETA}/.publico/`};
  return <PanelPresentacion props={props} idioma={idioma} />;
}
