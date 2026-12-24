import type { Memory } from "@/lib/generated/contracts";

// The usual order of this meal time as a message the person can send. The server names
// the meal time; nothing here reads the clock.
export function usualStarter(memory: Memory): string | null {
  const habit = memory.habits.meals.find((m) => m.meal === memory.meal_now);
  if (!habit?.usual.length) return null;
  const dishes = habit.usual.map((d) => d.name).join(", ");
  return `My usual ${memory.meal_now}: ${dishes}`;
}
