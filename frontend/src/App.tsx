import { useEffect, useRef, useState } from "react";
import { Banner } from "@/components/Banner";
import { SignalView, type SignalViewHandle } from "@/components/SignalView";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { type ReceiverCommand, sendCommand } from "@/signal/commands";
import { type LinkStatus, openLink } from "@/signal/link";
import type { ReceiverState } from "@/signal/messages";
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
  const [receiver, setReceiver] = useState<ReceiverState | null>(null);
  const [refusal, setRefusal] = useState<{ message: string; acceptedHz: number | null } | null>(null);
  const [shownHz, setShownHz] = useState<number | undefined>();
  const [palette, setPalette] = useState(loadPalette);
  const acceptedHz = useRef<number | null>(null);
  const view = useRef<SignalViewHandle>(null);
  const live = status === "live";

  useEffect(
    () =>
      openLink(window.location.host, {
        onStatus: setStatus,
        onState: setReceiver,
        // The signal is drawn outside of React (AD-10).
        onLine: (line) => view.current!.addLine(line),
      }),
    [],
  );

  const centerHz = receiver?.center_frequency_hz;
  if (centerHz !== shownHz) {
    setShownHz(centerHz);
    // A refusal is explained until the next accepted setting or change of band, even from another page. The receiver
    // may still be on its way to a band accepted before the refusal: that one does not count.
    if (refusal && centerHz !== refusal.acceptedHz) setRefusal(null);
  }
  const send = async (command: ReceiverCommand) => {
    const answer = await sendCommand(command);
    if (answer.accepted) {
      acceptedHz.current = command.center_frequency_hz ?? acceptedHz.current;
      setRefusal(null);
    } else if (answer.message && EXPLAINED_REFUSALS.has(answer.code))
      setRefusal({ message: answer.message, acceptedHz: acceptedHz.current });
    return answer.accepted;
  };
  const frequency = useSetting(centerHz, (hz) => send({ center_frequency_hz: hz }));
  const gain = useSetting(receiver?.gain_db, (db) => send({ gain_db: db }));

  const choosePalette = (chosen: Palette) => {
    setPalette(chosen);
    savePalette(chosen);
  };

  const message = STATUS_MESSAGES[status];
  return (
    <Tabs defaultValue="spectrum" className="h-screen gap-0">
      <TabsList variant="line" className="m-2">
        <TabsTrigger value="spectrum">Spectre</TabsTrigger>
      </TabsList>
      <TabsContent value="spectrum" className="flex min-h-0 flex-col border-t">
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
        <div className="relative flex min-h-0 flex-1 flex-col">
          <SignalView
            ref={view}
            receiver={receiver}
            live={live}
            palette={palette}
            wantedFrequencyHz={frequency.wanted}
            onFrequency={frequency.request}
          />
          {/* It lets the mouse through: the reading comes back with the link, even without a move. */}
          <div
            role="status"
            className={
              message
                ? "pointer-events-none absolute inset-0 grid place-content-center bg-background/80 text-xl"
                : undefined
            }
          >
            {message}
          </div>
        </div>
      </TabsContent>
    </Tabs>
  );
}
