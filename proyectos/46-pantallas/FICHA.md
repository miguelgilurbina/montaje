# 46 · Pantallas

**Fecha:** 2026-12-14

## Idea

Era K2 en `PROPUESTAS.md`: «la cámara de vigilancia, el cartel de luces, el teletexto, la pantalla de cuatro verdes, la
imagen en letras, el muro de televisores de una tienda». La mesa ya tenía el tubo, el mosaico de la consola y la letra
de 5 × 7 puntos. Lo que faltaba eran los soportes de pocos puntos y pocos tonos, cada uno con su manera de pasar de uno
a otro: la bombilla que se enfría, el disco que gira, la paleta que cae, el cristal que tarda.

Se hizo de noche y sin red. Lo que es de norma (la página de teletexto, los puntos de la consola de bolsillo) va de
memoria: [sin verificar]. Lo demás son puntos de partida mirados en las hojas.

## Material

El banco del probador (La Añoranza) y otros cuatro clips del mismo banco, para mirar caras, cielo y noche. Todo en
código. Las letras son las de `fuentes/` (Special Elite e IBM Plex Mono) y la de puntos que ya se había dibujado aquí.

## Lo que se hizo

**`py/montaje/pantallas.py`**, seis aparatos:

- `vigilancia`: una cámara o cuatro. Cada una mira un pedazo distinto de la misma escena, con su gran angular.
  - Se actualizan por turnos, como las repartía el multiplexor de la grabadora: nunca dos a la vez.
  - Dos van en color flojo y dos en infrarrojo, con la mancha clara en el centro.
  - Llevan el nombre, la fecha y la hora, y a ratos una se queda en azul: «SIN SEÑAL».
- `tablero`, con tres mecanismos:
  - `bombillas`: prenden en 30 milésimas y se apagan en 160, del amarillo al rojo. El marco de la marquesina corre, y
    unas pocas bombillas están fundidas.
  - `discos`: dos caras, amarilla y negra. La orden recorre el tablero por columnas y cada disco se ve girar.
  - `paletas`: cada módulo tiene un tambor con once colores, de la noche al hueso. El tambor sólo gira hacia adelante,
    así que para volver un color atrás da la vuelta entera.
- `teletexto`: bloques de 2 × 3 por lugar de letra, ocho colores y sólo dos en cada lugar, como en la norma. Arriba, la
  página 888 con su hora; abajo, las cuatro teclas.
- `cristal`: cuatro verdes propios, la trama ordenada, el cristal lento, la sombra de cada punto sobre el reflector y la
  columna oscura que ensucia su columna.
- `letras`, con dos soportes:
  - `maquina`: cada tecla se elige por cuánta tinta deja y en qué parte de su lugar. Lo más negro va tecleado dos veces.
    Lo cálido va en la mitad roja de la cinta.
  - `texto`: un texto que se repite («CURIANA RADIO 88.8») y no cambia nunca; la imagen aparece en cuánto se prende cada
    letra. No tiene estilo propio todavía: se pide con la perilla.
- `vitrina`: diez televisores desparejos en tres estantes, cada uno con su blanco, su saturación, su retraso (hasta
  0,35 s) y su barra que sube. Uno está en blanco y negro y otro perdió la vertical. Se alumbran los gabinetes solos.

**Ocho estilos:** `cuatro-camaras`, `cartel-de-bombillas`, `tablero-de-discos`, `tablero-de-paletas`,
`pagina-de-teletexto`, `cuatro-verdes`, `escrito-a-maquina` y `vitrina-de-televisores`. Las cuatro cámaras pasan además
por una cinta LP, y el teletexto se ve en el tubo.

**El sonido** (`sonido: mecanismo`, en los discos y en las paletas): un golpe seco por cada pieza que se mueve. Para
saber cuáles son, el sonido mueve el mismo tablero con la entrada en chico. Los otros seis no suenan.

## Que no hierva

Fue lo que más costó. Con pocos tonos, el ruido de la imagen hace saltar cada celda de un tono al de al lado, y la
cuadrícula entera tiembla. Lo frenan tres cosas:

1. Cada celda promedia sus pixeles y los últimos instantes. Sola no alcanza.
2. Una celda cambia sólo si el tono nuevo le gana al de antes por un margen. Eso depende de todo lo anterior, y los
   pedazos en paralelo dejarían costura. Por eso cada celda decide de cero una vez por segundo, en su propio turno.
3. Al decidir de cero, la celda mira el promedio del último medio segundo. Sin esto volvía a saltar justo ahí: la
   máquina de escribir cambiaba un 6,3 % de sus letras por segundo, y con esto, un 3,1 %.

Con un cuadro quieto del banco y ruido encima, las celdas que cambian por segundo:

| | sin los frenos | con los frenos |
|---|---|---|
| discos | 5,1 % | 0,2 % |
| teletexto | 7,8 % | 0,6 % |
| cuatro verdes | 82 % | 1,2 % |
| a máquina | 51 % | 3,1 % |

## Lo que midió Claude (que no oye)

- **El tiempo**, en milésimas de procesador por cuadro a 720 p: las cuatro cámaras 391 (casi todo es la cinta), el
  teletexto 375 (casi todo es el tubo), las bombillas 219, la vitrina 203, los discos 156, las paletas 141, la máquina
  141 y los cuatro verdes 125. La muestra de 21 segundos tardó unos 40 a 90 en casi todos. El teletexto tardó 175: hay
  que calentar también el tubo, y el video se parte en menos pedazos.
- **Destellos.** En las ocho muestras, ningún noveno del cuadro sube y baja más de una vez por segundo, y el cuadro
  entero, ninguna. Una prueba lo mira con lo peor que se le puede dar: una imagen que salta de oscura a clara cada
  segundo.
- **El sonido.** En los 20,88 segundos del banco se mueven 12 784 discos y caen 26 055 paletas. Los discos quedan 24 dB
  bajo la canción. Las paletas, 22 dB bajo ella en la mediana y 9 dB en el cambio de plano, que es cuando se mueve casi
  todo el tablero. El oído es de Miguel.
- **Las pruebas** (`test_pantallas.py`): los diez modos dan lo mismo, pixel por pixel, empezando por el principio o por la
  mitad; y cada mecanismo se mueve como dice.

## Lo que no salió, o quedó flojo

- **Una cara chica se pierde.** En las bombillas, los discos y las paletas hay entre 27 y 68 filas: la cara tiene que
  llenar el cuadro. Se ayudó con contraste local, y aun así el plano medio de la cocina se lee por el vestido y no por la
  cara.
- **Las paletas no se aquietan del todo.** Con la cámara en mano, en cada turno cambian de color módulos que el ojo daría
  por quietos, y cada uno da casi la vuelta entera. Es el mecanismo, pero puede ser demasiado.
- **La máquina de escribir no llega al negro.** Ni con doble tecla: las sombras quedan grises.
- **El cartel LED en color** no se hizo ni se probó: entre las dos, se eligió la bombilla, que tiene su propia manera de
  apagarse.
- **La vista previa.** En la consola estos aparatos salen «sólo en el render».

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14).
- Veredicto: por juzgar.
