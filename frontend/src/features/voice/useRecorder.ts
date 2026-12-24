import { useEffect, useRef, useState } from "react";
import { Api, message } from "@/lib/api";
import { hush, unlockSpeech } from "./speak";

export type Recording = "idle" | "starting" | "recording" | "sending";
const LIMIT_MS = 60_000;

export const canRecord = () =>
  typeof MediaRecorder !== "undefined" && !!navigator.mediaDevices;

// Tap to start, tap to stop. The words come back as text for the person to check.
export function useRecorder(
  api: Api | undefined,
  heard: (text: string) => void,
) {
  const [state, setState] = useState<Recording>("idle");
  const [error, setError] = useState("");
  const current = useRef<MediaRecorder | undefined>(undefined);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (current.current?.state === "recording") current.current.stop();
    };
  }, []);

  async function send(chunks: Blob[], type: string) {
    setState("sending");
    try {
      const { text } = await api!.request<{ text: string }>(
        "/voice/transcriptions",
        "POST",
        new Blob(chunks, { type }),
      );
      if (!alive.current) return;
      if (text) heard(text);
      else setError("Did not hear any words. Try again.");
    } catch (e) {
      if (alive.current && !api!.signal.aborted) setError(message(e));
    }
    setState("idle");
  }

  async function start() {
    setError("");
    setState("starting");
    hush();
    unlockSpeech();
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError("Could not use the microphone. Allow it in your browser.");
      setState("idle");
      return;
    }
    const release = () => stream.getTracks().forEach((t) => t.stop());
    if (!alive.current) return release();
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    const limit = setTimeout(() => recorder.stop(), LIMIT_MS);
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => {
      clearTimeout(limit);
      release();
      if (alive.current) void send(chunks, recorder.mimeType || "audio/webm");
    };
    current.current = recorder;
    recorder.start();
    setState("recording");
  }

  return {
    state,
    error,
    toggle() {
      if (state === "idle") void start();
      else if (state === "recording") current.current?.stop();
    },
  };
}
