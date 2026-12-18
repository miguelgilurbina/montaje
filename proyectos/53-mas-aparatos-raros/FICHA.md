# 53 · Más aparatos raros

**Fecha:** 2026-12-14

## Idea

Cuatro maneras de que una imagen exista, sin parecido entre ellas. Un disco con agujeros delante de una lámpara. Un
cassette de música que guarda video. Un punto de luz que dibuja contornos. Una piel que crece. Son K12, K14, K28 y K29 de
`PROPUESTAS.md`.

## Material

El banco del probador (La Añoranza). Además, cinco clips de práctica con caras: en la penumbra, a pleno sol, quietas y
moviéndose.

## Lo que se hizo

**`py/montaje/rarezas.py`**, cuatro aparatos:

- **`nipkow`**, la televisión de disco.
  - Cada agujero barre un arco. La señal es una sola fila de líneas, y el que recibe la lee con su propia fase.
  - De ahí salen solos los defectos: si el motor se atrasa, la imagen sube, se inclina y lo que se sale por arriba
    aparece abajo, una línea al lado.
  - `zonas`: varios discos lado a lado, cada uno con su motor, para llenar una pantalla ancha.
- **`camarita`**, la cámara de juguete de cassette.
  - Pocos puntos, pocas exposiciones, marco negro, contraste duro y lo claro que se queda.
  - `pilas`: cuánto se gastaron. Conectada a `tramo`, el video se muere solo al final.
- **`vectores`**, la pantalla de vectores.
  - Los contornos son los cruces por cero de una resta de desenfoques, buscados en el logaritmo de la luz: un borde en la
    penumbra vale lo mismo que uno al sol.
  - Para que el recorrido no salte: los trazos flojos se apagan de a poco en vez de cortarse, y el orden depende sólo de
    dónde está cada uno (una curva de Hilbert). Si aparece un trazo, cambian los saltos de sus vecinos y nada más.
  - `onda`: el audio del video corre por los trazos, como por una cuerda.
- **`reaccion`**, el modelo de Gray y Scott mandado por la luz.
  - `piel`: pintas en lo claro, laberinto en los medios, mancha entera en lo oscuro.
  - `coral`: brota en lo más oscuro, crece, no entra en lo claro y se retira.
  - `mascara`: lo que hizo la cadena entra sólo en el dibujo. Con cualquier cadena antes.

**La memoria de la reacción.** Un dibujo así recuerda todo el video, y aquí el video se procesa en pedazos. Por eso crece
en turnos de `ciclo` segundos. En la piel hay dos a la vez, con la misma semilla: uno maduro que se ve y otro que crece
debajo. Como la imagen les manda lo mismo, llegan a dibujos parecidos y el relevo casi no se nota. En el coral el turno se
ve, y es la gracia.

**El sonido** (`sonido: motor`, en `ruidos.py`): el disco que corta el aire 375 veces por segundo, con el tono que se
mueve cuando la imagen se pasea; y la camarita, con la canción en una banda angosta y el mecanismo encima. Con las pilas
gastadas, la canción se hunde.

## Los ocho estilos

| Estilo | Qué se ve |
|---|---|
| `piel-de-gato-de-monte` | la escena pintada en oro con manchas negras que se acomodan a lo que se mueve |
| `coral-en-la-sombra` | un coral rojo que brota de lo oscuro y a los siete segundos se retira |
| `treinta-lineas-de-neon` | una ventana angosta y naranja, que mira la escena de lado a lado y a ratos se escapa |
| `cuatro-discos` | la escena entera en cuatro franjas, cada una con su motor; el bajo las sube |
| `video-en-cassette` | gris duro, puntos gordos, marco negro y fantasmas |
| `se-acaban-las-pilas` | lo mismo, hasta que se apaga con el video |
| `dibujado-por-el-haz` | los contornos en fósforo verde, con las esquinas encendidas |
| `la-cancion-por-los-bordes` | los contornos en su color, temblando con la onda de la canción |

## Lo que midió Claude (que no oye)

- Procesar desde el principio o desde la mitad da lo mismo en los cuatro, también con perillas que se mueven solas (a lo
  más un nivel de 255, en el fósforo que se apaga).
- Con ruido nuevo en cada cuadro, menos de un 4 % de lo que dibuja el haz aparece lejos de donde ya había trazo.
- La cámara toma 15 exposiciones por segundo: en un segundo a 24 cuadros la imagen cambia 14 o 15 veces.
- Atrasar dos altos de ventana la fase del disco corre la imagen dos líneas de lado, como en la señal de verdad.
- Mirados cuadros seguidos del haz y de la piel, en el banco y en un clip de práctica: los trazos y las manchas se quedan en
  su lugar, no hierven.
- Ninguno cambia la luz media del cuadro más de un 10 % de un cuadro al siguiente.
- En la muestra de las pilas, el último segundo suena a −28,8 dB; con las pilas nuevas, a −17,3. Si el motor suena a juguete
  o molesta, es del oído de Miguel.
- Por cuadro a 720 p, en un solo proceso y con el procesador compartido: la camarita 0,07 s; el disco 0,27 (uno) y 0,32
  (cuatro); el haz 0,37, y 0,60 en colores con la canción; el coral 0,36 y la piel 0,40. La primera vez que aparece el
  disco, unos segundos más para calcular su geometría. La reacción, además, calienta un turno entero en cada pedazo.

## Lo que no salió, o quedó afuera

- **La imagen hecha sólo de piel**, en dos tintas, era lo primero que se probó y no se leía: las figuras desaparecían. Quedó
  el dibujo encima de la imagen, con la luz de la imagen debajo.
- **La piel se comía las caras oscuras.** Ahora la raya adelgaza y se aclara donde la imagen tiene un rasgo, medido contra la
  luz de alrededor: el dibujo llena lo liso (el cielo, una pared) y le deja el lugar a la cara. En la penumbra, una cara
  grande se lee entera. Una borrosa o lejana, todavía no: la de la cocina del banco queda tapada a medias. Es lo más flojo
  de los ocho.
- Con `tintas` en nada, la piel se dibuja sobre el video en su color, y también sirve. No es un estilo aparte porque sería
  el mismo con otro color.
- **Cuatro discos salían siempre corridos**: el bajo empuja la fase hacia un solo lado. La fase arranca corrida al revés, y el
  medio del vaivén cae en su lugar.
- **El coral puede entrar en una cara en penumbra**: no sabe qué es una cara, sólo qué es oscuro.
- **La televisión angosta deja dos tercios del cuadro en negro** en un video apaisado. Es así. En uno vertical, en cambio,
  la ventana de 3 a 7 llena casi todo el teléfono: ahí la miraría primero.
- `mascara` quedó hecha y probada, sin estilo propio.
- El audio dibujado por el haz (oír la imagen) quedó afuera.
- Sin red, lo histórico va de memoria y marcado [sin verificar] en el módulo: las 30 líneas, las 12,5 vueltas, la
  proporción de 3 a 7, los 120 × 90 puntos y los 15 cuadros.
- En la vista previa de la consola, los cuatro salen «sólo en el render».

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14)

## Veredicto

Por juzgar.
