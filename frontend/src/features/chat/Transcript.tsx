import type { StreamEvent } from "@/lib/generated/contracts";
import { DishCard } from "../catalogue/Results";
import { Receipt } from "../checkout/Receipt";
import type { OrderFeed } from "../orders/useOrderFeed";
export type Exchange = { id: string; text?: string; events: StreamEvent[] };
export function Transcript({
  history,
  choices,
  nameOf,
  track,
  active,
  feed,
}: {
  history: Exchange[];
  active: boolean;
  choices: Omit<React.ComponentProps<typeof DishCard>, "restaurant" | "dish">;
  nameOf: (restaurantId: string) => string | undefined;
  track: (orderId: string) => void;
  feed?: OrderFeed; // Its cards follow their orders.
}) {
  return history.map(({ id, text, events }, index) => {
    const tools = new Map<string, string>();
    // A turn that is over left this step's outcome unconfirmed.
    const done =
      !(active && index === history.length - 1) ||
      events.some((e) => e.type === "done");
    for (const e of events) {
      if (e.type === "tool_started")
        tools.set(
          e.payload.call_id,
          e.payload.label + (done ? " · Unverified" : "…"),
        );
      if (e.type === "tool_finished")
        tools.set(
          e.payload.call_id,
          e.payload.label +
            (e.payload.outcome === "success" ? " · Done" : " · Failed"),
        );
    }
    return (
      <section className="stack" key={id}>
        {text && <p className="bubble">{text}</p>}
        <div role="status" className="activity">
          {Array.from(tools, ([key, label]) => (
            <p key={key} className="meta">
              {label}
            </p>
          ))}
        </div>
        <p className="reply whitespace-pre-wrap">
          {events
            .map((e) => (e.type === "text_delta" ? e.payload.text : ""))
            .join("")
            // The model writes markdown bold; the reply is shown as plain text.
            .replaceAll("**", "")}
        </p>
        {events.map((e) => {
          if (e.type === "recommendations")
            return (
              <section
                key={e.seq}
                className="picks"
                data-recommendation={e.payload.recommendation_id}
              >
                {e.payload.cards.map((card) => (
                  <div key={card.rank} className="pick" data-rank={card.rank}>
                    <strong>
                      <span>
                        {card.rank === 1 && <em>Top match · </em>}
                        {card.rank}. {card.restaurant.name}
                      </span>
                      <b>{card.restaurant.rating} ★</b>
                    </strong>
                    <p>{card.reason}</p>
                    <DishCard
                      {...choices}
                      disabled={
                        choices.disabled || index !== history.length - 1
                      }
                      restaurant={card.restaurant}
                      dish={card.dish}
                    />
                  </div>
                ))}
              </section>
            );
          if (e.type === "order_updated")
            return (
              <Receipt
                key={e.seq}
                order={e.payload.order}
                name={nameOf(e.payload.order.restaurant_id)}
                track={track}
                feed={feed}
              />
            );
          if (e.type === "error")
            return (
              <p key={e.seq} role="alert">
                {e.payload.error.message}
              </p>
            );
          return null;
        })}
      </section>
    );
  });
}
