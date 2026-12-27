import { expect, test } from "vitest";
import { frequencyTicks } from "./axis";

test("the ticks are round frequencies at their place", () => {
  const ticks = frequencyTicks(100_000_000, 2_400_000);
  expect(ticks.map(({ label }) => label)).toEqual(["99.0", "99.5", "100.0", "100.5", "101.0"]);
  expect(ticks[0].place).toBeCloseTo(0.2 / 2.4);
  expect(ticks[2].place).toBeCloseTo(0.5);
});

test("a narrow band gets enough decimals to tell its ticks apart", () => {
  const labels = frequencyTicks(433_920_000, 100_000).map(({ label }) => label);
  expect(labels).toEqual(["433.88", "433.90", "433.92", "433.94", "433.96"]);
});
