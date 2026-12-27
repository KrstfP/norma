import { useEffect, useRef, useState } from "react";
import { Banner } from "@/components/Banner";
import { FrequencyAxis } from "@/components/FrequencyAxis";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { drawCurve, drawSpectrogramLine } from "@/signal/drawing";
import { type LinkStatus, openLink } from "@/signal/link";
import type { ReceiverState } from "@/signal/messages";

const HISTORY_LINES = 600; // 30 seconds

const STATUS_MESSAGES: Record<LinkStatus, string | null> = {
  connecting: "Connexion au Raspberry Pi…",
  live: null,
  lost: "Connexion au Raspberry Pi perdue. Nouvelle tentative…",
};

export function App() {
  const [status, setStatus] = useState<LinkStatus>("connecting");
  const [receiver, setReceiver] = useState<ReceiverState | null>(null);
  const curve = useRef<HTMLCanvasElement>(null);
  const spectrogram = useRef<HTMLCanvasElement>(null);

  useEffect(
    () =>
      openLink(window.location.host, {
        onStatus: setStatus,
        onState: setReceiver,
        // The signal is drawn outside of React (AD-10).
        onLine: (line) => {
          drawCurve(curve.current!, line);
          drawSpectrogramLine(spectrogram.current!, line);
        },
      }),
    [],
  );

  const message = STATUS_MESSAGES[status];
  return (
    <Tabs defaultValue="spectrum" className="h-screen gap-0">
      <TabsList variant="line" className="m-2">
        <TabsTrigger value="spectrum">Spectre</TabsTrigger>
      </TabsList>
      <TabsContent value="spectrum" className="flex min-h-0 flex-col border-t">
        <Banner receiver={receiver} live={status === "live"} />
        <div className="relative flex min-h-0 flex-1 flex-col">
          <canvas
            ref={curve}
            role="img"
            aria-label="Courbe de spectre"
            className="h-0 min-h-0 w-full flex-[35]"
          />
          <FrequencyAxis receiver={receiver} />
          <canvas
            ref={spectrogram}
            role="img"
            aria-label="Spectrogramme"
            width={2048}
            height={HISTORY_LINES}
            className="h-0 min-h-0 w-full flex-[65] bg-black"
          />
          <div
            role="status"
            className={
              message
                ? "absolute inset-0 grid place-content-center bg-background/80 text-xl"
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
