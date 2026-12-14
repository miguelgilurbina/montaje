# La marca y la interfaz

Montar es cortar y empalmar. La marca es la palabra cortada y vuelta a pegar con un desfase; dentro del corte corre
la franja de barras de color, la que sirve para calibrar. En la interfaz nada decora: lo que se ve mide, calibra o
dice qué está pasando.

Elegida por Miguel el 2026-11-24 entre siete direcciones (la «E · El empalme con carta»). El manual completo, con sus
fichas y sus vistas, es una página privada de Miguel; lo que el repo necesita para construir está aquí.

## La marca

- MONTAJE en **Big Shoulders** negra (900), mayúsculas, en contornos: no depende de que la letra esté instalada.
- Se corta por la mitad de la altura de las mayúsculas. La mitad de arriba se corre a la derecha 0,11 de esa altura;
  entre las dos mitades queda un hueco de 0,08.
- Por el hueco corre **la franja**: las siete barras de la carta al 75 %, en valores de estudio (180 y 16), en el orden
  de la carta, y **sólo dentro de las letras**.
- La M sola es el isotipo. Debajo de 32 px se dibuja con bloques (`marca/isotipo-chico.svg`, también el ícono del panel).
- No: la franja de fondo o de separador, el desfase hacia la izquierda, la franja de un color, efectos de la mesa
  sobre la marca fija.

`python montaje.py identidad` la dibuja desde `fuentes/big-shoulders/` y escribe `marca/*.svg`, `app/icon.svg` y
`components/marca-trazos.ts` (lo que usa `components/Marca.tsx`). Las proporciones están en `py/montaje/identidad.py`
(no confundir con `py/montaje/marca.py`, que pone el logo de Curiana Radio dentro de los videos).

## La sala

La interfaz es gris neutro, sin tinte: alrededor de una imagen que se juzga, el fondo no puede teñir el color.

| Token | Valor | Para |
|---|---|---|
| `sala-hondo` | `#0a0a0a` | el rack, el marco del video, la caja de la muestra |
| `sala` | `#101010` | la página |
| `sala-panel` | `#171717` | módulos, tarjetas |
| `sala-alto` | `#202020` | el cuerpo del dial, campos |
| `filete` / `filete-fuerte` | `#2a2a2a` / `#707070` | divisiones / bordes de controles (3:1) |
| `texto` / `texto-2` / `dato` | `#ececec` / `#b4b4b4` / `#8a8a8a` | lo principal / lo secundario / los números chicos |
| `foco` | `#ececec` | el anillo de foco, 2 px separado 2 px |
| `al-aire` | `#ec3a2e` | sólo lo que se está grabando, siempre con su palabra |

Están en `app/globals.css`, al principio. Los cortes son rectos: botones, chips y veredicto sin esquinas redondas;
sólo el dial y el LED son redondos. Sin sombras.

## Los siete mundos

Cada aparato del motor pertenece a un mundo, y cada mundo tiene la barra de la franja que le toca. Ese color marca el
arco del dial, el LED del módulo y el sello de una tarjeta; **nunca es color de texto**. Un aparato nuevo entra en uno
de los siete: no hay octavo color. El reparto está en `lib/mundos.ts` y una prueba lo compara con el motor.

| Mundo | Barra | Aparatos |
|---|---|---|
| la señal | gris | cinta, antena, pantalla, casetera, tbc, osd |
| la película | amarillo | pelicula, rollo, tinte, proyector, juguete |
| la cámara | cian | camara, sensor, compresion |
| la consola | verde | consola, cruce, iman, realimentacion, colorizador, relieve |
| la luz | magenta | lente, color, cinetico |
| el papel | rojo | imprenta, placa, copia |
| el aire | azul | radiofoto, dial, osciloscopio, satelite, hell, cascada |

## La letra

Tres voces, las tres libres (OFL) y guardadas en `fuentes/`, así el panel no carga nada de internet:

- **Big Shoulders**, la marca: títulos de pieza y el encabezado de cada página, en mayúsculas. Grita poco y corto.
- **Instrument Sans**, el texto: todo lo que se lee.
- **Martian Mono**, el dato: lo que se mide (valores, tiempos, el código de tiempo `00:00:12:04`) y la serigrafía de
  los módulos, en mayúsculas.

## La voz

En español, frases cortas con el verbo adelante («Renderizar», «Guardar sesión»). Cada cosa con su nombre del oficio
(`GLOSARIO.md`). El veredicto se dice siempre igual, con forma y palabra: **● sí**, **◐ a medias**, **○ no**; nunca
con verde y rojo. Sin rayas largas, sin emoji, sin signos de exclamación.
