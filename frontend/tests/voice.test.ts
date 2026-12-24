// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { Composer } from "../src/features/chat/Composer";
import { hush, setMuted, speak } from "../src/features/voice/speak";
import { Api } from "../src/lib/api";

class FakeRecorder {
  static last: FakeRecorder;
  state = "inactive";
  mimeType = "audio/webm";
  ondataavailable?: (e: { data: Blob }) => void;
  onstop?: () => void;
  constructor() {
    FakeRecorder.last = this;
  }
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["sound"]) });
    this.onstop?.();
  }
}
const stopTrack = vi.fn();
const getUserMedia = vi.fn();
const spoken: { text: string; lang?: string }[] = [];
const cancel = vi.fn();
let voices = [{ lang: "en-US" }, { lang: "hi-IN" }, { lang: "en_IN" }];

const stored = new Map<string, string>();

beforeEach(() => {
  vi.stubGlobal("localStorage", {
    getItem: (k: string) => stored.get(k) ?? null,
    setItem: (k: string, v: string) => stored.set(k, v),
  });
  vi.stubGlobal("MediaRecorder", FakeRecorder);
  getUserMedia.mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] });
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia },
  });
  vi.stubGlobal(
    "SpeechSynthesisUtterance",
    class {
      voice?: { lang: string };
      lang = "";
      constructor(public text: string) {}
    },
  );
  vi.stubGlobal("speechSynthesis", {
    getVoices: () => voices,
    speak: (u: { text: string; voice?: { lang: string } }) =>
      spoken.push({ text: u.text, lang: u.voice?.lang }),
    cancel,
  });
});
afterEach(() => {
  cleanup();
  stored.clear();
  spoken.length = 0;
  voices = [{ lang: "en-US" }, { lang: "hi-IN" }, { lang: "en_IN" }];
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

function mount(voice = true) {
  const api = new Api(vi.fn());
  const upload = vi.spyOn(api, "request").mockResolvedValue({
    text: "do plate momos",
  });
  const send = vi.fn();
  render(
    createElement(Composer, {
      send,
      disabled: false,
      starters: false,
      voice: voice ? api : undefined,
    }),
  );
  const field = screen.getByLabelText("Message Genie") as HTMLInputElement;
  return { send, upload, field };
}
const click = (name: string) =>
  act(async () => {
    fireEvent.click(screen.getByRole("button", { name }));
  });
const submit = () => click("Send message");

it("has no microphone when voice is off", () => {
  mount(false);
  expect(screen.queryByRole("button", { name: /voice|recording/i })).toBeNull();
});

it("fills the box from a recording and sends only when asked", async () => {
  const chat = mount();
  await click("Start voice input");
  await click("Stop recording");
  await waitFor(() => expect(chat.field.value).toBe("do plate momos"));
  expect(chat.upload).toHaveBeenCalledWith(
    "/voice/transcriptions",
    "POST",
    expect.any(Blob),
  );
  expect(chat.send).not.toHaveBeenCalled();
  expect(stopTrack).toHaveBeenCalled();
  await submit();
  expect(chat.send).toHaveBeenCalledWith("do plate momos", true);
});

it("marks typed words as not spoken", async () => {
  const chat = mount();
  await click("Start voice input");
  await click("Stop recording");
  await waitFor(() => expect(chat.field.value).not.toBe(""));
  fireEvent.change(chat.field, { target: { value: "" } });
  fireEvent.change(chat.field, { target: { value: "typed" } });
  await submit();
  expect(chat.send).toHaveBeenCalledWith("typed", false);
});

it("stops by itself after 60 seconds", async () => {
  vi.useFakeTimers();
  mount();
  await click("Start voice input");
  await act(() => vi.advanceTimersByTimeAsync(59_000));
  expect(FakeRecorder.last.state).toBe("recording");
  await act(() => vi.advanceTimersByTimeAsync(1_000));
  expect(FakeRecorder.last.state).toBe("inactive");
});

it("keeps typed words when the microphone is refused", async () => {
  const chat = mount();
  getUserMedia.mockRejectedValue(new DOMException("no", "NotAllowedError"));
  fireEvent.change(chat.field, { target: { value: "biryani" } });
  await click("Start voice input");
  expect(screen.getByRole("alert").textContent).toMatch(/microphone/i);
  expect(chat.field.value).toBe("biryani");
});

it("keeps typed words when the upload fails", async () => {
  const chat = mount();
  chat.upload.mockRejectedValue(new Error("offline"));
  fireEvent.change(chat.field, { target: { value: "biryani" } });
  await click("Start voice input");
  await click("Stop recording");
  expect((await screen.findByRole("alert")).textContent).toMatch(/twiggy/i);
  expect(chat.field.value).toBe("biryani");
});

it("says so when nothing was heard", async () => {
  const chat = mount();
  chat.upload.mockResolvedValue({ text: "" });
  await click("Start voice input");
  await click("Stop recording");
  expect((await screen.findByRole("alert")).textContent).toMatch(/hear/i);
});

it("reads with an Indian English voice and says rupees", () => {
  speak("**Momos** are ₹150.");
  expect(spoken).toEqual([{ text: "Momos are rupees 150.", lang: "en_IN" }]);
});

it("stays silent without an Indian voice, or when muted", async () => {
  voices = [{ lang: "en-US" }];
  speak("hello");
  voices = [{ lang: "hi-IN" }];
  setMuted(true);
  speak("hello");
  expect(spoken).toEqual([]);
  setMuted(false);
  speak("hello");
  expect(spoken).toHaveLength(1);
  hush();
  expect(cancel).toHaveBeenCalled();
});

it("remembers mute and stops the voice", async () => {
  mount();
  await click("Mute spoken replies");
  expect(cancel).toHaveBeenCalled();
  cleanup();
  mount();
  expect(
    screen.getByRole("button", { name: "Unmute spoken replies" }),
  ).toBeTruthy();
});
