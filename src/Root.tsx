import {Composition} from 'remotion';
import {Montaje} from './Montaje';
import {duracionPresentacion, Presentacion} from './presentacion/Presentacion';
import {PRESENTACION_VACIA, type PropsPresentacion} from './presentacion/tipos';
import {TIMELINE_VACIO, type Timeline} from './tipos';

export const Root: React.FC = () => (
  <>
    <Composition
      id="Montaje"
      component={Montaje}
      defaultProps={TIMELINE_VACIO}
      // El timeline manda: duración, cuadros por segundo y lienzo salen de él.
      calculateMetadata={({props}: {props: Timeline}) => ({
        durationInFrames: Math.max(1, props.duracion),
        fps: props.fps,
        width: props.ancho,
        height: props.alto,
      })}
      durationInFrames={TIMELINE_VACIO.duracion}
      fps={TIMELINE_VACIO.fps}
      width={TIMELINE_VACIO.ancho}
      height={TIMELINE_VACIO.alto}
    />
    {/* La presentación de montaje (proyectos/41-presentacion-de-montaje/armar.py le pasa las escenas). */}
    <Composition
      id="Presentacion"
      component={Presentacion}
      defaultProps={PRESENTACION_VACIA}
      calculateMetadata={({props}: {props: PropsPresentacion}) => ({
        durationInFrames: duracionPresentacion(props),
        fps: props.fps,
        width: props.ancho,
        height: props.alto,
      })}
      durationInFrames={duracionPresentacion(PRESENTACION_VACIA)}
      fps={PRESENTACION_VACIA.fps}
      width={PRESENTACION_VACIA.ancho}
      height={PRESENTACION_VACIA.alto}
    />
  </>
);
