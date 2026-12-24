import type { Api } from "@/lib/api";
import type { Speech } from "@/lib/generated/contracts";

// Genie's voice: the server turns a reply into sound and the page plays it.
const MUTED = "twiggy-muted";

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
  if (player) {
    player.pause();
    // Stops a reply that is still arriving.
    player.removeAttribute("src");
    player.load();
  }
}
// Phone browsers allow sound only from a player a tap has started. Playing silence
// inside the tap allows the reply later.
export function unlockSpeech() {
  try {
    player ??= new Audio();
    player.src =
      "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=";
    void player.play()?.catch(() => {});
  } catch {
    // No sound element here: replies stay silent.
  }
}
// Reads a reply in Genie's voice. The one voice reads English, Hinglish and Hindi, so
// the reply goes to it as written, less the marks that are layout and not words.
export function speak(text: string, api: Api) {
  const words = text
    .replace(/[*_#`]/g, "")
    // The voice spells out a number that ends a Hindi sentence unless a full stop ends it.
    .replace(/।/g, ".")
    .trim()
    .slice(0, MOST);
  if (muted() || !words) return;
  hush();
  const mine = turn;
  // A reply that cannot be read stays on screen, silent.
  play(api, words, mine).catch(() => {});
}
async function play(api: Api, text: string, mine: number) {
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
