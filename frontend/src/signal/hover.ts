import type { PointerEvent } from "react";

/** Place of the mouse on an element, in whole CSS pixels from its left. */
export interface Hover {
  pixel: number;
  width: number;
}

/** Return the place of the mouse, or null outside of the element: a drag follows it there. */
export function hoverOf(event: PointerEvent<HTMLElement>): Hover | null {
  const { left, top, width, height } = event.currentTarget.getBoundingClientRect();
  const pixel = Math.floor(event.clientX - left);
  const y = event.clientY - top;
  const inside = pixel >= 0 && pixel < width && y >= 0 && y < height;
  return inside ? { pixel, width } : null;
}

/** Style of a text next to the mouse, on the side that has the most room. */
export function besideMouse({ pixel, width }: Hover) {
  const gap = 8;
  return pixel < width / 2 ? { left: pixel + 1 + gap } : { right: width - pixel + gap };
}
