# 44 · Las fuentes

**Fecha:** 2026-12-14

## Idea

Que la imagen pueda nacer adentro. En un sintetizador de video todo sale de ondas: una que da muchas vueltas por línea
dibuja barras paradas; dos que se cruzan, rejillas y moiré; una que empuja a otra, todo lo demás.

## Material

Para cinco estilos, el banco del probador (La Añoranza). Para cuatro, ninguno.

## Lo que se hizo

Tres aparatos chicos (`py/montaje/osciladores.py`), en vez de uno grande con todo adentro, porque así se encadenan
entre ellos y con los que ya había:

- **`oscilador`**: líneas, círculos, rombos, rayos o nubes. Lo que entra lo tuerce (`mueve`) y se combina con él de seis
  maneras (`entra`: sola, suma, producto, diferencia, corte, llave). Uno detrás de otro es «uno mueve al otro»; detrás de
  un video, el video tuerce las líneas.
- **`pliegue`**: la curva de tonos doblada. Con poco es un solarizado; con mucho, curvas de nivel.
- **`contorno`**: sólo los bordes, cada uno con su color.

El color lo pone el `colorizador` de siempre, las estelas `realimentacion`, el vidrio `pantalla`.

**El video sin material**: `--sin-material SEGUNDOS`, con `--audio` para que una canción suene y mueva las clavijas.

```powershell
python montaje.py analogo --sin-material 20 --audio cancion.mp3 --cadena mosaico-que-late
```

Nueve estilos. Los que miraría primero: **el mosaico que late** (sin video), **contorno con estela** y **nubes en las
sombras**.

## Lo que midió Claude (que no oye)

- Un oscilador de 6 vueltas da 6 vueltas en el espectro del cuadro, acostado o parado. Media vuelta de avance es el
  negativo exacto; una entera, el mismo cuadro.
- Los rayos con una cantidad que no es entera dejaban una costura donde el ángulo se da vuelta: se redondea.
- El video de 20 s sin material, a 720 p y con cinco aparatos: 600 cuadros en 243 s, con el procesador repartido entre
  otros trabajos.

## Lo que no salió, o quedó afuera

- **El video que tuerce las líneas era ruido** donde hay textura (la espuma). Faltaba quitarle el detalle fino a lo que
  mueve, antes de que mueva: la perilla `suave`. Con eso se lee la costa dentro de las líneas.
- **La trama de oscilador** (`entra: corte` con una onda fina): la figura se pierde con una imagen de poco contraste. La
  perilla quedó; el estilo, no.
- Las nubes de la vista previa no son las del render: allá los ángulos salen de la semilla.

## Lo que dijo Miguel

- «me gustaría seguir viendo cómo seguir desarrollando las capacidades sintetizador de vídeo»
- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
