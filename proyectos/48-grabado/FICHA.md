# 48 · El grabado

**Fecha:** 2026-12-14

## Idea

La imagen grabada en una plancha. Estaba anotado como K6 en `PROPUESTAS.md`, con su aviso: «el más difícil: que las
líneas no tiemblen». Sale del pedido de Miguel de esa noche (abajo, con sus palabras).

## Material

El banco del probador (La Añoranza). Todo en código. Para mirar, ocho clips del banco de dos segundos cada uno. Para medir el
temblor, los tres donde casi nada se mueve (la casa de noche, el retrato, el bote) y dos fotos quietas con grano nuevo en
cada cuadro.

## Lo que se hizo

**`py/montaje/grabado.py`**, el aparato `grabado` (perilla `tecnica`):

- `cobre`: el buril. Líneas finas que siguen la forma y engordan con la sombra. Una segunda talla las cruza en lo
  oscuro y una tercera en lo más oscuro. Lo claro se deshace en trazos cortos.
- `madera`: la xilografía. Pocas líneas gruesas con las puntas en cuña, el negro en masa y la veta que lo raya. Con
  una tercera tinta, dos planchas: la del tono, con las luces sacadas, y encima la negra, que no calza del todo.
- `acido`: el aguafuerte. Trazos sueltos de un mismo grueso (lo oscuro son más líneas, no más gruesas) y la aguatinta
  debajo, en tres tonos de grano.
- `picado`: puntos golpeados, más juntos donde hay que cubrir.

Y tres perillas que valen para todas:

- `dibuja: luz` invierte el trabajo: la línea o el punto dibujan lo claro sobre un fondo oscuro.
- `margen` pone la estampa en su hoja, con la huella de la plancha de metal en el papel.
- `tallar` hace que la imagen se grabe sola: el contorno, las líneas una por una, las que las cruzan. El video sigue
  andando debajo. Con `sonido: buril` suena la herramienta de cada técnica y, al final, la prensa (`ruidos.py`).

**Ocho estilos:** `lamina-de-viaje`, `aguafuerte`, `xilografia`, `xilografia-a-dos-planchas`, `puntillado`,
`piedra-picada`, `esgrafiado-en-oro` y `la-plancha-que-se-talla`.

## El temblor: los caminos que se probaron

La cuenta: donde la imagen no cambió, cuánto cambia la tinta de un cuadro al siguiente (en % de la distancia entre el
papel y la tinta) y cuántos pixeles pasan de papel a tinta o al revés. Todo con el cobre, a 540 de alto.

| De dónde sale la línea | Memoria | Planchas | Foto quieta con grano: cambia | saltan | Clips: cambia | saltan |
|---|---|---|---|---|---|---|
| la orientación de cada cuadro, sin más | no | una por cuadro | 25,3 % | 23,4 % | 20,0 % | 17,4 % |
| la misma | 0,25 s | 8 por segundo | 5,9 % | 4,9 % | 7,0 % | 6,2 % |
| el tensor desenfocado y anclado (`guia: borde`) | no | una por cuadro | 22,8 % | 20,2 % | 12,2 % | 8,1 % |
| el mismo | 0,25 s | 8 por segundo | 3,9 % | 2,5 % | 4,9 % | 3,6 % |
| la forma como relieve, anclada (`guia: forma`) | no | una por cuadro | 14,2 % | 9,7 % | 6,1 % | 2,5 % |
| la misma | 0,25 s | una por cuadro | 2,6 % | 0,2 % | 3,4 % | 0,7 % |
| **la misma, la elegida** | 0,25 s | 8 por segundo | **1,3 %** | **0,2 %** | **2,9 %** | **1,7 %** |
| la rejilla sin doblar (`guia: recta`) | 0,25 s | 8 por segundo | 1,2 % | 0,2 % | 1,5 % | 0,7 % |

- **La orientación de cada cuadro** (el tensor de estructura tal como sale) es el camino de manual y hierve: el ruido
  cambia la orientación y la línea entera se corre.
