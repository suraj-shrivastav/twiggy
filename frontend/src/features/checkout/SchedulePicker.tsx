import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/Sheet";

const MINUTE = 60_000;
const DAYS = 7; // The server takes a time from 1 minute to 7 days ahead.
const HOURS = [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
const MINUTES = [0, 15, 30, 45];
const day = (d: Date, n: number) =>
  n === 0
    ? "Today"
    : n === 1
      ? "Tomorrow"
      : d.toLocaleDateString("en-IN", {
          weekday: "short",
          day: "numeric",
          month: "short",
        });

// The app's own picker: the browser's cannot take the theme.
export function SchedulePicker({
  booked,
  disabled,
  schedule,
  close,
}: {
  booked: boolean; // A time is already on the review.
  disabled: boolean;
  schedule: (at: string | null) => void;
  close: () => void;
}) {
  const [days] = useState(() =>
    Array.from({ length: DAYS + 1 }, (_, n) => {
      const d = new Date();
      d.setDate(d.getDate() + n);
      return d;
    }),
  );
  const [on, setOn] = useState<number>();
  const [hour, setHour] = useState<number>();
  const [minute, setMinute] = useState<number>();
  const [half, setHalf] = useState<"AM" | "PM">();
  const [late, setLate] = useState(false);
  const chosen =
    on !== undefined &&
    hour !== undefined &&
    minute !== undefined &&
    half !== undefined;
  function set() {
    if (!chosen) return;
    const at = new Date(days[on]);
    at.setHours((hour % 12) + (half === "PM" ? 12 : 0), minute, 0, 0);
    const ahead = at.getTime() - Date.now();
    const fits = ahead >= MINUTE && ahead <= DAYS * 24 * 60 * MINUTE;
    setLate(!fits);
    if (!fits) return;
    schedule(at.toISOString());
    close();
  }
  const choice = <T,>(
    values: readonly T[],
    current: T | undefined,
    choose: (v: T) => void,
    label: (v: T, n: number) => string,
  ) => (
    <div className="cluster">
      {values.map((v, n) => (
        <Button
          key={n}
          variant="outline"
          aria-pressed={v === current}
          onClick={() => choose(v)}
        >
          {label(v, n)}
        </Button>
      ))}
    </div>
  );
  return (
    <Sheet title="Schedule order" close={close}>
      <div className="stack schedule">
        <h3>Day</h3>
        {choice(
          days.map((_, n) => n),
          on,
          setOn,
          (n) => day(days[n], n),
        )}
        <h3>Hour</h3>
        {choice(HOURS, hour, setHour, String)}
        <h3>Minute</h3>
        {choice(MINUTES, minute, setMinute, (m) => String(m).padStart(2, "0"))}
        {choice(["AM", "PM"] as const, half, setHalf, String)}
        {late && <p role="alert">Choose a time after now and within 7 days.</p>}
        <div className="row">
          <Button disabled={disabled || !chosen} onClick={set}>
            Set time
          </Button>
          {booked && (
            <Button
              variant="ghost"
              disabled={disabled}
              onClick={() => {
                schedule(null);
                close();
              }}
            >
              Order now instead
            </Button>
          )}
        </div>
      </div>
    </Sheet>
  );
}
