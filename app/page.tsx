import Link from 'next/link';
import Marca from '@/components/Marca';
import {listar} from '@/lib/proyectos';
import paquete from '@/package.json';

export const dynamic = 'force-dynamic';

export default function Portada() {
  const proyectos = listar();
  return (
    <div className="portada">
      <h1>
        <Marca alto={56} className="portada-marca" />
      </h1>
      <p className="portada-version">v{paquete.version}</p>
      <section>
        <h2>Herramientas</h2>
        <Link href="/estilos" className="tarjeta">
          <b>estilos</b>
          el catálogo: cada edición con su receta, su muestra y lo que dijo Miguel
        </Link>
        <Link href="/consola" className="tarjeta">
          <b>consola</b>
          los diales: un video por los aparatos de la mesa, girando a mano y en vivo; lo que se graba lo renderiza el motor
        </Link>
        <Link href="/textos" className="tarjeta">
          <b>textos</b>
          la galería de letreros: títulos, frases, rótulos, subtítulos y créditos, en vivo y con tipografías libres
        </Link>
      </section>
      <section>
        <h2>Proyectos</h2>
        <p className="dato">Elige uno. El video se dibuja en el navegador, sin renderizar.</p>
        {proyectos.map((p) => (
          <Link key={p.nombre} href={`/p/${p.nombre}`} className="tarjeta">
            <b>{p.nombre}</b>
            {p.titulo}
            {p.tieneTimeline ? null : <span className="dato"> · sin timeline</span>}
          </Link>
        ))}
      </section>
    </div>
  );
}
