# 41 · La presentación de montaje

**Fecha:** 2026-12-09

## Idea

Miguel, el 2026-12-09: «llegó el momento, necesitamos dejar todo listo para empezar a promocionar el repo con lo que
hay, usando la identidad que le hemos desarrollado […] Además lo más importante hacer un video de presentación de
montaje.»

Eligió en tarjetas la estructura «La mesa primero» (unos 75 s), la música escrita en código con el sonido de los
aparatos, y su archivo de midjourney.com como material. El orden, escena por escena, está en `GUION.md`.

El video se hace con montaje mismo y sirve de ejemplo: la música la compone `componer` con una `forma` (nueva: una
sección por escena), las imágenes pasan por la mesa (`analogo`, cadenas de la galería), y la composición
`Presentacion` de Remotion (`src/presentacion/`) junta todo y dibuja la interfaz con los componentes del panel (el
`Dial` de la consola y la `Tira` de la canción) y la marca que se empalma.

## Material

- **Imágenes:** clips de video de Miguel hechos en Midjourney, de su archivo de midjourney.com (los bajó él; `traer.py`
  los nombra por escena). La galería de filtros pasa una sola toma, la 149, por los ocho aparatos que él eligió entre
  los aprobados; el agente trabaja sobre la 063.
- **Música:** compuesta en código para este video (`componer`, la menor, 120 BPM, 37 compases): sin derechos de nadie.
- **Sonido:** el de cada aparato de la mesa (`ruidos.py`), bajo la música.
- **La consola:** una captura del panel de verdad (`/consola?sesion=presentacion-41`, a doble densidad); encima, el
  render del motor donde va la imagen y el dial del panel girando con lo grabado. Se tapan la lista de renders (nombra
  otros proyectos) y el botón de Next en desarrollo.

## Cómo se arma

    python proyectos/41-presentacion-de-montaje/armar.py partes     # la música y lo que hace la mesa (unos minutos)
    python proyectos/41-presentacion-de-montaje/armar.py consola    # la sesión y la captura (con el panel corriendo)
    python proyectos/41-presentacion-de-montaje/armar.py video      # → <medios>/41-…/render/presentacion-es.mp4
    python proyectos/41-presentacion-de-montaje/armar.py video --idioma en

Cambios en el motor que salieron de aquí:

- `componer` acepta `forma` (secciones en compases, con sus capas y un golpe de entrada); sin `forma` escribe
  exactamente lo mismo que antes (comparado muestra a muestra con el proyecto 11).
- `musica` no se cae cuando la canción empieza justo en un golpe (el golpe extendido hacia atrás quedaba en −0,01 s).
- La consola abre una sesión guardada desde la dirección: `/consola?sesion=<nombre>`.
- La `Tira` acepta un ancho fijo (en un video no hay ventana que medir).
- `remotion.config.ts` resuelve `@/` como el panel, para que una composición use sus componentes.
- La galería de transiciones dibuja sus tomas con `Planos` (`src/Planos.tsx`), las mismas transiciones del motor, y
  las elige con la ronda (`transiciones.elegir`): las de siempre menos las que Miguel rechazó.

## Lo que midió Claude (que no oye)

- La música: el análisis encuentra los golpes de entrada de cada sección donde están (4, 8, 24, 48 y 66 s). Lee el
  tempo en 117,45 en vez de 120 y el «uno» corrido medio segundo: por eso las escenas cortan con la rejilla exacta con
  que se compuso, no la detectada.
- El render (2026-12-10): 74 s a 1920 × 1080, el sonido llevado a −14 LUFS y −1 dBTP; la hoja de contacto muestra las
  ocho escenas en orden.

## Lo que dijo Miguel

- «lo más importante hacer un video de presentación de montaje.»
- Al primer borrador en el panel (2026-12-09): «Me gustó, pero hay que saber elegir un poco mejor los videos y hay un
  poco de falta de claridad de repente en ciertas partes, pero creo que estamos en un buen lugar.» Del cierre: «sale
  local, MIT, alfa, hay como unos subtextos que no los entiendo». El cartón pasó a decirlo en palabras («Código
  abierto · corre en tu computador») y la marca a «primera versión · 0.1.0».
- Eligió en tarjetas una sola toma para los ocho filtros, la 149, y después los ocho y su orden en una página con los
  46 aprobados (salieron el imán y el destello de sol).
- «hay que cambiar el video usado en la cinta gastada»: el loro del agente se cambió por la 063, que eligió él.
- «sin "una imagen" sólo "Galería de filtros" luego expliquemos mejor el panel para edición manual con los dials, y
  finalmente en vez de "Al Pulso" que sea también una muestra con los tipos de transiciones que también tenemos», y
  después: «la galería de transiciones».
- Al ver esa versión en el panel (2026-12-10): «perfecto, rendericemos entonces.»

## Veredicto

La versión del panel, aprobada para renderizar el 2026-12-10 («perfecto, rendericemos entonces»); el render, por ver.
