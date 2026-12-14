# 47 · La señal rota digital

**Fecha:** 2026-12-14

## Idea

Lo que pasa cuando se rompe el archivo, no la cinta. Estaba anotado dos veces en `PROPUESTAS.md`: como G9 («señal rota:
píxeles ordenados») y como K4 en el mapa de la galería. El lado analógico ya estaba (la cinta, la antena) y el códec
también (`compresion`: los bloques, los paquetes perdidos, el datamosh). Faltaba lo demás.

La regla fue la de la mesa: no pintar un «efecto glitch» encima, sino hacer la operación equivocada de verdad y mirar
qué sale. Los pixeles se ordenan, el JPEG se guarda, los bytes se leen con otro ancho.

## Material

El banco del probador (La Añoranza). Todo en código.

## Lo que se hizo

**`py/montaje/averia.py`**, cinco aparatos de imagen:

- `orden`: los pixeles de cada columna (o fila) ordenados por su luz, su tono o su saturación.
  - Sólo ordena una parte de la imagen: lo claro, lo oscuro o lo medio (`zona`, `cuanto`).
  - Cada pixel viaja de su lugar al que le toca. En cualquier punto del camino están todos, sin repetir ninguno: el
    orden se ve caer y después se deshace.
- `regrabado`: la imagen se congela y se guarda en JPEG cientos de veces, una encima de otra.
  - El códec es el de verdad (el de Pillow), y el nombre del archivo lleva la cuenta: «foto (137).jpg».
  - Cada vez, la cuadrícula de bloques cae un poco corrida. Sin eso, la imagen deja de perder a las pocas veces.
- `escaner`: la luz baja por el vidrio mientras la mano mueve la foto. Cada fila queda como estaba la foto en ese
  instante.
  - Si la mano va con la luz, la imagen se estira. Si va en contra, se aprieta. Si tiembla, ondula.
  - Los tres colores se leen en instantes apenas distintos: donde la foto se movía, se separan `[sin verificar]`.
  - La copia se queda un momento y la luz, al volver, la borra.
- `lectura`: los bytes del cuadro, bien guardados y mal leídos (perilla `error`).
  - `ancho`: con un ancho de fila que no es. Prueba varios, cada vez más cerca, hasta errar por un byte.
  - `paleta`: con la paleta de otra imagen, ordenada por luz como la propia. Por eso cada color se cambia por uno de
    luz parecida y las formas se reconocen.
  - `memoria`: una página que se lee una y otra vez, y otras que caen donde no van.
- `ventana`: el cuadro se cuelga y encima se arrastra una ventana con el video, que deja una copia en cada lugar por
  donde pasa. También rebota (`movimiento: rebote`). La ventana está dibujada aquí, no es la de ningún sistema.

**El ritmo.** Cada aparato rompe en momentos: uno cada `cada` segundos, de `dura` segundos, en un lugar al azar que sale
de la semilla, y siempre con un descanso antes del siguiente. En el descanso la imagen no se toca. El `orden` y la
`lectura` aceptan `cada: 0` para quedarse fijos.

**El sonido** (en `ruidos.py`):

- `escaner`, `sonido: motor`: el relé de la lámpara, el motor de pasos que canta mientras baja la luz y el regreso, más
  agudo y más corto.
- `ventana`, `sonido: cuelgue`: la canción se queda pegada en su último pedacito, que se repite tres cuartos de segundo,
  y sigue donde iba.

**Ocho estilos:**

| Estilo | Qué se ve |
|---|---|
| `pixeles-ordenados` | lo claro se derrite hacia abajo en hilos y vuelve a su lugar |
| `pinceladas-de-pixeles` | la imagen entera en trazos cortos que no se mueven; fijo, sin momentos |
| `el-jpeg-gastado` | la foto guardada doscientas veces |
| `el-escaner-que-se-mueve` | la luz que baja y la foto que se estira y ondula |
| `el-ancho-equivocado` | la imagen en franjas que se va enderezando |
| `la-paleta-equivocada` | las formas enteras, los colores de otra imagen |
| `la-memoria-repetida` | una tira que se repite hacia abajo, con los colores cambiados |
| `la-ventana-que-no-responde` | la ventana del video arrastrada, con su rastro |

## Lo que midió Claude (que no oye)

**Lo que tarda.** Un cuadro dentro del momento, en un solo proceso y con otros trabajos corriendo a la vez (promedio, en
milisegundos):

| Estilo | a 1080×720 | a 1620×1080 |
|---|---|---|
| `la-ventana-que-no-responde` | 37 | 170 |
| `la-memoria-repetida` | 48 | 94 |
| `el-escaner-que-se-mueve` | 53 | 139 |
| `la-paleta-equivocada` | 58 | 102 |
| `el-ancho-equivocado` | 62 | 91 |
| `el-jpeg-gastado` | 114 | 251 |
| `pixeles-ordenados` | 217 | 913 |
| `pinceladas-de-pixeles` | 240 | 603 |

