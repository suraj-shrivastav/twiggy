import { useSyncExternalStore } from "react";
import type { Done } from "@/lib/generated/contracts";

// The words on the empty chat, in the way the person last wrote to Genie. Genie
// names that language at the end of each turn; nothing here reads the words.
type Language = NonNullable<Done["language"]>;
type Greeting = {
  title: string;
  simulated: string;
  about: string;
  starters: string[];
};
export const GREETINGS: Record<Language, Greeting> = {
  en: {
    title: "What are you craving today?",
    simulated: "Orders here are simulated",
    about:
      "Tell Genie what you feel like. It searches menus, respects your diet and budget, and waits for your approval before any order.",
    starters: [
      "Something spicy under ₹300",
      "Lunch within 30 minutes",
      "Help me choose dinner",
    ],
  },
  hinglish: {
    title: "Aaj kya khane ka mann hai?",
    simulated: "Yahan orders simulated hain",
    about:
      "Genie ko bataiye kya khana hai. Yeh menu dhoondta hai, aapki diet aur budget ka dhyan rakhta hai, aur aapke approve karne ke baad hi order karta hai.",
    starters: [
      "Kuch spicy ₹300 ke andar",
      "30 minute mein lunch",
      "Dinner chunne mein madad karo",
    ],
  },
  hi: {
    title: "आज क्या खाने का मन है?",
    simulated: "यहां ऑर्डर सिम्युलेटेड हैं",
    about:
      "Genie को बताइए क्या खाना है। यह मेन्यू खोजता है, आपकी डाइट और बजट का ध्यान रखता है, और आपकी मंज़ूरी के बाद ही ऑर्डर करता है।",
    starters: ["₹300 के अंदर कुछ तीखा", "30 मिनट में लंच", "डिनर चुनने में मदद करो"],
  },
};
const KEY = "twiggy-language";
// Kept for this page even where the browser refuses storage.
let current: string | undefined;
const watchers = new Set<() => void>();

export function greeting(): Greeting {
  let saved = current;
  try {
    saved = localStorage.getItem(KEY) ?? current;
  } catch {
    // Private browsing: the choice lasts until the page closes.
  }
  return GREETINGS[saved as Language] ?? GREETINGS.en;
}
export function saveLanguage(language: Done["language"]) {
  if (!language) return;
  current = language;
  try {
    localStorage.setItem(KEY, language);
  } catch {
    // See above.
  }
  watchers.forEach((tell) => tell());
}
export function useGreeting() {
  return useSyncExternalStore(
    (tell) => {
      watchers.add(tell);
      return () => watchers.delete(tell);
    },
    greeting,
    () => GREETINGS.en,
  );
}
