import { useRef, useState, useEffect } from "react";
import { ArrowUp, Mic, Square, Volume2, VolumeX } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Api } from "@/lib/api";
import { reportTyping } from "../mascot";
import { muted, setMuted } from "../voice/speak";
import { canRecord, useRecorder } from "../voice/useRecorder";

const MIC = {
  idle: "Start voice input",
  starting: "Starting the microphone",
  recording: "Stop recording",
  sending: "Turning speech into text",
};
export function Composer({
  send,
  disabled,
  starters,
  usual,
  voice,
}: {
  send: (text: string, spoken: boolean) => void;
  disabled: boolean;
  starters: boolean;
  usual?: string | null; // The usual order of this meal time, offered first.
  voice?: Api; // Set only when the server offers voice input.
}) {
  // A craving picked on the landing page waits here through sign-up.
  const [text, setText] = useState(
    () => globalThis.sessionStorage?.getItem("twiggy-draft") ?? "",
  );
  useEffect(() => globalThis.sessionStorage?.removeItem("twiggy-draft"), []);
  const field = useRef<HTMLInputElement>(null);
  // True while the box holds words that came from the microphone, edited or not.
  const spoken = useRef(false);
  const [quiet, setQuiet] = useState(() => !!voice && muted());
  const recorder = useRecorder(voice, (heard) => {
    spoken.current = true;
    setText((typed) =>
      [typed.trim(), heard].filter(Boolean).join(" ").slice(0, 4096),
    );
    field.current?.focus();
  });
  const mic = !!voice && canRecord();
  const busy = recorder.state !== "idle";
  return (
    <div className="composer stack">
      {starters && (
        <div className="cluster starters">
          {[
            ...(usual ? [usual] : []),
            "Something spicy under ₹300",
            "Lunch within 30 minutes",
            "Help me choose dinner",
          ].map((s) => (
            <Button
              key={s}
              variant="outline"
              className="pill"
              onClick={() => {
                spoken.current = false;
                setText(s);
                field.current?.focus();
              }}
            >
              {s}
            </Button>
          ))}
        </div>
      )}
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          if (disabled || busy || !text.trim()) return;
          send(text.trim(), spoken.current);
          spoken.current = false;
          setText("");
          field.current?.focus();
        }}
      >
        <input
          aria-label="Message Genie"
          ref={field}
          placeholder="Ask Genie about your meal…"
          value={text}
          maxLength={4096}
          onChange={(e) => {
            if (!e.target.value) spoken.current = false;
            setText(e.target.value);
            reportTyping();
          }}
        />
        {mic && (
          <>
            <Button
              type="button"
              variant="outline"
              aria-label={MIC[recorder.state]}
              disabled={recorder.state !== "recording" && (disabled || busy)}
              onClick={recorder.toggle}
            >
              {recorder.state === "recording" ? <Square /> : <Mic />}
            </Button>
            <Button
              type="button"
              variant="ghost"
              aria-label={
                quiet ? "Unmute spoken replies" : "Mute spoken replies"
              }
              onClick={() => {
                setMuted(!quiet);
                setQuiet(!quiet);
              }}
            >
              {quiet ? <VolumeX /> : <Volume2 />}
            </Button>
          </>
        )}
        <Button
          aria-label="Send message"
          disabled={disabled || busy || !text.trim()}
          type="submit"
        >
          <ArrowUp />
        </Button>
      </form>
      {mic && (
        <p
          role="status"
          // No pill while there is nothing to say.
          className={
            recorder.state === "recording" || recorder.state === "sending"
              ? "working"
              : undefined
          }
        >
          {recorder.state === "recording"
            ? "Listening… tap stop when done."
            : recorder.state === "sending"
              ? "Turning speech into text…"
              : ""}
        </p>
      )}
      {recorder.error && <p role="alert">{recorder.error}</p>}
    </div>
  );
}
