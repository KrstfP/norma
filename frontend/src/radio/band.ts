import { roundStation } from "@/signal/commands";
import type { Hover } from "@/signal/hover";

/** Frequencies shown from the left to the right of an element. */
export interface Band {
  lowHz: number;
  highHz: number;
}

/** Where the FM stations are. */
export const FM_BAND: Band = { lowHz: 87_500_000, highHz: 108_000_000 };

/** Return the station nearest to the middle of the pixel under the mouse. */
export const stationAt = ({ pixel, width }: Hover, { lowHz, highHz }: Band): number =>
  roundStation(lowHz + ((pixel + 0.5) / width) * (highHz - lowHz));

/** Return the place of a frequency on the band, as a CSS percentage. */
export const placeOf = (frequencyHz: number, { lowHz, highHz }: Band): string =>
  `${(100 * (frequencyHz - lowHz)) / (highHz - lowHz)}%`;

/** Return the part of `band` that `frame` shows. */
export const cutTo = (band: Band, frame: Band): Band => ({
  lowHz: Math.min(Math.max(band.lowHz, frame.lowHz), frame.highHz),
  highHz: Math.max(Math.min(band.highHz, frame.highHz), frame.lowHz),
});
