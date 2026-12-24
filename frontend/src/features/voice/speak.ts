// The browser's own voice. It is silent where no Indian voice exists.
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
export function hush() {
  if (supported()) speechSynthesis.cancel();
}
// Phone browsers may refuse speech that starts long after a tap. Speaking nothing
// inside the tap allows the reply later.
export function unlockSpeech() {
  if (!supported()) return;
  speechSynthesis.getVoices();
  speechSynthesis.speak(new SpeechSynthesisUtterance(""));
}
export function speak(text: string) {
  const words = text
    .replace(/₹\s*/g, "rupees ")
    .replace(/[*_#`]/g, "")
    .trim();
  if (!supported() || muted() || !words) return;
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
  hush();
  speechSynthesis.speak(utterance);
}
