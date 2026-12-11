# 41 · La presentación de montaje: el guion

Miguel eligió en tarjetas (2026-12-09) «La mesa primero, 75 s»: abre con la imagen pasando por los aparatos (lo que
engancha), después la consola, el pedido al agente, la galería de transiciones, la galería de veredictos y el cartón.
Suena música escrita en código más el ruido propio de cada aparato, y se lee sin sonido con rótulos (en español; la
versión en inglés sale del mismo armado con `--idioma en`).

A 120 BPM un compás son dos segundos; cada escena dura compases enteros y la música tiene una sección por escena
(`componer.forma` en proyecto.json), así cada corte de escena cae en un «uno» y la mayoría entra con un golpe.

| Compases | Segundos | Escena | Lo que pasa | Suena |
|---|---|---|---|---|
| 1–2 | 0–4 | La sintonía | la antena en nieve, el dial busca y se asienta en el 88.8, y la imagen se aclara en el tubo | el aire, el dial y el parlante; un acorde |
| 3–4 | 4–8 | La marca | MONTAJE se empalma: la mitad de abajo entra por la izquierda, la de arriba por la derecha, y la franja corre por el corte; debajo, «primera versión · 0.1.0» | golpe; bajo y arpegio |
| 5–12 | 8–24 | Galería de filtros | una sola toma (la 149) por ocho aparatos, un compás cada uno, con su sello y su nombre: la cámara de los 90, el Super 8 de la familia, el celular de 2006, la fotocopia, la antena lejana, el colorizador de tintas, la película desteñida y el Super 8 escaneado | golpe; la banda entera y el sonido de cada aparato |
| 13–18 | 24–36 | Edición a mano | la consola de verdad: el dial del tracking sube y baja con el video corriendo y la cinta se rompe y se arregla; en el plano de cerca, bajo el dial, se encienden los tres pasos (eliges un aparato, giras su dial, el cambio queda grabado) | golpe; sin bombo, la cinta se oye |
| 19–24 | 36–48 | O se lo pides | el pedido en español, la galería que responde con un estilo aprobado (la cinta gastada), el comando y el resultado sobre la toma 063 | sin bombo |
| 25–29 | 48–58 | Galería de transiciones | una toma por cada transición aprobada de la ronda del motor (cortina, iris, empuje, destello, llegar desde cerca), cada tres golpes, con su nombre; las dibuja Planos.tsx, el mismo código del motor | golpe; la banda entera |
| 30–33 | 58–66 | La galería | de cerca en una tarjeta a dieciséis estilos a la vez, cada uno con su veredicto (también los «a medias» y un «no») | la banda entera |
| 34–37 | 66–74 | El cartón | la marca, qué es («Edita video con un agente de IA, en español»), qué recrea, «Código abierto · corre en tu computador» y la dirección del repo | golpe; cierra en la tónica |

## Lo que decidió Miguel en el armado (2026-12-09 y 2026-12-10)

- Los ocho filtros sobre una misma toma, la 149, y cuáles y en qué orden, elegidos en una página entre los 46 estilos
  de aparatos aprobados (salieron el imán y el destello de sol, entraron la película desteñida y el Super 8 escaneado).
- La toma del agente: la 063 en lugar del loro.
- Los títulos: «Galería de filtros» (sin «una imagen»), «Edición a mano» explicada con sus pasos, y la galería de
  transiciones en lugar de «Al pulso».

## Lo que queda abierto

- Si «La galería» (la de los veredictos) cambia de nombre, ahora que hay una galería de filtros y una de transiciones.
- El corte vertical (9:16) para redes, desde el mismo armado.
