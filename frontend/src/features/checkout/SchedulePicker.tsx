import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/Sheet";

const MINUTE = 60_000;
const DAYS = 7; // The server takes a time from 1 minute to 7 days ahead.
const STEP = 15; // Minutes between the times offered.
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const fits = (at: Date) => {
  const ahead = at.getTime() - Date.now();
  return ahead >= MINUTE && ahead <= DAYS * 24 * 60 * MINUTE;
};
const timesOn = (day: Date) =>
  Array.from({ length: (24 * 60) / STEP }, (_, n) => {
    const at = new Date(day);
    at.setHours(0, n * STEP, 0, 0);
    return at;
  }).filter(fits);
const plus = (day: Date, n: number) => {
  const d = new Date(day);
  d.setDate(d.getDate() + n);
  return d;
};
const named = (d: Date, options: Intl.DateTimeFormatOptions) =>
  d.toLocaleDateString("en-IN", options);

// The days that can be booked, in the whole weeks that hold them.
function calendar() {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const before = (today.getDay() + 6) % 7; // Days since Monday.
  const cells = Math.ceil((before + DAYS + 1) / 7) * 7;
  const month = { month: "long", year: "numeric" } as const;
  const [from, to] = [named(today, month), named(plus(today, DAYS), month)];
  return {
    title: from === to ? from : from + " – " + to,
    days: Array.from({ length: cells }, (_, n) => {
      const date = plus(today, n - before);
      return {
        date,
        open: n >= before && n <= before + DAYS && timesOn(date).length > 0,
      };
    }),
  };
}

// The app's own calendar: the browser's cannot take the theme.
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
  const [{ title, days }] = useState(calendar);
  const [day, setDay] = useState<Date>();
  const [at, setAt] = useState("");
  const [late, setLate] = useState(false);
  function set() {
    if (!at) return;
    const ok = fits(new Date(at));
    setLate(!ok);
    if (!ok) return;
    schedule(at);
    close();
  }
  return (
    <Sheet title="Schedule order" close={close}>
      <div className="stack schedule">
        <h3>{title}</h3>
        <div className="calendar">
          {WEEKDAYS.map((name) => (
            <span key={name} aria-hidden="true">
              {name}
            </span>
          ))}
          {days.map(({ date, open }) => (
            <Button
              key={date.getTime()}
              variant="ghost"
              disabled={!open}
              aria-pressed={date.getTime() === day?.getTime()}
              aria-label={named(date, {
                weekday: "long",
                day: "numeric",
                month: "long",
              })}
              onClick={() => {
                setDay(date);
                setAt("");
                setLate(false);
              }}
            >
              {date.getDate()}
            </Button>
          ))}
        </div>
        <label>
          Time
          <select
            value={at}
            disabled={!day}
            onChange={(e) => setAt(e.target.value)}
          >
            <option value="">
              {day ? "Choose a time" : "Choose a day first"}
            </option>
            {day &&
              timesOn(day).map((t) => (
                <option key={t.getTime()} value={t.toISOString()}>
                  {t.toLocaleTimeString("en-IN", {
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                </option>
              ))}
          </select>
        </label>
        {late && <p role="alert">Choose a time after now and within 7 days.</p>}
        <div className="row">
          <Button disabled={disabled || !at} onClick={set}>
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
