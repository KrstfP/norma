import { expect, test } from "vitest";
import { parseMhz } from "./commands";

test.each([
  ["100,3", 100_300_000],
  ["100.3", 100_300_000],
  [" 433.92 ", 433_920_000],
  ["1090", 1_090_000_000],
  ["0,000001", 1],
  ["-5", -5_000_000],
])("%j is a frequency in MHz", (text, hz) => {
  expect(parseMhz(text)).toBe(hz);
});

test.each(["", "abc", "100 MHz", "1 090", "1.090,5", "1e2", "0x64", "Infinity", "."])(
  "%j is not a number",
  (text) => {
    expect(parseMhz(text)).toBeNull();
  },
);

test("a huge number stays a whole number in JSON", () => {
  expect(JSON.stringify(parseMhz("9".repeat(40)))).toMatch(/^\d+$/);
});
