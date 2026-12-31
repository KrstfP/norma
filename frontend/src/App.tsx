import { useCallback, useEffect, useRef, useState } from "react";
import { Banner } from "@/components/Banner";
import { RadioView } from "@/components/RadioView";
import { SourceProblem } from "@/components/Reception";
import { SignalView, type SignalViewHandle } from "@/components/SignalView";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useRadioSound } from "@/radio/useRadioSound";
import {
  changeMode,
  chooseStation,
  type ReceiverCommand,
  roundStation,
  sendCommand,
} from "@/signal/commands";
import { type LinkStatus, openLink } from "@/signal/link";
import type { BackendState, Mode } from "@/signal/messages";
import { loadPalette, type Palette, savePalette } from "@/signal/palettes";
import { useSetting } from "@/signal/useSetting";

const STATUS_MESSAGES: Record<LinkStatus, string | null> = {
  connecting: "Connexion au Raspberry Pi…",
  live: null,
  lost: "Connexion au Raspberry Pi perdue. Nouvelle tentative…",
};

/** The other refusals come from a mistake of the interface: the user can do nothing about them. */
const EXPLAINED_REFUSALS = new Set<string | undefined>(["frequency_out_of_range", "setting_refused"]);

export function App() {
  const [status, setStatus] = useState<LinkStatus>("connecting");
  const [state, setState] = useState<BackendState | null>(null);
  const [refusal, setRefusal] = useState<{ message: string; acceptedHz: number | null } | null>(null);
  const [modeRefusal, setModeRefusal] = useState<{ message: string; failing: boolean } | null>(null);
  const [stationRefusal, setStationRefusal] = useState<string | null>(null);
  const [shownStationHz, setShownStationHz] = useState<number | undefined>();
  const [shownHz, setShownHz] = useState<number | undefined>();
  const [palette, setPalette] = useState(loadPalette);
  const acceptedHz = useRef<number | null>(null);
  const view = useRef<SignalViewHandle>(null);
  const reception = useRef<number>(undefined);
  const error = state?.source.error ?? null;
  const receiver = state?.limits ? state : null;
  const linked = status === "live";
  const live = linked && !error;
  const mode = state?.mode ?? "spectrum";
  const radio = state?.radio ?? null;
  const sound = useRadioSound(linked ? radio : null, error !== null);

  useEffect(
    () =>
      openLink(window.location.host, {
        onStatus: setStatus,
        onState: (received) => {
          // The number alone is not enough: it starts again with the backend.
          if (received.source.error || received.reception !== reception.current) view.current!.clear();
          reception.current = received.reception;
          setState(received);
        },
        // The signal is drawn outside of React (AD-10).
        onLine: (line) => view.current!.addLine(line),
      }),
    [],
  );

  const showSpectrogram = useCallback(
    (canvas: HTMLCanvasElement) => view.current!.addSpectrogram(canvas),
    [],
  );

  const centerHz = receiver?.center_frequency_hz;
  if (centerHz !== shownHz) {
    setShownHz(centerHz);
    // A refusal is explained until the next accepted setting or change of band, even from another page. The receiver
    // may still be on its way to a band accepted before the refusal: that one does not count.
    if (refusal && centerHz !== refusal.acceptedHz) setRefusal(null);
    setModeRefusal(null);
  }
  // It is about settings that the receiver takes back on its return.
  if (refusal && error) setRefusal(null);
  if (stationRefusal && error) setStationRefusal(null);
  const stationHz = radio?.station_frequency_hz;
  if (stationHz !== shownStationHz) {
    setShownStationHz(stationHz);
    setStationRefusal(null);
  }
  // It also ends when the radio plays, and when the receiver fails or returns.
  if (modeRefusal && (radio || modeRefusal.failing !== (error !== null))) setModeRefusal(null);
  const forgetRefusals = () => {
    setRefusal(null);
    setModeRefusal(null);
    setStationRefusal(null);
  };
  const send = async (command: ReceiverCommand) => {
    const answer = await sendCommand(command);
    if (answer.accepted) {
      acceptedHz.current = command.center_frequency_hz ?? acceptedHz.current;
      forgetRefusals();
    } else if (answer.message && EXPLAINED_REFUSALS.has(answer.code))
      setRefusal({ message: answer.message, acceptedHz: acceptedHz.current });
    return answer.accepted;
  };
  const frequency = useSetting(centerHz, (hz) => send({ center_frequency_hz: hz }));
  const gain = useSetting(receiver?.gain_db, (db) => send({ gain_db: db }));

  const station = useSetting(stationHz, async (hz) => {
    const answer = await chooseStation(hz);
    if (answer.accepted) forgetRefusals();
    else setStationRefusal(answer.message ?? null);
    return answer.accepted;
  });

  const openTab = async (wanted: Mode) => {
    // During the click, or the browser would block the sound.
    if (wanted === "fm_radio") sound.unlock();
    const answer = await changeMode(wanted);
    if (answer.accepted) forgetRefusals();
    else setModeRefusal(answer.message ? { message: answer.message, failing: error !== null } : null);
  };

  const choosePalette = (chosen: Palette) => {
    setPalette(chosen);
    savePalette(chosen);
  };

  const message = STATUS_MESSAGES[status] ?? (error && <SourceProblem error={error} />);
  const alerts = (
    <>
      {live && receiver?.saturated && (
        <p role="alert" className="bg-red-900 px-3 py-1.5 text-sm text-red-50">
          Saturation : baisse le gain. Certains signaux affichés peuvent être faux.
        </p>
      )}
      {live && refusal && (
        <p role="alert" className="bg-amber-900 px-3 py-1.5 text-sm text-amber-50">
          {refusal.message}
        </p>
      )}
    </>
  );
  return (
    // Every page shows the active mode (AD-16). Moving through the tabs with the keyboard must not change it.
    <Tabs
      value={mode}
      activationMode="manual"
      onValueChange={(value) => void openTab(value as Mode)}
      className="h-screen gap-0"
    >
      <TabsList variant="line" className="m-2">
        <TabsTrigger value="spectrum">Spectre</TabsTrigger>
        <TabsTrigger value="fm_radio">Radio</TabsTrigger>
      </TabsList>
      {linked && modeRefusal && (
        <p role="alert" className="bg-amber-900 px-3 py-1.5 text-sm text-amber-50">
          {modeRefusal.message}
        </p>
      )}
      {/* It stays in the page behind the radio, and keeps its picture. */}
      <TabsContent
        value="spectrum"
        forceMount
        className="flex min-h-0 flex-col border-t data-[state=inactive]:hidden"
      >
        {radio === null && (
          <Banner
            receiver={receiver}
            live={live}
            wantedFrequencyHz={frequency.wanted}
            wantedGainDb={gain.wanted}
            onFrequency={frequency.request}
            onGain={gain.request}
            palette={palette}
            onPalette={choosePalette}
          />
        )}
        {radio === null && alerts}
        <div className="relative flex min-h-0 flex-1 flex-col">
          <div className={`flex min-h-0 flex-1 flex-col ${linked && error ? "invisible" : ""}`}>
            <SignalView
              ref={view}
              receiver={receiver}
              live={live}
              palette={palette}
              wantedFrequencyHz={frequency.wanted}
              onFrequency={frequency.request}
            />
          </div>
          {/* It lets the mouse through: the reading comes back with the link, even without a move. */}
          <div
            role="status"
            className={
              message
                ? "pointer-events-none absolute inset-0 grid place-content-center gap-2 bg-background/80 px-8 text-center text-xl"
                : undefined
            }
          >
            {radio === null && message}
          </div>
        </div>
      </TabsContent>
      <TabsContent
        value="fm_radio"
        className="flex min-h-0 flex-col overflow-auto border-t data-[state=inactive]:hidden"
      >
        {radio && (
          <>
            {alerts}
            <RadioView
              radio={radio}
              receiver={receiver}
              live={live}
              sound={sound}
              problem={message}
              refusal={stationRefusal}
              wantedStationHz={station.wanted}
              wantedGainDb={gain.wanted}
              spectrogramRef={showSpectrogram}
              onStation={(hz) => void station.request(roundStation(hz))}
              onGain={gain.request}
            />
          </>
        )}
      </TabsContent>
    </Tabs>
  );
}