- **El mismo tensor, desenfocado y con ancla** baja bastante, pero sigue temblando donde dos bordes compiten.
- **La forma como relieve** (la imagen desenfocada dobla una rejilla fija) es el que quedó: tiembla casi como la
  rejilla recta y las líneas sí siguen la imagen.
- **La rejilla recta** es la más quieta, pero no es un grabado: es la trama que ya hace el cinetismo (32).

Lo que hace que funcione:

1. **La línea no nace de la imagen.** Cada talla es una fase fija por pixel y la imagen sólo la dobla. El corrimiento
   sale de una ecuación de Poisson con un término que lo devuelve a cero: un cambio en una esquina mueve menos de una
   vigésima de línea en la otra (es una prueba).
2. **La memoria** (un cuarto de segundo) promedia sólo donde los cuadros se parecen. El grano se apaga y lo que se mueve
   no deja estela. Sola baja el temblor de la forma de 14,2 % a 2,6 %.
3. **Las planchas**: ocho por segundo, cada una se repite. Entre una y otra el temblor es cero.

Las otras técnicas, con la misma forma, memoria y planchas, sobre la foto con grano: la madera cambia un 0,4 %, el
aguafuerte un 1,1 % y el picado un 1,2 %.

## Lo demás que midió Claude

- **Cuánto se doblan las líneas**: con la forma, 8 grados en promedio contra la rejilla (19 o más en el décimo
  más doblado); con el tensor anclado, 10; con el tensor crudo, 14.
- **La tinta cubre lo que dice el tono**: con las tres tallas cruzadas, menos de 5 puntos de diferencia; con los
  puntos, menos de 4 (son pruebas).
- **Tiempo**: a 720 de alto, grabar una plancha cuesta entre 0,26 s (el picado) y 0,64 s (el aguafuerte). Con ocho por
  segundo (los estilos van entre 6 y 12), el promedio por cuadro queda entre 0,12 y 0,19 s.
- **Parpadeo**: el brillo del cuadro entero no salta en siete de los ocho. En `la-plancha-que-se-talla` hay un salto
  cada cinco segundos, cuando empieza otra plancha en blanco.
- **El sonido**: el buril queda unos 22 dB bajo la canción y la prensa, entre 13 y 22. Fuera de la talla no suma nada (es
  una prueba). Claude no oye: el nivel es del oído de Miguel.
- **Las pruebas se rompieron a propósito** (sin ancla, sin memoria, con estela, con el calentamiento corto, los puntos
  al azar, el buril corrido y otras): las doce roturas las vieron.

## Lo que costó

- **Las caras chicas.** Con la primera curva de tono, la mujer de la cocina no tenía ojos: la línea es más gruesa que
  el rasgo. Se subió el detalle del tamaño de los rasgos y mejoró, pero una cara como la suya, de un quinto del alto, sigue
  quedando con lo justo. Va dicho en el `evitar`.
- **Los puntos dejaban claros** que se repetían cada azulejo, como estrellas en el cielo. Ahora los golpes se empujan
  entre sí hasta quedar parejos, y una prueba mide el hueco más grande.
- **El aguafuerte parecía una pared de ladrillos**: la segunda talla cruzaba a 28 grados y desde muy claro. Ahora cruza
  a 20, entra más tarde, y la aguatinta hace los medios tonos.

## Lo que quedó flojo

- **Con la cámara en movimiento** la rejilla no viaja con la imagen: las líneas se doblan por donde pasa, pero el dibujo
  se desliza debajo de ellas. En el paneo de las guacamayas hasta el cielo liso cambia de una plancha a otra. Haría
  falta mover la rejilla con la cámara, y eso obliga a recordar desde el principio del plano.
- **Pesa más al comprimir**: una muestra ocupa 2,7 MB (la xilografía) y 5,7 (el puntillado), contra 1,6 de la serigrafía. La línea fina es lo
  que peor lleva el video de las redes.
- En la consola sale «sólo en el render»: no tiene shader.
- Los ángulos, los pasos y los umbrales son [sin verificar]: puntos de partida mirados en las hojas.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14). Los estilos, por juzgar.
