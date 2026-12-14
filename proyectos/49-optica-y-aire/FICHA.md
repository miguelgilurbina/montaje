# 49 · Óptica y aire

**Fecha:** 2026-12-14

## Idea

Casi todos los aparatos de la mesa cambian con qué se filmó: una cinta, una película, una copia. Éstos cambian **dónde y
cuándo** pasa lo que se ve. La misma toma, detrás de un vidrio mojado, es una espera; con la sombra de un árbol encima,
una siesta; con una persiana y un carro que pasa, una noche. Es K5 de `PROPUESTAS.md`.

Los primeros efectos de lente le parecieron imperceptibles a Miguel. Éstos se notan sin explicarlos.

## Material

El banco del probador (La Añoranza). Además, cuadros y clips de la práctica, sobre todo las caras de piel oscura en
penumbra, que es donde un filtro de luz se equivoca. Todo en código.

## Lo que se hizo

Seis aparatos en **`py/montaje/intemperie.py`**:

- **`lluvia`**: el vidrio mojado.
  - Cada gota es una lente: adentro se ve la escena entera, chica y dada vuelta.
  - Las pesadas corren a tirones y se tragan a las que encuentran. Dejan gotitas y un camino limpio en el vaho.
  - El camino entero de una gota se escribe de una vez y cada cuadro lee en qué punto va. Por eso no hay que recordar
    nada ni simular desde el principio.
- **`sombra`**: la luz que pasa por algo antes de llegar.
  - `hojas`: bajo un árbol, cada hueco proyecta la imagen del sol. Se siembran los huecos y cada uno es un redondel.
    Encima, unas ramas bajas con forma de hoja. Todo se mece y hay ráfagas.
  - `palma`, `persiana` (con sus cordones y alguna tablilla más abierta) y `ventana`.
  - `faros`: cada tantos segundos pasa un carro y la sombra barre la escena, una vez para cada lado.
  - `cielo`: la sombra no cae sobre un cielo liso, que se reconoce a ojo.
- **`buceo`**: el fondo del mar. El agua se come el rojo, las redes de luz salen de doblar rayos parejos en una
  superficie con olas y contar cuántos llegan a cada lugar, y bajan los rayos.
- **`haz`**: la luz que entra por unas rendijas y se ve en el aire. El polvo sólo brilla cuando la cruza.
- **`maqueta`**: una franja nítida, lo demás abierto en redondeles, los colores subidos y el movimiento a saltitos.
- **`mano`**: el pulso, el paso y el barrido de cada movimiento. Gira la cámara con su perspectiva, no corre la foto.

**El sonido**, donde hay algo que se oye: la lluvia, con un toque por cada gota grande en el instante en que se ve caer;
el follaje, con la misma ráfaga que mueve las hojas; el carro, que pasa del mismo lado que su luz; y la canción oída
desde abajo del agua, con menos agudos cuanto más hondo.

**Ocho estilos:** `lluvia-en-el-vidrio`, `la-siesta-bajo-el-arbol`, `la-sombra-de-la-palma`, `los-faros-por-la-persiana`,
`el-fondo-del-mar`, `la-luz-que-entra`, `la-maqueta` y `camara-en-mano`.

Los que miraría primero: **la lluvia en el vidrio**, **los faros por la persiana** y **el fondo del mar**.

## Lo que midió Claude (que no oye)

**El movimiento**, sobre una foto fija y en 7 segundos seguidos: la luz media del cuadro no salta más de 0,2 (de 255) de
un cuadro al siguiente en la lluvia, las hojas, la palma, el mar y el haz. Con los faros, que es su gracia, salta 1,8 como
mucho: la luz del carro sube y baja en más de un segundo. Nada parpadea (una prueba lo cuida).

**Las caras.** En plena sombra, un gris claro se queda con el 21 % de su luz y uno tan oscuro como una cara en penumbra,
con el 57 %.

**El sonido**, contra la canción del banco: la lluvia suma 19 dB por debajo, el follaje entre 27 y 29 (en la ráfaga, 21) y
el carro llega a 13 por debajo cuando pasa. Bajo el agua los agudos pierden 34 dB y los medios 7. Caen unas 8 gotas
grandes por segundo, y cada toque está en el instante en que su gota aparece (es una prueba).

**Cuánto tarda** un cuadro a 720 p, por reloj y con el procesador repartido entre varios trabajos: en la vuelta más
despejada, entre 0,2 y 0,35 s; el fondo del mar, 0,5. En la más cargada la lluvia llegó a 1,6. La maqueta sólo trabaja
en 10 de cada 24 cuadros.

**La costura.** Los seis dan lo mismo, pixel por pixel, empezando desde el principio o desde la mitad.

## Lo que se corrigió mirando

- Los redondeles del sol, todos iguales, parecían luces fuera de foco y no un árbol. Faltaba que la copa fuera rala en
  unas partes y tupida en otras, dos alturas de hueco y las ramas bajas con forma.
- La primera sombra de palma era una mancha: las hojuelas se tapaban entre ellas. Menos hojuelas, más finas y más
  largas.
- Las gotas grandes se partían en pedazos: la irregularidad del vidrio pesaba más que la gota. Ahora crece con ella.
- Con el foco y el vaho altos, la cara de la cocinera se perdía detrás del vidrio. El estilo quedó con menos de los dos y
  con el foco que va y viene entre el vidrio y la escena.
- Bajo el agua, una cara de piel oscura se apagaba, porque toda su luz era roja. Se pasa a luz sin color antes de que el
  agua se coma el rojo, y lo más oscuro se levanta un poco. La sombra y el haz también bajan menos lo que ya estaba
  oscuro (una prueba lo cuida).
- Con `foco` en 0 la maqueta salía negra. Lo encontró la prueba de las perillas apagadas.

## Lo que no salió, o quedó afuera

- **El cielo.** La sombra de un árbol no cae en el cielo. La perilla `cielo` reconoce uno liso y azul o blanco; con nubes
  o de noche se equivoca, y una pared azul que llega hasta arriba del cuadro también la engaña.
- **Nada sabe de la profundidad.** La persiana cae plana sobre la cara y sobre la pared de atrás, y la red de luz se
  acuesta en un piso supuesto. Con un mapa de profundidad (K7, un modelo) cambiaría mucho.
- **La persiana sobre un paisaje** no cuenta nada: es para interiores y retratos. En el banco, la costa es el caso malo.
- **La maqueta pide vistas desde arriba.** Con la cocinera del banco sólo parece fuera de foco.
- El calor que sube del asfalto y la neblina por capas quedaron sin hacer. La persiana quieta, la ventana y la luna están
  en las perillas de `sombra` y de `haz`, sin estilo propio.
- Cuánto se come el agua de cada color, el tamaño de las gotas y la cadencia del paso son de memoria o a ojo
  [sin verificar].

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
