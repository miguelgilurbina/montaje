# 42 · La voz en una sala

**Fecha:** 2026-12-14 · issue #4

## Idea

Que una charla grabada con un celular desde el público se entienda mejor y sin el ruido de la sala. `limpiar-voz`
estaba hecho para una voz en off grabada de cerca: baja lo que hay entre palabras, pero nada debajo de la voz, y deja
las pausas mudas, que contra una sala suena picado.

## Material

Una charla de 24 minutos con micrófono de mano y parlante, grabada con un celular desde el público (estéreo, 48 kHz). No
está en el repo. Para saber la verdad de cada medida, además: voz sintética con ruido de esa misma sala y con eco
puesto a mano.

## Lo que se hizo

El perfil `sala` (`py/montaje/sala.py`): el mejor micrófono, el ruido fuera también bajo la voz, las pausas bajas pero
no mudas, tono y nivel. Acepta un video o una lista de tramos, cambia el sonido sin recodificar la imagen, informa y
deja la versión sin limpiar a la misma sonoridad.

```powershell
python montaje.py limpiar-voz charla.mp4 --perfil sala --tramos 8:36.8-8:55.7,9:32.3-9:37.3 --video clip.mp4 --lufs -14
```

## Lo que midió Claude (que no oye)

El issue traía una cadena de ffmpeg ya probada y pedía no dar sus cifras por buenas. Vuelta a medir:

- **Su cadena se comía consonantes.** De la voz suave dentro de las palabras, el 6,3 % bajaba más de 3 dB; con el
  perfil nuevo, 0,0 %. El issue veía menos de 0,2 dB de cambio por banda y era cierto: ese promedio lo mandan las
  vocales. Por eso el informe dice además cuántos sonidos suaves bajaron.
- **Atrasaba el sonido 30 ms** respecto de la imagen: 25 de `afftdn` y 5 de `alimiter` (que con `latency=1` no atrasa).
- **Sólo servía para esa grabación.** El nivel del ruido iba escrito a mano (`nf=-55`): con la voz 10 dB sobre el
  ruido, `afftdn` quitaba 0,6 dB en las pausas. El reductor propio quita unos 7 dB con cualquier nivel, y debajo de la
  voz mejora 3 dB cuando el ruido es fuerte.
- **La pausa de muestra traía voz.** Empezaba pegada al final de una frase y en sus primeras décimas sonaba hasta 12 dB de cola.
  La herramienta busca la más quieta.
- **Mezclar los dos micrófonos quita 3,7 dB de voz entre 1 y 4 kHz**: se cancelan. Usar el mejor es la mejora más
  grande de todas y no cuesta nada. Combinarlos con más cuidado (un haz por frecuencia) no ganó.
- **En un celular el sonido empieza después que la imagen** (77 ms en éste). Leído sin cuidado, volvía adelantado. La
  primera prueba que escribí no lo veía, porque medía con el mismo lector que podía estar roto; ahora mide por otro
  camino.
- **El celular guarda las coordenadas de dónde se grabó**, y ffmpeg las copia a cada video que sale de ahí. `--video`
  las quita.

En el clip de 88 s, a −14 LUFS y en ventanas de 50 ms:

| | Voz (p90) | Pausas (p10) | Distancia | Errores al transcribir |
|---|---|---|---|---|
| Sin limpiar | −9,4 dB | −46,4 dB | 37,1 dB | 46 |
| Perfil `sala` | −10,4 dB | −57,0 dB | 46,5 dB | 46 |
| `sala` con `--eco` | −10,3 dB | −56,4 dB | 46,1 dB | 57 |
| La cadena del issue | −9,9 dB | −67,0 dB | 57,0 dB | 60 |

Los errores son palabras distintas entre lo que oye Whisper (`medium`) y los subtítulos revisados, en una sola pasada:
un indicio, no una medida fina. Las pausas bajan menos que con la cadena del issue a propósito.

La charla entera (24:41) tarda 5 min 33 s y usa 2,7 GB de memoria. El perfil `voz` da el mismo archivo que antes, bit a bit.

## El eco

**No entra un modelo por ahora.** Una décima después de callarse, la voz de esta charla está 33 dB abajo; en una sala
sintética con 0,4 s de reverberación, 24. La cola es corta: lo que suena lejos es el timbre y las pausas.

Sí entra `--eco`, sin modelo (WPE, escrito desde las publicaciones). Con eco puesto a mano y dos micrófonos mejora 5 a
8 dB; con uno solo, 1 a 3. En esta charla casi no cambia nada y la transcripción empeora: no se recomienda aquí.

Para el día en que haya una grabación con cola larga, esto es lo que hay (mirado el 2026-12-14, sin bajar ni probar
nada):

| Opción | Licencia | Qué hay que bajar | Sin tarjeta de video | Eco |
|---|---|---|---|---|
| [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | MIT o Apache 2.0, código y pesos | 27 MB (un `.exe` para Windows, sin Python) y 8 MB del modelo 3 | sí, en tiempo real según sus autores | su página habla de ruido, no de eco |
| [ClearerVoice](https://github.com/modelscope/ClearerVoice-Studio) (MossFormer2, 48 kHz) | Apache 2.0 | 222 MB y PyTorch (216 MB; 2,7 GB para la tarjeta) | sin verificar | ruido; pide `librosa` 0.10, que choca con la de montaje |
| [SGMSE+](https://github.com/sp-uhh/sgmse) | MIT | PyTorch y sus pesos (tamaño sin verificar) | muy lento: es de difusión, con decenas de pasadas | sí: trae un modelo entrenado para quitar eco a 48 kHz |

Descartado: Resemble Enhance (MIT, 713 MB), porque reconstruye la voz y puede inventar sonidos que nadie dijo.

## Lo que dijo Miguel

- «¿no tenemos herramienta para arreglar un poco el audio? mejorarlo y cortar los ruidos atmosféricos»
- «si no lo tenemos, levanta issue en montaje y desarrollamos esa herramienta»

## Veredicto

Por oír.
