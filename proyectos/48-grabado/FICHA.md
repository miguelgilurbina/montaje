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

Y cuatro perillas que valen para todas:

- `dibuja: luz` invierte el trabajo: la línea o el punto dibujan lo claro sobre un fondo oscuro.
- `rasgos` (0 a 1, de fábrica 0,85) cuida las caras en penumbra: está contado abajo.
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
| la misma, con `rasgos` de fábrica: como quedan los estilos | 0,25 s | 8 por segundo | 1,5 % | 0,2 % | 3,1 % | 1,8 % |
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

Las otras técnicas, con la misma forma, memoria y planchas y con `rasgos`, sobre la foto con grano: la madera cambia
entre un 0,5 y un 0,7 %, el aguafuerte un 1,2 % y el picado un 1,3 %.

## La cara en la penumbra (segunda vuelta)

El defecto, visto en las muestras: la cara de la mujer de la cocina se perdía en casi todos los estilos. Quedaban dos
manchas claras, la frente y el mentón, sin ojos ni nariz. Es una cara de piel oscura en penumbra, y el material de
Curiana está lleno de caras así.

**Por qué.** Parecía sólo un problema de rango, y no lo era. Se probaron siete curvas de contraste por zonas y ninguna
la trajo de vuelta: en cuatro estilos, la nota de la cara se movió entre seis centésimas menos y seis más. La cara mide
un quinto del alto y un ojo, poco más que el paso de una línea, así que el tono bien separado igual se perdía al
tallarlo. El retrato grande se lee porque ahí el contorno dibuja los ojos enteros; en la penumbra el contorno no llegaba
a su umbral.

**La perilla `rasgos`.** Mira la luz dividida por su entorno, para que un ojo en la sombra pese lo mismo que uno al sol, y
hace tres cosas:

1. abre el tono donde hay rasgos, sin llevarlos a los extremos;
2. dibuja los rasgos enteros, llenos de tinta o limpios, y no con líneas;
3. aprieta la línea en la sombra donde hay varios rasgos juntos (al tamaño de la muestra ayuda en la madera y en
   los puntos; en el cobre, donde ya no caben más líneas, no).

Y tiene dos topes: no toca lo liso, para no subir el grano, ni lo que ya tiene contraste, para no ensuciar una reja, la
orilla o el retrato con luz. En 0, el dibujo es el de antes.

**La medida.** En el recorte de la cara, de la frente a la boca, y a la escala de los ojos, la nariz y la boca: cuánto se
*parece* la estampa a la original (1 es igual; compara por ventanas, para que un ojo valga lo mismo que los dientes) y con
cuánta *fuerza* están dibujados los rasgos (qué parte del recorrido entre el papel y la tinta usan). Tres momentos de la
cocina y dos del retrato, a 540 de alto:

| Estilo | Cocina: parecido | Cocina: fuerza | Retrato: parecido | Retrato: fuerza |
|---|---|---|---|---|
| lámina de viaje | 0,70 → 0,72 | 7,7 → 10,7 % | 0,84 → 0,84 | 11,4 → 11,3 % |
| xilografía a dos planchas | 0,66 → 0,72 | 7,8 → 10,9 % | 0,81 → 0,81 | 12,6 → 12,6 % |
| xilografía | 0,41 → 0,64 | 7,7 → 12,1 % | 0,76 → 0,78 | 13,0 → 12,8 % |
| aguafuerte | 0,53 → 0,61 | 5,6 → 9,3 % | 0,82 → 0,82 | 10,7 → 10,6 % |
| esgrafiado en oro | 0,81 → 0,82 | 12,0 → 13,5 % | 0,86 → 0,86 | 12,5 → 12,5 % |
| piedra picada | 0,55 → 0,64 | 9,1 → 10,3 % | 0,73 → 0,73 | 11,3 → 11,3 % |
| puntillado | 0,64 → 0,73 | 9,1 → 11,9 % | 0,77 → 0,77 | 11,1 → 11,1 % |
| la plancha que se talla | 0,73 → 0,77 | 8,3 → 11,6 % | 0,85 → 0,85 | 11,3 → 11,3 % |

