# 52 · La partitura de la mesa

**Fecha:** 2026-12-14

## Idea

La mesa le ponía una cadena a un video entero, o a unas ventanas dadas a mano, de a una cadena por vez. La regla del tono
dice que lo analógico va donde el guion lo pide. Decir dónde, para muchas cadenas, es editar: esto es el guion.

## Lo que se hizo

- **La partitura** (`py/montaje/partitura.py`, archivos `.mesa`): cada línea dice cuándo y qué. Cuándo puede ser en
  segundos, en compases o golpes, en una sección, en el tercio más `fuerte` o más `suave` de la canción, o `cada 4
  compases` con varias cadenas que se turnan. Lo de abajo tapa a lo de arriba; `limpio` deja ver el video tal cual.

```
0 - 4            limpio
4 - 8.5          roto-en-el-golpe
compas 5 - 8     la-luz-llega-tarde       fundido 0.5
fuerte           contorno-con-estela
cada 4 compases  limpio, vhs-de-la-casa, limpio, mio.parche
```

- **`python montaje.py tocar video.mp4 mi-video.mesa`**. Con `--ver` sólo dice qué cae en cada segundo y qué parte del
  video queda tal cual. Con `--proponer` escribe una para empezar, desde la canción y con lo que Miguel ya aprobó.
- **El motor procesa varias cadenas en una pasada**, todas desde el original: nada se recomprime ni pasa por encima de
  otra. Con `--ventana`, una cadena con memoria ahora sólo trabaja cerca de su ventana: antes recorría el video entero.
- El sonido de cada cadena (la cinta, la antena) también entra y sale en su tramo.

## Lo que midió Claude (que no oye)

- Tres cadenas y un `limpio` en cuatro tramos: cada tramo es igual al video hecho sólo con esa cadena.
- Una cadena con memoria que se abre a mitad de camino da lo mismo con pedazos de 8 cuadros o de 48.
- Con una sola cadena, el motor hace lo de antes: los mismos cuadros.
- De paso: el archivo final no es idéntico de una vez a otra aunque los cuadros sí lo sean. Es el codificador, con dos
  hilos por pedazo; pasaba antes también. Para comparar dos versiones del motor hay que comparar cuadros, no archivos.

## Lo que no salió, o quedó afuera

- La partitura corre sobre un video ya hecho. Que el guion de un proyecto la lleve adentro (M9) sigue pendiente, pero
  ahora es un paso corto: el proyecto ya sabe sus compases y sus secciones.
- `--proponer` elige por la energía que dice cada estilo, no por lo que se ve: es para tener algo que corregir.
- No hay panel para verla como una tira.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
