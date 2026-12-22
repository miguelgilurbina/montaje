# Versiones

Lo que trae cada versión de montaje, de la más nueva a la más vieja. *English: release notes, newest first.*

## Cómo se versiona

- La versión vive en un solo lugar, `package.json`; `python montaje.py --version` y la portada del panel la leen de ahí.
- Se numera con [versionado semántico](https://semver.org/lang/es/): mientras empiece en `0.`, cualquier versión puede
  cambiar cómo se escribe un `proyecto.json`, un estilo o un timeline, y lo dice aquí.
- Las de prueba llevan su etapa: `0.1.0-alfa`, después `-beta`. Cada versión publicada tiene su etiqueta en git
  (`v0.1.0-alfa`) y su entrada en esta página.
- Lo que entra a `main` y todavía no tiene versión se anota en «Por publicar», arriba de todo.

## Por publicar

### La guía de síntesis

- `guia`: una página para aprender las siete formas clásicas de hacer video con perillas, cada una con su máquina,
  obras para buscar (revisadas en sus fuentes), los aparatos de la mesa que la hacen (en vivo en la consola o sólo al
  renderizar) y una muestra con una sola perilla girando, con un dial que sigue al video. Al final, el mapa: cuántos
  estilos de la galería caen en cada forma. El texto es `direccion/guia-sintesis.html`; las cifras se miden al armarla.

### Las clavijas y el parche

- Cualquier perilla de número de la mesa se puede mover sola: con el bajo, el golpe, las voces, un vaivén, el azar o la
  luz del cuadro (`--clavija "cinta.tracking = bajo*0.6"`, o `clavijas` dentro de cada aparato). En la consola, un
  agujero debajo de cada perilla, con la vista previa al compás de la fuente.
- `parche`: una cadena escrita en líneas que se leen, de ida y de vuelta (`python montaje.py parche <estilo>`,
  `--cadena mio.parche`, y un panel en la consola).
- Siete estilos que se mueven con la canción, para juzgar.
- Arreglado: lo grabado a mano en la consola que subía una realimentación podía dejar una costura entre pedazos.

### Las fuentes del sintetizador

- Tres aparatos: `oscilador` (la imagen que sale de una onda, y que otra imagen puede torcer), `pliegue` (la curva de
  tonos doblada) y `contorno` (sólo los bordes), también en la vista previa de la consola.
- `--sin-material`: un video hecho de la nada, con `--audio` para que una canción lo mueva.
- Nueve estilos, cuatro de ellos sin video de entrada.

### La imagen manda

- La barra `cruce` sabe dónde: lo que hizo la cadena entra sólo en lo claro, lo oscuro, lo que tiene color, lo que se
  mueve o los bordes.
- `tiempo`: cada punto de la imagen muestra un instante distinto. Sobre un video ya editado, vuelve transición a cada
  corte sin tocarlo.
- `desplazar`: el vidrio acanalado, el agua y la luz que se derrama.
- Ocho estilos.

### Dos fuentes

- `--otra VIDEO`: un segundo video en la mesa, por el aparato `otra`: por llave, en cortinas, sumado, sin sincronía o por
  turnos en el golpe (`turno`, una clavija nueva).
- Siete estilos.

### La partitura de la mesa

- `tocar`: un video por la mesa según un archivo `.mesa`, donde cada línea dice cuándo (segundos, compases, secciones,
  `fuerte`, `cada 4 compases`) y qué cadena. Todo sale de una pasada. `--ver` la revisa sin renderizar y `--proponer`
  escribe una para empezar.
- `--ventana` con una cadena que recuerda es más rápido: ya no recorre el video entero.
- Arreglado: dos probadores a la vez ya no se borran el registro.

### El grabado

- El aparato `grabado`: la imagen hecha de líneas o de puntos sobre una plancha, en cobre, en madera (a una o a dos
  planchas), al aguafuerte con aguatinta o picada a golpes. Las líneas siguen la forma y no tiemblan: cuelgan de una
  rejilla fija que la imagen sólo dobla.
- `rasgos`: una cara en penumbra no se pierde debajo de las líneas. Los ojos, la nariz y la boca se dibujan enteros, y la
  línea se aprieta donde hacen falta.
- `tallar`: la imagen se graba sola sobre el papel en blanco, con el video andando y el buril sonando.
- Ocho estilos en la galería, por juzgar (experimento 48).

### Óptica y aire

- Seis aparatos que no cambian con qué se filmó, sino dónde y cuándo pasa lo que se ve: `lluvia` (gotas que son lentes,
  que corren y dejan su camino en el vaho), `sombra` (hojas, palma, persiana o ventana, y los faros de un carro que pasa),
  `buceo` (el fondo del mar), `haz` (la luz con polvo), `maqueta` (el foco de miniatura) y `mano` (la cámara llevada por
  una persona, que también le da vida a una foto).
- Con su sonido: la lluvia, el follaje con la misma ráfaga, el carro que pasa y la canción oída desde abajo del agua.
- Ocho estilos, para juzgar.

### La gráfica popular y el color a mano

- Cinco aparatos de calle: `estencil` (planchas con sus puentes, aerosol y chorreo sobre bloque o cal, y la pared que se
  pinta al empezar), `afiche` (la foto en negro sobre dos tintas mezcladas en el rodillo, con letras de madera),
  `multigrafo` (la hoja violeta, una copia más pálida cada tanto), `recorte` (papeles apilados) y `picado` (la imagen
  calada, con viento).
- Dos del color hecho a mano: `coloreada` (la foto pintada con anilinas, en el álbum) y `autocromo` (la placa de 1907).
- Ocho estilos, para juzgar. Suenan la lata y el tambor.

### Más aparatos raros

- `nipkow`: la televisión de disco, con treinta líneas curvas de neón y el motor que pierde el paso; uno o varios discos.
- `camarita`: la cámara de juguete que grababa video en un cassette de audio, con pilas que se gastan.
- `vectores`: los contornos de la imagen dibujados por un haz, y el audio del video corriendo por ellos.
- `reaccion`: manchas, laberintos y corales que crecen desde la luz de la imagen; también como máscara de la cadena.
- Dos ruidos nuevos (`sonido: motor`) y ocho estilos.

### La voz grabada en una sala

- `limpiar-voz --perfil sala`: para una charla o una entrevista grabada de lejos. Elige el mejor micrófono del celular,
  quita el ruido también debajo de la voz (lo aprende de una pausa de la misma grabación) y baja las pausas sin dejarlas
  mudas. Acepta un video o una lista de tramos, devuelve el video con la imagen sin recodificar, informa qué cambió y
  deja la versión sin limpiar a la misma sonoridad, para comparar.
- `--eco`, optativo: baja la cola de la sala en grabaciones con dos micrófonos, sin modelo ni descarga.
- `--lufs` en los dos perfiles. El perfil de siempre (`voz`) suena igual que antes.

### Pantallas

- Seis aparatos nuevos en la mesa, la imagen vista en otros soportes: `vigilancia` (una cámara o cuatro por turnos),
  `tablero` (bombillas, discos que se dan vuelta, paletas que caen), `teletexto`, `cristal` (los cuatro verdes de una
  consola de bolsillo), `letras` (la máquina de escribir, o un texto que se prende con la luz) y `vitrina` (la pared de
  televisores de una tienda). Ocho estilos por juzgar (experimento 46).
- Los tableros de discos y de paletas suenan: un golpe por cada pieza que se mueve en la imagen.
- Las cuadrículas no hierven: con una imagen quieta y ruidosa, casi ninguna celda cambia.

### El archivo roto

- Cinco aparatos nuevos en la mesa, en `averia.py`: `orden` (los pixeles ordenados por su luz, que viajan a su lugar y
  vuelven), `regrabado` (el JPEG guardado cientos de veces), `escaner` (la foto que se mueve mientras baja la luz),
  `lectura` (los bytes con otro ancho, otra paleta o repetidos) y `ventana` (la que se cuelga y deja su rastro).
- Rompen en momentos, con un descanso entre uno y otro (`cada`, `dura`); fuera de ellos la imagen no se toca.
- Suenan el motor del escáner y la canción que se queda pegada cuando el computador se cuelga.
- Ocho estilos en la galería (experimento 47). En la consola de diales salen sólo en el render.

### El material en la nube

- `traer <p> --serie <nombre> --soltar`: al terminar un video, borra de este computador el material que bajó de Cantera
  y sigue guardado allá. Con Cantera guardando en la nube, un video ocupa espacio sólo mientras se trabaja.

## 0.1.0-alfa · 2026-12-14

La primera versión que se anuncia. Se probó en Windows 11 con Node 22, Python 3.13 y ffmpeg 8; macOS y Linux, sin
probar.

### La identidad

- La marca: MONTAJE cortado y empalmado, con la franja de la carta corriendo por el corte (`python montaje.py
  identidad`, `MARCA.md`).
- El panel en la sala: gris neutro para juzgar el color, tres tipografías libres guardadas en el repo, siete mundos de
  aparatos con su color y el veredicto con forma y palabra (● sí, ◐ a medias, ○ no).

### El montaje al pulso

- La canción leída como números (golpes, compases, energía, secciones, tonalidad) y los cortes que la siguen.
- Modos para fotos (`collage`, `cinta`, `actos`, `superposicion`, `secuencia`), para clips (`pulso`) y para un guion
  con voz (`planos`).
- Momentos por compás, transiciones, síntesis en código (grano, fugas de luz, tintas, rótulos), gestos de tiempo.
- El guion en palabras: `guion` lo parte en tramos y propone estilos; `tomas` hace la lista de tomas.

### La mesa analógica

- Aparatos simulados en su señal: la cinta, la antena, el tubo, la cámara de video, el corrector de base de tiempo,
  la casetera, el video arte, la película (Super 8, 16 mm, 35 mm, proyector), lo digital temprano, la lente, el
  etalonaje con tablas de color, la imprenta, la fotografía de antes, la radio, el cine mudo y los juguetes ópticos.
- Cada aparato con sus referencias (`direccion/ANALOGO.md`) y, cuando tiene un momento audible, su sonido.

### La consola de diales

- `/consola` en el panel: el video pasa en vivo por la cadena de aparatos y cada perilla se gira con el mouse, el
  teclado o un controlador MIDI. Lo que se gira con el video corriendo queda grabado y el motor lo renderiza igual.
- Una sesión guardada se abre desde la dirección: `/consola?sesion=<nombre>`.

### La galería

- Cada estilo con su receta, su muestra en el mismo banco (el probador) y el veredicto de quien dirige; elegir entre
  dos; la galería de textos con tipografías libres.

### La música

- `componer` escribe una canción en código, sin derechos de nadie, y ahora por secciones (`forma`: qué suena en cada
  una y si entra con un golpe); sin `forma`, escribe lo mismo que antes.

### La presentación

- El video que presenta montaje (experimento 41) está hecho con montaje mismo: la composición `Presentacion` dibuja
  la interfaz con los componentes del panel, y `proyectos/41-presentacion-de-montaje/armar.py` lo arma de punta a punta.

### Para probar

- `python montaje.py demo`: material de prueba hecho con código, CC0.
- `python montaje.py --version`.

### Lo que todavía no

- El manual de usuario y una prueba desde cero en otra máquina.
- La consola como página para probar en el navegador sin instalar nada.
