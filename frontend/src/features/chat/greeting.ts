import { useSyncExternalStore } from "react";
import type { Done, Memory } from "@/lib/generated/contracts";

// The words on the empty chat, in the way the person last wrote to Genie. Genie
// names that language at the end of each turn; nothing here reads the words.
type Language = NonNullable<Done["language"]>;
type Meal = Memory["meal_now"];
export type Greeting = {
  title: string;
  simulated: string;
  about: string;
  starters: string[];
  usual: (meal: Meal, dishes: string) => string;
};
const MEALS_HI: Record<Meal, string> = {
  breakfast: "नाश्ता",
  lunch: "लंच",
  snack: "स्नैक",
  dinner: "डिनर",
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
    usual: (meal, dishes) => `My usual ${meal}: ${dishes}`,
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
    usual: (meal, dishes) => `Mera usual ${meal}: ${dishes}`,
  },
  hi: {
    title: "आज क्या खाने का मन है?",
    simulated: "यहां ऑर्डर सिम्युलेटेड हैं",
    about:
      "Genie को बताइए क्या खाना है। यह मेन्यू खोजता है, आपकी डाइट और बजट का ध्यान रखता है, और आपकी मंज़ूरी के बाद ही ऑर्डर करता है।",
    starters: ["₹300 के अंदर कुछ तीखा", "30 मिनट में लंच", "डिनर चुनने में मदद करो"],
    usual: (meal, dishes) => `मेरा रोज़ का ${MEALS_HI[meal]}: ${dishes}`,
  },
};
// The usual order of this meal time as a message the person can send. The server names
// the meal time; nothing here reads the clock.
export function usualStarter(
  memory: Memory,
  greeting: Greeting,
): string | null {
  const habit = memory.habits.meals.find((m) => m.meal === memory.meal_now);
  if (!habit?.usual.length) return null;
  return greeting.usual(
    memory.meal_now,
    habit.usual.map((d) => d.name).join(", "),
  );
}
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
