import { expect, test } from "vitest";
import { COLORS, INFERNO } from "./inferno";

test("the colour map matches the published Inferno values", () => {
  expect(COLORS).toBe(256);
  const color = (i: number) => [...INFERNO.subarray(3 * i, 3 * i + 3)];
  expect([color(0), color(128), color(255)]).toEqual([
    [0, 0, 4],
    [188, 55, 84],
    [252, 255, 164],
  ]);
});
