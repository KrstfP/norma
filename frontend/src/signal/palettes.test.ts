import { afterEach, expect, test, vi } from "vitest";
import { COLORS, findPalette, loadPalette, PALETTES, savePalette } from "./palettes";

afterEach(() => vi.unstubAllGlobals());

test("the palettes are offered in the order of the contract", () => {
  expect(PALETTES.map(({ label }) => label)).toEqual([
    "Inferno",
    "Viridis",
    "Classique SDR",
    "Gris",
  ]);
});

// Inferno and Viridis: values published by Matplotlib. The others: colours of the mockup, which
// Classique SDR reaches every 51 colours.
test.each([
  ["inferno", { 0: [0, 0, 4], 128: [188, 55, 84], 255: [252, 255, 164] }],
  ["viridis", { 0: [68, 1, 84], 128: [33, 145, 140], 255: [253, 231, 37] }],
  [
    "classic",
    {
      0: [0, 0, 32],
      51: [0, 0, 160],
      102: [0, 160, 255],
      153: [255, 255, 0],
      204: [255, 64, 0],
      255: [255, 255, 255],
    },
  ],
  ["grey", { 0: [0, 0, 0], 100: [100, 100, 100], 255: [255, 255, 255] }],
])("%s has the expected colours", (id, expected) => {
  const { colors } = findPalette(id);
  expect(colors).toHaveLength(3 * COLORS);
  for (const [i, color] of Object.entries(expected)) {
    expect([...colors.subarray(3 * Number(i), 3 * Number(i) + 3)]).toEqual(color);
  }
});

test("the choice is kept, and anything else gives Inferno", () => {
  const stored = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => stored.set(key, value),
  });
  expect(loadPalette().id).toBe("inferno");
  savePalette(findPalette("viridis"));
  expect(loadPalette().id).toBe("viridis");
  stored.set("sdrlab.palette", "jet");
  expect(loadPalette().id).toBe("inferno");
});

test("a browser without storage still gets a palette", () => {
  const refuse = () => {
    throw new Error("denied");
  };
  vi.stubGlobal("localStorage", { getItem: refuse, setItem: refuse });
  savePalette(findPalette("grey"));
  expect(loadPalette().id).toBe("inferno");
});
