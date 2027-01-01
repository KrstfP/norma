import { afterEach, expect, test, vi } from "vitest";
import { loadSettings, parseSettings, saveSettings } from "./settings";

const START = { volume: 60, bass: 0, treble: 0, muted: false, mono: false };
const CHOSEN = { volume: 0, bass: -10, treble: 10, muted: true, mono: true };

afterEach(() => vi.unstubAllGlobals());

test("the limits of each setting are kept", () => {
  expect(parseSettings(JSON.stringify(CHOSEN))).toEqual(CHOSEN);
  expect(parseSettings('{"volume": 100}')).toEqual({ ...START, volume: 100 });
});

test.each([
  ["nothing", null],
  ["a cut text", '{"volume": 3'],
  ["null", "null"],
  ["a number", "5"],
  ["a list", "[1, 2]"],
  ["values beyond the limits", '{"volume": 101, "bass": -11, "treble": 11}'],
  ["other types", '{"volume": "30", "bass": true, "treble": null, "muted": 1, "mono": "true"}'],
  ["fractions", '{"volume": 30.5, "bass": 0.1, "treble": 1e999}'],
])("%s gives the first values", (_name, text) => {
  expect(parseSettings(text)).toEqual(START);
});

test("a wrong setting leaves the others as they are", () => {
  expect(parseSettings('{"volume": 30, "bass": 99, "mono": true}')).toEqual({
    ...START,
    volume: 30,
    mono: true,
  });
});

test("the settings come back from the browser, which may refuse to keep them", () => {
  const stored = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => stored.set(key, value),
  });
  saveSettings(CHOSEN);
  expect(loadSettings()).toEqual(CHOSEN);

  const refuse = () => {
    throw new Error("denied");
  };
  vi.stubGlobal("localStorage", { getItem: refuse, setItem: refuse });
  saveSettings(CHOSEN);
  expect(loadSettings()).toEqual(START);
});