En el descanso no se hace nada.

**Que no hierva.** Lo difícil de los pixeles ordenados en video es que los tramos bailen de un cuadro a otro. Aquí dónde
se ordena sale de la luz promediada de casi medio segundo, los cortes de cada línea son fijos y la llave sale de la imagen
un poco desenfocada. Cuánto cambia la imagen de un cuadro al siguiente, en niveles de 255, con el orden puesto todo el
tiempo:

| Dónde | El video | `pixeles-ordenados` | `pinceladas-de-pixeles` |
|---|---|---|---|
| la playa | 1,04 | 1,89 | 1,34 |
| la cocina | 1,79 | 2,58 | 1,74 |

**Destellos.** En la muestra, contando los cambios de ida y vuelta de una décima de luminancia en un cuarto del cuadro
(una aproximación a la regla de WCAG, no un certificado): el peor segundo es de `el-ancho-equivocado`, con un destello y
medio. Después, `la-memoria-repetida` con uno y la ventana con medio. Los otros cinco, ninguno. El tope que nos
pusimos es tres.

**Los parecidos.** Cada muestra contra todas las de la mesa, en los mismos cuadros de sus momentos, achicadas a 135×90:
ninguna tiene un filtro claramente más cerca que los demás, así que no hay variantes que juntar. Las dos del `orden` son las
que menos se apartan del video a ese tamaño, porque ordenar no cambia el color promedio de un lugar: son textura, y
piden que se vean de cerca.

**El sonido.** El motor del escáner queda unos 17 dB debajo de la canción y cae en los momentos de la imagen (es una
prueba). Al colgarse la ventana, la canción repite su último pedazo de 93 milésimas y vuelve donde iba.

**Las vueltas que costó:**

1. El JPEG, la primera vez, se afilaba en cada guardada con un radio de un pixel: a las cien copias la imagen era un
   laberinto de rayas finas en blanco y negro. Con el radio a siete pixeles salen manchas y bordes quemados, y la cara se
   lee casi hasta el final. Sin afilar, se vuelve carbón y se pierde antes.
2. Las filas del escáner venían de un cuadro y luego del siguiente, y en lo que se movía quedaban escalones. Ahora se
   mezclan los dos según la fila.
3. La ventana dejaba una copia por instante: donde la mano frenaba, los bordes se juntaban en una barra blanca. Ahora
   deja una cada tanto camino.
4. Las pinceladas con trazos del doble de largo borraban la cara. Se acortaron.

**Las pruebas** (`test_averia.py`, 29):

- en el descanso no se toca ni un pixel, y entre dos momentos siempre hay descanso;
- procesar desde la mitad de un momento da lo mismo que desde el principio, pixel por pixel;
- ordenar no pierde ni repite pixeles, y con ruido no hierve;
- el JPEG con la cuadrícula corrida pierde más que con la cuadrícula quieta;
- con la mano quieta, el escáner copia la foto tal cual;
- la paleta cambia el tono y no la luz;
- el motor y el cuelgue suenan donde se ven.

## Lo que no salió o quedó flojo

- **Las pinceladas están pegadas a la pantalla**, no a las cosas: si la cámara se mueve, la imagen pasa por detrás de los
  trazos. Es lo que las deja quietas. En un plano muy movido tendría que notarse; no se probó, el banco es de planos
  lentos.
- **La caída de los pixeles**, en sus primeras décimas, se ve como un polvo más que como hilos: es cada pixel a medio
  camino.
- **El ancho equivocado** se reconoce sólo en la segunda mitad de cada momento. Los primeros intentos son franjas.
- **En el JPEG gastado la imagen se congela**: al volver, el video ya avanzó y da un salto.
- **A 1620×1080 los pixeles ordenados** pasan de medio segundo por cuadro (a 1080×720, no).
- **El búfer que no se limpió** (los cuadros encima de los cuadros) se dejó fuera: se parecía a la estela y a la
  realimentación, que ya están.
- Sin vista en la consola de diales: salen sólo en el render.

## De dónde sale

Sin red esta noche, así que nada se buscó. Lo que sigue es de memoria y va `[sin verificar]`:

- los pixeles ordenados como técnica circulan desde programas de hacia 2010. Aquí no se miró ni se copió ninguno;
- los escáneres de mesa leen el rojo, el verde y el azul en tres líneas de sensores separadas, o con tres luces que se
  turnan;
- 4 096 muestras a 44 100 Hz es un tamaño de búfer de audio común;
- muchos programas guardaban la paleta ordenada por luz.

Los números de las perillas son puntos de partida mirados en las hojas.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14). Veredicto: por juzgar.