En la cocina la fuerza llega cerca de la del retrato, que ya se leía, y el retrato no cambia. En la xilografía además
van más líneas (de 54 a 62).

- **El parecido solo engaña en la lámina de viaje.** Sube dos centésimas, y la cara pasa de no estar a estar. Las líneas
  ya dejaban la frente, los pómulos y los dientes en su lugar; lo que faltaba era fuerza en lo oscuro. La segunda cifra
  se sumó después de mirar, por eso.
- **A 1080**, el tamaño del render final, caben líneas más finas. La xilografía va de 0,51 a 0,72 de parecido, el
  aguafuerte de 0,62 a 0,71 y la lámina de viaje de 0,74 a 0,77 (fuerza, de 8,1 a 11,4 %).
- **El temblor en la cara misma**, con la cocina quieta y grano nuevo en cada cuadro: en la lámina de viaje pasa de 1,1 a
  1,4 %; en la xilografía, de 0,3 a 0,6 %.

**Lo que no se arregló.** En las dos xilografías y en la piedra picada, una cara de ese tamaño queda en manchas: se ve
la cara y el gesto, no de quién es. Va en su `evitar`.

## Lo demás que midió Claude

- **Cuánto se doblan las líneas**: con la forma, 8 grados en promedio contra la rejilla (19 o más en el décimo
  más doblado); con el tensor anclado, 10; con el tensor crudo, 14.
- **La tinta cubre lo que dice el tono**: con las tres tallas cruzadas, menos de 5 puntos de diferencia; con los
  puntos, menos de 4 (son pruebas).
- **Tiempo**: a 720 de alto y con el computador ocupado, grabar una plancha con `rasgos` cuesta entre 0,42 s (la
  xilografía) y 0,99 (el aguafuerte). Con ocho por segundo (los estilos van entre 6 y 12), el promedio por cuadro queda entre 0,15 y
  0,40 s. Sin `rasgos`, y con el computador libre, iba de 0,12 a 0,19.
- **Parpadeo**: el brillo del cuadro entero no salta en siete de los ocho. En `la-plancha-que-se-talla` hay un salto
  cada cinco segundos, cuando empieza otra plancha en blanco.
- **El sonido**: el buril queda unos 22 dB bajo la canción y la prensa, entre 13 y 22. Fuera de la talla no suma nada (es
  una prueba). Claude no oye: el nivel es del oído de Miguel.
- **Las pruebas se rompieron a propósito** (sin ancla, sin memoria, con estela, con el calentamiento corto, los puntos
  al azar, el buril corrido, los rasgos al revés y otras): las dieciséis roturas las vieron.

## Lo que costó

- **Los puntos dejaban claros** que se repetían cada azulejo, como estrellas en el cielo. Ahora los golpes se empujan
  entre sí hasta quedar parejos, y una prueba mide el hueco más grande.
- **El aguafuerte parecía una pared de ladrillos**: la segunda talla cruzaba a 28 grados y desde muy claro. Ahora cruza
  a 20, entra más tarde, y la aguatinta hace los medios tonos.

## Lo que quedó flojo

- **Con la cámara en movimiento** la rejilla no viaja con la imagen: las líneas se doblan por donde pasa, pero el dibujo
  se desliza debajo de ellas. En el paneo de las guacamayas hasta el cielo liso cambia de una plancha a otra. Haría
  falta mover la rejilla con la cámara, y eso obliga a recordar desde el principio del plano.
- **Pesa más al comprimir**: una muestra ocupa 3,5 MB (la xilografía a dos planchas) y 6,5 (el puntillado), contra 1,6 de la serigrafía. La línea fina es lo
  que peor lleva el video de las redes.
- En la consola sale «sólo en el render»: no tiene shader.
- Los ángulos, los pasos y los umbrales son [sin verificar]: puntos de partida mirados en las hojas.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14). Los estilos, por juzgar.
