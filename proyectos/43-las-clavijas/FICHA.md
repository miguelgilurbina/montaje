# 43 · Las clavijas

**Fecha:** 2026-12-14

## Idea

Que las perillas se muevan solas. La mesa tenía decenas de aparatos, pero cada perilla se quedaba donde la dejaba la
cadena o repetía lo que grabó una mano. En un sintetizador de video cualquier señal mueve cualquier perilla, y esa
diferencia sirve para todo lo que ya existe a la vez. Con eso, la cadena se puede escribir y leer como un parche.

## Material

El banco del probador (La Añoranza).

## Lo que se hizo

- **Las clavijas** (`py/montaje/clavijas.py`): doce fuentes (las bandas del audio, el golpe, el compás, vaivenes, el
  azar, la luz del cuadro, el avance del tramo) que mueven cualquier perilla de número. Van dentro de cada aparato, así
  que un gesto o una receta que reordena la cadena no las pierde. El motor las suma en un solo lugar, donde ya
  recalculaba lo grabado a mano.
- **El pulso sin proyecto**: si no se da `--golpes`, los golpes salen del audio del propio video.
- **El parche** (`py/montaje/parche.py`): la cadena en líneas, de ida y de vuelta. Dice qué línea no entiende y por qué.
- **La consola**: un agujero debajo de cada perilla de número, el punto que muestra dónde está ahora, y un panel para
  leer, editar y copiar el parche.
- Siete estilos que se mueven con la canción. El que mejor explica la idea es **roto en el golpe**: una cadena entera
  rota al final de la que `cruce` abre la puerta cada dos golpes; la imagen está limpia casi todo el tiempo.

```powershell
python montaje.py analogo video.mp4 --cadena vhs-de-la-casa --clavija "cinta.tracking = bajo*0.6"
python montaje.py parche roto-en-el-golpe
```

## Lo que midió Claude (que no oye)

- **Lo ya juzgado no cambió**: las 95 cadenas analógicas de la galería, cuatro cuadros cada una, idénticas bit a bit
  con el motor de antes y con éste.
- Las 95 van y vuelven por el parche sin perder nada.
- El navegador y el motor dan los mismos valores (15 fuentes, 70 instantes cada una, a 1e-6).
- El pulso leído del audio del banco: 92,3 golpes por minuto; el del análisis del proyecto, 92,3.
- Lo que tarda cada muestra de 20,9 s: de 40 s (el relieve) a 138 s (la espiral, que recuerda mucho).
- La nieve que mueve un bajo de prueba sube sólo mientras el bajo suena (prueba de punta a punta).

## Lo que no salió, o quedó afuera

- **La lente que late** (barril y aberración en el golpe): se notaba tan poco como los efectos de lente que ya no
  convencieron. Fuera.
- **Las perillas de ritmo no se conectan** (`cuadros`, `dura`, `velocidad`, `rodar`…): el aparato cuenta el tiempo con
  ellas y la imagen saltaría. Para que la velocidad siga a la canción, el aparato tendría que sumar el tiempo de a poco.
- Lo que suena (el ruido de los aparatos) no sigue a las clavijas, como tampoco seguía a lo grabado.
- De paso, un defecto de antes: una realimentación que subía por lo grabado a mano se calentaba para su primer valor, no
  para el peor, y podía dejar costura entre pedazos. Arreglado y con prueba.

## Lo que dijo Miguel

- «me gustaría seguir viendo cómo seguir desarrollando las capacidades sintetizador de vídeo»
- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
