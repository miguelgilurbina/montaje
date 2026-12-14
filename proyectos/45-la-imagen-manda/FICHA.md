# 45 · La imagen manda

**Fecha:** 2026-12-14

## Idea

Una clavija mueve una perilla entera, igual en todo el cuadro. Un mapa dice, punto por punto, cuánto: es lo que separa a
un sintetizador de un filtro. Que la imagen decida dónde pasa algo, de qué instante es cada lugar y hacia dónde se corre.

## Material

El banco del probador (La Añoranza). Como el banco casi no se mueve, además un video de prueba de 12 s con cuatro clips
de práctica de mucho movimiento y tres cortes.

## Lo que se hizo

Hacer que cada perilla de cada aparato aceptara un mapa era rehacer la mesa. El atajo: que el mapa actúe al final, sobre
lo que sale de la cadena. Así sirve para todos los aparatos a la vez (`py/montaje/mapas.py`).

- **Dónde**: la barra `cruce` aprendió `donde`: lo que hizo la cadena entra sólo en lo claro, lo oscuro, lo que tiene
  color, lo que se mueve o los bordes (`al_reves`: en todo lo demás).
- **Cuándo**: `tiempo`. Cada punto muestra un instante distinto, hasta dos segundos atrás, según la luz, la distancia al
  centro, la altura, el lado o unas nubes; seguido o en escalones.
- **Hacia dónde**: `desplazar`. Empuja la propia luz, unas nubes (el agua) o un vidrio acanalado.

Ocho estilos.

## Lo que apareció sin buscarlo

**`tiempo` vuelve transición a cualquier corte.** Como cada lugar viene de un instante distinto, en un corte conviven las
dos tomas: con el mapa de la luz, la nueva entra por las sombras y la anterior se queda en las luces; con el del centro,
se abre en círculo. No hay que marcar dónde está el corte ni editar nada: sirve sobre un video ya terminado. Es lo que
miraría primero (`la-luz-llega-tarde`, `el-corte-en-anillos`), pero sobre un video con cortes: el banco tiene uno solo.

## Lo que midió Claude (que no oye)

- Con un video cuyo gris dice qué cuadro es: a la izquierda el cuadro 60, a la derecha el 30, y en el medio todos los
  demás, sin saltarse ninguno.
- Procesar desde el principio o desde la mitad da el mismo cuadro, bit a bit, también con dos `tiempo` seguidos.
- Cada mapa de `cruce` toca donde dice y deja lo demás intacto (a 2 niveles de 255).

## Lo que no salió, o quedó afuera

- En el banco, los cuatro que dependen del movimiento se ven poco. No es defecto del estilo sino del banco: sus clips van
  a cámara lenta.
- `tiempo` guarda dos segundos de video por proceso: unos 170 MB a 720 p y 380 a 1080, por cada uno de los procesos.
- La vista previa de la consola no muestra `tiempo` (no guarda cuadros), y el movimiento lo compara sólo con el cuadro
  anterior.

## Lo que dijo Miguel

- «me gustaría seguir viendo cómo seguir desarrollando las capacidades sintetizador de vídeo»
- «sacar más filtros y formas de editar y modificar video»

## Veredicto

Por juzgar.
