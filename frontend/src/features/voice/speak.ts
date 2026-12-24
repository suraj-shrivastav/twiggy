import type { Api } from "@/lib/api";
import type { Speech } from "@/lib/generated/contracts";

// Genie's voice. A natural voice from the server where it is on; otherwise, and for
// Hindi script, the browser's own voice, which is silent where no Indian voice exists.
const MUTED = "twiggy-muted";
const supported = () => "speechSynthesis" in window;

// Kept for this page even where the browser refuses storage.
let quiet: boolean | undefined;
export function muted() {
  try {
    return localStorage.getItem(MUTED) === "1";
  } catch {
    return !!quiet;
  }
}
export function setMuted(value: boolean) {
  quiet = value;
  try {
    localStorage.setItem(MUTED, value ? "1" : "0");
  } catch {
    // Private browsing: the choice lasts until the page closes.
  }
  if (value) hush();
}
// The server reads at most this many characters in one call.
const MOST = 2000;
// One player for the page: a phone allows sound only from an element a tap has started.
let player: HTMLAudioElement | undefined;
// Every new reply and every hush moves this on, so a slower, older sound stays silent.
let turn = 0;

export function hush() {
  turn++;
  if (supported()) speechSynthesis.cancel();
  if (player) {
    player.pause();
    // Stops a reply that is still arriving.
    player.removeAttribute("src");
    player.load();
  }
}
// Phone browsers may refuse speech that starts long after a tap. Speaking nothing
// inside the tap allows the reply later.
export function unlockSpeech() {
  if (supported()) {
    speechSynthesis.getVoices();
    speechSynthesis.speak(new SpeechSynthesisUtterance(""));
  }
  try {
    player ??= new Audio();
    player.src =
      "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=";
    void player.play()?.catch(() => {});
  } catch {
    // No sound element here: the browser's voice is used.
  }
}
// `api` is set only when the server offers the natural voice. `language` is how the
// person writes, as Genie read it.
export function speak(text: string, api?: Api, language?: string | null) {
  const words = text
    .replace(/₹\s*/g, "rupees ")
    .replace(/[*_#`]/g, "")
    .trim();
  if (muted() || !words) return;
  hush();
  // The natural voice cannot read Hindi script.
  if (!api || language === "hi") return aloud(words);
  const mine = turn;
  natural(api, words.slice(0, MOST), mine).catch(() => {
    if (mine === turn && !api.signal.aborted) aloud(words);
  });
}
async function natural(api: Api, text: string, mine: number) {
  // The words go up in a body. The address that comes back plays them once, and the
  // player starts as soon as the first sound arrives.
  const { speech_id } = await api.request<Speech>("/voice/speech", "POST", {
    text,
  });
  if (mine !== turn) return;
  player ??= new Audio();
  player.src = "/api/voice/speech/" + speech_id;
  await player.play();
}
function aloud(words: string) {
  if (!supported()) return;
  // Roman Hinglish reads best with Indian English. Some devices write en_IN.
  const voices = speechSynthesis.getVoices();
  const voice = ["en-in", "hi-in"]
    .map((lang) =>
      voices.find((v) => v.lang.toLowerCase().replace("_", "-") === lang),
    )
    .find(Boolean);
  if (!voice) return;
  const utterance = new SpeechSynthesisUtterance(words);
  utterance.voice = voice;
  utterance.lang = voice.lang;
  speechSynthesis.cancel();
  speechSynthesis.speak(utterance);
}
