const MAX_TICKS = 8;

export interface Tick {
  label: string;
  /** Place on the axis, from 0 (left) to 1 (right). */
  place: number;
}

/** Round frequencies, in MHz, that fit on the band. */
export function frequencyTicks(centerFrequencyHz: number, sampleRateHz: number): Tick[] {
  const minHz = centerFrequencyHz - sampleRateHz / 2;
  const maxHz = centerFrequencyHz + sampleRateHz / 2;
  const decade = 10 ** Math.floor(Math.log10(sampleRateHz / MAX_TICKS));
  const stepHz = [1, 2, 5, 10]
    .map((factor) => factor * decade)
    .find((step) => sampleRateHz / step <= MAX_TICKS)!;
  const decimals = Math.max(1, 6 - Math.floor(Math.log10(stepHz)));

  const ticks: Tick[] = [];
  // A label on the very edge would be cut.
  for (let hz = (Math.floor(minHz / stepHz) + 1) * stepHz; hz < maxHz; hz += stepHz) {
    ticks.push({ label: (hz / 1e6).toFixed(decimals), place: (hz - minHz) / sampleRateHz });
  }
  return ticks;
}
