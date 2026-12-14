# 50 · La gráfica popular

**Fecha:** 2026-12-14

## Idea

Las maneras baratas y callejeras de hacer una imagen, y el color hecho a mano. Son K13 y K15 de `PROPUESTAS.md`. La
pregunta era si se podían hacer como se hacen (con planchas, rodillo, tijera y algodón) y no como un filtro encima.

## Material

El banco del probador (La Añoranza) para las muestras. Para mirar, además, catorce clips de la biblioteca de práctica:
caras grandes, caras morenas en la penumbra, planos abiertos y cosas que se mueven rápido.

## Lo que se hizo

**`py/montaje/popular.py`**, cinco aparatos:

- **`estencil`**: la imagen en una a cuatro planchas, en aerosol sobre una pared de bloque o encalada.
  - Las tintas más oscuras que la pared van en las sombras; las más claras, en las luces; lo del medio es pared.
  - Cada isla de la plancha lleva su puente hasta el resto, por el camino más corto. Si es muy chica, se cae y queda
    pintada.
  - La pintura se cuela por debajo, se pasa del borde y chorrea.
  - Con `pinta`, la pared empieza vacía y las planchas se pintan una detrás de otra, a barridos de la lata.
- **`afiche`**: la foto en negro, en puntos gruesos, sobre dos o tres tintas mezcladas en el rodillo. `corre` empuja la
  mezcla. Con `texto` y `pie`, letras de madera gastadas a todo el ancho.
- **`multigrafo`**: línea y rayas en violeta, azul o negro. Cada tanto cae otra copia, torcida y más pálida; a la quinta
  se cambia la matriz.
- **`recorte`**: cartulinas apiladas en las tintas de Curiana. Cada una deja su sombra en las de abajo.
- **`picado`**: la imagen calada en hojas de seda colgadas, en pétalos de cinco tamaños. El viento las mece.

**`py/montaje/anilinas.py`**, dos:

- **`coloreada`**: la foto en blanco y negro pintada con siete frascos de anilina. El color se sale de la línea, y los
  labios y los cachetes llevan carmín. Va pegada en el álbum.
- **`autocromo`**: la placa de 1907. Cada grano deja pasar su color dos veces: cuando se toma la foto y cuando se mira.

**El sonido** (`ruidos.py`): la lata, con su bolita y un soplido por barrido, mientras la pared se pinta; el tambor y la
hoja que cae, en cada copia del multígrafo.

**Ocho estilos.** Los que miraría primero: **se pinta en la pared**, **papel picado** y **foto coloreada a mano**.

El afiche con letras no tiene estilo propio, para no ponerle texto a un video sin que nadie lo pida:

```powershell
python montaje.py analogo video.mp4 --cadena '[{"aparato": "afiche", "texto": "Curiana Radio", "pie": "88.8 FM / en el aire"}]'
```

## Para que no hierva

- La pared, el papel, el grano y los defectos de la tinta son los mismos en todos los cuadros. Con una imagen quieta, la
  impresión siguiente es idéntica, bit a bit, en los siete aparatos (es una prueba).
- Las formas salen de las últimas tres impresiones, la de ahora con la mitad del peso. Con las tres a partes iguales, lo
  que se movía rápido quedaba doble.
- Los puentes van en una grilla, para que no caminen con cada impresión.
- Medido en dos clips con movimiento, de una impresión a la siguiente: en el esténcil cambia entre el 2 y el 10 % del
  cuadro, y en el papel cortado entre el 2 y el 9 %; en la imagen que entra, entre el 4 y el 14 %.

## Lo que midió Claude (que no oye)

- **Lo que tarda cada cuadro** a 1280 × 720 y 30 por segundo, en un solo proceso y con otros trabajos andando: la plancha
  en la cal 0,16 s, el afiche 0,15, la foto coloreada 0,16, el mimeógrafo 0,18, la pared que se pinta 0,27, el papel
  picado 0,27, el papel cortado 0,37 y el autocromo 0,38. El primer cuadro de cada pedazo hace la pared o el papel:
  entre 0,3 y 2,6 s más.
- **Ninguna muestra parpadea**: en el peor segundo, la luz media del cuadro cruza un 10 % una vez (la hoja que cae del
  mimeógrafo) o ninguna. Entre dos cuadros seguidos lo más que salta es un 3,6 %.
- **Ninguna isla queda suelta**: después de los puentes, todo pedazo de plancha llega al borde (es una prueba, con una
  isla dentro de otra y con manchas al azar).
- **El papel picado es una sola pieza** aunque la imagen sea toda clara (otra prueba).
- Procesar desde el principio y desde la mitad da los mismos cuadros, en los siete. La suite entera: 377 pasan, 1 se salta.
- **El sonido** cae donde se ve: el soplido, sólo mientras se pinta; el tambor, en cada hoja. Va entre 8 y 12 dB debajo de la canción. Sin
  oírlo: los niveles son para el oído de Miguel.

## Lo que se corrigió mirando

- **Las caras morenas en la penumbra** caían enteras en la plancha negra. El brillo se mira ahora, en parte, contra lo
  que hay alrededor, y los rasgos (los ojos, la boca) se hunden un poco. Hay una prueba: con la luz a un quinto, los ojos
  siguen distintos de la piel en los siete aparatos.
- **El autocromo** era ruido de colores. Faltaba la distancia: de lejos los tres granos se suman. Ahora es una mezcla de
  las dos miradas (`grano`).
- **La foto coloreada** pintaba de rojo un suéter gris cuando mandaba el cielo: se le descontaba demasiado tinte a la
  escena.
- **Un fundido a blanco salía negro**: en un cuadro liso, estirar el brillo lo daba vuelta. Lo encontró una prueba.

## Lo que no salió, o quedó flojo

- **Las caras chicas** no se leen en el papel picado, en el papel cortado ni en el esténcil. Son para planos con una cosa
  grande.
- **La piel en el esténcil**: en un retrato en la penumbra la cara es lo más claro, y va en la tinta clara aunque sea
  morena. Se corrige con `luces` en negativo, a mano.
- **La pared se pinta al principio del archivo**, no de la ventana: con `--ventana` a la mitad, ya está pintada.
- **El afiche recorta** la foto por abajo cuando lleva letras. No sabe dónde está la cara: supone que arriba.
- **El autocromo se apaga con la compresión**: el grano fino es lo primero que se lleva el códec en un video chico.
- Afuera: la rotulación popular (pide una letra hecha desde fotos de rótulos, con su ok) y el viento con sonido.

## Lo que no tiene fuente

Los procedimientos están contados de memoria y los colores mirados en las hojas: [sin verificar]. No se le atribuye
ninguna de estas maneras a un lugar. El papel picado es costumbre de México [sin verificar aquí]; está la técnica, sin
presentarla como de otra parte.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video» (2026-12-14)

## Veredicto

Por juzgar.
