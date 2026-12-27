import { expect, test } from "vitest";
import { levelColors } from "./drawing";
import { findPalette } from "./palettes";

const colorAt = (id: string, dbfs: number) => {
  const color = levelColors(findPalette(id)).subarray(-2 * dbfs, -2 * dbfs + 1);
  return [...new Uint8Array(color.buffer, color.byteOffset, 4)];
};

test.each(["inferno", "viridis", "classic", "grey"])("%s spans -100 to -10 dBFS, opaque", (id) => {
  const { colors } = findPalette(id);
  const [lowest, highest] = [[...colors.subarray(0, 3), 255], [...colors.subarray(-3), 255]];
  expect([colorAt(id, -127), colorAt(id, -100)]).toEqual([lowest, lowest]);
  expect([colorAt(id, -10), colorAt(id, 0)]).toEqual([highest, highest]);
});

test("a level between the ends takes the colour at its place", () => {
  // -64 dBFS is at 40 % of the scale: the third colour of Classique SDR.
  expect(colorAt("classic", -64)).toEqual([0, 160, 255, 255]);
  // The simulated noise must stay visible in grey: 8 / 90 of the scale.
  expect(colorAt("grey", -92)).toEqual([23, 23, 23, 255]);
});
