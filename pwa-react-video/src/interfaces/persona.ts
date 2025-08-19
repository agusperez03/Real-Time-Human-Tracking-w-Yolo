export interface FrameData {
  position: [number | null, number | null];
  bbox: [number | null, number | null, number | null, number | null];
  movimiento: boolean;
  angulo: number;
}

export interface Frames {
  [frameNumber: string]: FrameData;
}

export interface Persona {
  id_persona: number;
  frames: Frames;
}
  