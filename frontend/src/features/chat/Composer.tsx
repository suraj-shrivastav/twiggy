import { useRef, useState } from "react";
import { ArrowUp } from "lucide-react";
import { Button } from "@/components/ui/button";
export function Composer({
  send,
  disabled,
  starters,
}: {
  send: (text: string) => void;
  disabled: boolean;
  starters: boolean;
}) {
  const [text, setText] = useState("");
  const field = useRef<HTMLInputElement>(null);
  return (
    <div className="composer stack">
      {starters && (
        <div className="cluster starters">
          {[
            "Something spicy under ₹300",
            "Lunch within 30 minutes",
            "Help me choose dinner",
          ].map((s) => (
            <Button
              key={s}
              variant="outline"
              className="pill"
              onClick={() => {
                setText(s);
                field.current?.focus();
              }}
            >
              {s}
            </Button>
          ))}
        </div>
      )}
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          if (disabled || !text.trim()) return;
          send(text.trim());
          setText("");
          field.current?.focus();
        }}
      >
        <input
          aria-label="Message Genie"
          ref={field}
          placeholder="Ask Genie about your meal…"
          value={text}
          maxLength={4096}
          onChange={(e) => setText(e.target.value)}
        />
        <Button
          aria-label="Send message"
          disabled={disabled || !text.trim()}
          type="submit"
        >
          <ArrowUp />
        </Button>
      </form>
    </div>
  );
}
