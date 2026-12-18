# 51 · Dos fuentes

**Fecha:** 2026-12-14

## Idea

La mesa recibía un solo video. Una consola de mezcla es A y B, y lo que más se hace con ella no es poner efectos: es
pasar de uno a otro, o meter uno dentro del otro.

## Material

El banco del probador (La Añoranza), mezclado consigo mismo. Además, dos videos de prueba distintos, de tres y cuatro
clips de práctica.

## Lo que se hizo

- El aparato **`otra`** (`py/montaje/mezclador.py`) trae un segundo video (o una foto) a ese lugar de la cadena: lo que
  viene después les pasa a los dos juntos. Entra de nueve maneras: solo, sumado, multiplicado, en diferencia, el más
  claro o el más oscuro de los dos, por **llave** (en las sombras, las luces, lo que se mueve, el color, los bordes), por
  **cortina** (seis formas, una o muchas a la vez) y **sin sincronía** (K21).
- **`turno`**, una clavija nueva: 0 y 1 por turnos, cambiando en el golpe. Conectada a la mezcla, corta entre los dos
  videos al compás.
- `--otra VIDEO` en `analogo`.

```powershell
python montaje.py analogo a.mp4 --otra b.mp4 --cadena otra-imagen-en-las-sombras
python montaje.py analogo a.mp4 --otra b.mp4 --cadena a-y-b-por-turnos
```

Siete estilos. Los que miraría primero: **otra imagen en las sombras** y **A y B por turnos**, con dos videos de verdad.

## Lo que midió Claude (que no oye)

- Con `turno`, el cambio cae en el cuadro exacto del golpe (60 cuadros a 30 por segundo, golpes cada 0,5 s: 15, 15, 15 y
  15).
- El segundo video va por número de cuadro: en 8 pedazos o en 2, el resultado es el mismo. Si es más corto, da la vuelta;
  si va a otros cuadros por segundo, respeta su velocidad.
- Las seis cortinas van de nada a todo sin saltos, con una o con siete tablillas.

## Lo que no salió, o quedó afuera

- **El sonido del segundo video no entra.** Mezclar los dos audios pide decidir cómo, y es otra cosa.
- «Consigo mismo» (el más claro entre ahora y dentro de un rato) salió parecido a la estela: la perilla está, el estilo no.
- La vista previa de la consola no tiene el segundo video: `otra` sale «sólo en el render».
- La sincronía perdida está dibujada en la imagen, no en la señal compuesta como decía K21.

## Lo que dijo Miguel

- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
