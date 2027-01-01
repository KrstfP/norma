import { useId } from "react";
import { Slider } from "@/components/ui/slider";
import { TONE_LIMIT_DB } from "@/radio/settings";

interface SoundSliderProps {
  name: string;
  value: number;
  min?: number;
  max?: number;
  /** The value as the user reads it. */
  text?: string;
  onChange(value: number): void;
  onDoubleClick?(): void;
}

export function SoundSlider(props: SoundSliderProps) {
  const { name, value, min = 0, max = 100, text = `${value}`, onChange, onDoubleClick } = props;
  const labelId = useId();
  return (
    <div className="grid grid-cols-[3.5rem_1fr_3.5rem] items-center gap-2">
      <span id={labelId}>{name}</span>
      <Slider
        className="[&_[data-slot=slider-range]]:bg-display-lit"
        aria-labelledby={labelId}
        aria-valuetext={text}
        min={min}
        max={max}
        value={[value]}
        onValueChange={([chosen]) => onChange(chosen)}
        onDoubleClick={onDoubleClick}
      />
      <span className="text-right tabular-nums text-muted-foreground">{text}</span>
    </div>
  );
}

/** Bass or treble, in dB. A double click puts it back to 0. */
export function ToneSlider(props: Pick<SoundSliderProps, "name" | "value" | "onChange">) {
  const { value, onChange } = props;
  return (
    <SoundSlider
      {...props}
      min={-TONE_LIMIT_DB}
      max={TONE_LIMIT_DB}
      text={`${value > 0 ? "+" : ""}${value} dB`}
      onDoubleClick={() => onChange(0)}
    />
  );
}
