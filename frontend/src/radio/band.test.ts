import { expect, test } from "vitest";
import { cutTo, FM_BAND, placeOf, stationAt } from "./band";

const received = { lowHz: 98_500_000, highHz: 100_900_000 };

test.each([
  // 1,200 pixels: 2 kHz each.
  [{ pixel: 1035, width: 1200 }, received, 100_600_000], // 100.571 MHz
  [{ pixel: 1024, width: 1200 }, received, 100_500_000], // 100.549 MHz
  [{ pixel: 1025, width: 1200 }, received, 100_600_000], // 100.551 MHz
  [{ pixel: 0, width: 900 }, FM_BAND, 87_500_000],
  [{ pixel: 899, width: 900 }, FM_BAND, 108_000_000],
  // An element may end in the middle of a pixel: the station must stay on the scale.
  [{ pixel: 899, width: 899.2 }, FM_BAND, 108_000_000],
])("%o on %o is the station %i", (hover, band, station) => {
  expect(stationAt(hover, band)).toBe(station);
});

test("a frequency has its place on the band", () => {
  expect(placeOf(100_300_000, received)).toBe("75%");
  expect(placeOf(97_750_000, FM_BAND)).toBe("50%");
});

test("the received band is cut at the ends of the scale", () => {
  expect(cutTo(received, FM_BAND)).toEqual(received);
  expect(cutTo({ lowHz: 86_500_000, highHz: 88_900_000 }, FM_BAND)).toEqual({
    lowHz: 87_500_000,
    highHz: 88_900_000,
  });
  expect(cutTo({ lowHz: 106_500_000, highHz: 108_900_000 }, FM_BAND)).toEqual({
    lowHz: 106_500_000,
    highHz: 108_000_000,
  });
});
