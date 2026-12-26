import { useEffect, useState } from "react";
import { Api, message } from "@/lib/api";
import type { DishHabit, Memory } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";

const basket = (dishes: DishHabit[]) =>
  dishes.map((d) => d.quantity + " " + d.name).join(", ") +
  " from " +
  dishes[0].restaurant_name;

// One line for each meal time: the usual order, or the last one when none repeats.
export function habitLines(memory: Memory): string[] {
  return memory.habits.meals.flatMap(
    ({ meal, usual, last, usual_spend_paise: spend }) => {
      const name = meal[0].toUpperCase() + meal.slice(1);
      if (usual.length)
        return [
          `${name}: usually ${basket(usual)}` +
            (spend == null ? "" : `, about ${inr(spend)}`),
        ];
      return last.length ? [`${name}: last ordered ${basket(last)}`] : [];
    },
  );
}

export function MemoryPanel({
  api,
  auto = false,
}: {
  api: Api;
  auto?: boolean; // In its own dialog it reads at once.
}) {
  const [memory, setMemory] = useState<Memory>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load(forget?: string) {
    setBusy(true);
    setError("");
    try {
      setMemory(
        forget === undefined
          ? await api.request<Memory>("/memory")
          : await api.request<Memory>(
              "/preferences?term=" + encodeURIComponent(forget),
              "DELETE",
            ),
      );
    } catch (e) {
      setMemory(undefined);
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (!auto) return;
    api.request<Memory>("/memory").then(setMemory, (e) => setError(message(e)));
  }, [api, auto]);

  const lines = memory ? habitLines(memory) : [];
  return (
    <section className="stack">
      {!auto && (
        <Button variant="ghost" disabled={busy} onClick={() => load()}>
          Your food habits
        </Button>
      )}
      {auto && !memory && !error && <p role="status">Reading your habits…</p>}
      {lines.map((line) => (
        <p key={line}>{line}</p>
      ))}
      {memory?.preferences.map(({ term, kind }) => (
        <div className="row" key={term}>
          <span>{(kind === "like" ? "Likes " : "Does not like ") + term}</span>
          <Button
            variant="outline"
            disabled={busy}
            aria-label={"Forget " + term}
            onClick={() => load(term)}
          >
            Forget
          </Button>
        </div>
      ))}
      {memory && !lines.length && !memory.preferences.length && (
        <small>Nothing yet. Order twice and your habits appear here.</small>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
