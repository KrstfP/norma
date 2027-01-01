import type { ReactNode } from "react";

const WIDTH = 58;
const POINT_WIDTH = 10;

// The seven segments of a digit, from the top clockwise, then the middle one.
const SEGMENTS = {
  a: "M12 2H48L42 10H18Z",
  b: "M50 4V47L42 43V12Z",
  c: "M50 53V96L42 88V57Z",
  d: "M12 98H48L42 90H18Z",
  e: "M10 53V96L18 88V57Z",
  f: "M10 4V47L18 43V12Z",
  g: "M14 50L20 46H40L46 50L40 54H20Z",
};
const LIT = ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg"];

/** `character` is a digit, or a space for a digit that is off. */
function Digit({ character, x }: { character: string; x: number }) {
  const lit = character === " " ? "" : LIT[Number(character)];
  return (
    <g transform={`translate(${x})`}>
      {Object.entries(SEGMENTS).map(([name, path]) => (
        <path
          key={name}
          d={path}
          className={lit.includes(name) ? "fill-display-lit" : "fill-display-unlit"}
        />
      ))}
    </g>
  );
}

function FrequencyDigits({ frequencyHz }: { frequencyHz: number }) {
  const text = (frequencyHz / 1e6).toFixed(1);
  const [whole, decimal] = text.padStart(5).split(".");
  const pointX = whole.length * WIDTH;
  return (
    <svg
      role="img"
      aria-label={`${text} MHz`}
      viewBox={`0 0 ${pointX + POINT_WIDTH + WIDTH} 100`}
      className="h-[122px] drop-shadow-[0_0_7px_#5ff2d266]"
    >
      {[...whole].map((character, index) => (
        <Digit key={index} character={character} x={index * WIDTH} />
      ))}
      <rect x={pointX - 1} y={89} width={9} height={9} className="fill-display-lit" />
      <Digit character={decimal} x={pointX + POINT_WIDTH} />
    </svg>
  );
}

/** Off, its text is only a drawing: assistive technologies do not see it. */
function Lamp({ name, lit }: { name: string; lit: boolean }) {
  return lit ? (
    <span role="img" aria-label={name}>
      {name}
    </span>
  ) : (
    <span aria-hidden className="text-display-lit/18">
      {name}
    </span>
  );
}

interface StationDisplayProps {
  frequencyHz: number;
  stereo: boolean;
  mono: boolean;
  muted: boolean;
  name: string | null;
  text: string | null;
  /** Why the station asked for is refused, in place of the text. */
  refusal: string | null;
  /** Why the radio does not play, in place of the name and of the text. */
  problem: ReactNode;
  /** What fills the space on the right of the lamps. */
  analyser: ReactNode;
  /** What comes below the text. */
  children: ReactNode;
}

/** The front of a car radio. */
export function StationDisplay(props: StationDisplayProps) {
  const { frequencyHz, stereo, mono, muted, name, text, refusal, problem, analyser, children } = props;
  return (
    <div className="min-w-0 bg-[repeating-linear-gradient(0deg,#0000_0_2px,#5ff2d206_2px_3px)] px-7.5 py-6 text-display-lit">
      <div className="flex items-end gap-4">
        <FrequencyDigits frequencyHz={frequencyHz} />
        <div className="grid gap-2 font-mono text-[15px] font-semibold">
          <Lamp name="STEREO" lit={stereo} />
          <Lamp name="MONO" lit={mono} />
          <Lamp name="MUET" lit={muted} />
          <span aria-hidden>MHz</span>
        </div>
        {analyser}
      </div>
      <div role="status" className="mt-5 min-h-18 font-mono text-xl text-display-text">
        {problem || (
          <>
            <div
              role="group"
              aria-label="Nom de la station"
              className={`h-11 leading-11 whitespace-pre ${name ? "text-[38px] font-semibold tracking-[0.12em]" : "opacity-60"}`}
            >
              {name ?? "En attente du nom de la station…"}
            </div>
            {refusal ? (
              <p className="text-[17px]">{refusal}</p>
            ) : (
              <div
                role="group"
                aria-label="Texte de la station"
                className="min-h-7 text-[17px] whitespace-pre-wrap"
              >
                {text}
              </div>
            )}
          </>
        )}
      </div>
      {children}
    </div>
  );
}
