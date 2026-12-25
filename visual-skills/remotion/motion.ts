import {Easing, interpolate, spring} from "remotion";

type MotionArgs = {frame: number; fps: number; delay?: number};

/** Deterministic, low-bounce entrance progress (0..1). */
export const crsSpringIn = ({frame, fps, delay = 0}: MotionArgs) =>
  spring({
    frame: frame - delay,
    fps,
    config: {damping: 200, stiffness: 120, mass: 0.8},
  });

/** Clamped premium fade. */
export const crsFadeIn = (frame: number, duration = 18) =>
  interpolate(frame, [0, duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

/** Small scale settle; keep the final text at its intended readable size. */
export const crsScaleIn = (frame: number, duration = 22) =>
  interpolate(frame, [0, duration], [0.96, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

/** Subtle horizontal reveal in pixels. */
export const crsSlideX = (frame: number, distance = 48, duration = 20) =>
  interpolate(frame, [0, duration], [distance, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

/** Stagger helper: 5-frame spacing by default. */
export const crsStaggerDelay = (index: number, step = 5) => index * step;
