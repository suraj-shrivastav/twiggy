import { createContext, useState } from "react";
import { ShoppingBag } from "lucide-react";
import { Brand } from "./Brand";
import { GutterArt, StageArt } from "./Art";
import { Sheet } from "./ui/Sheet";
import { Button } from "./ui/button";
export const CloseCart = createContext(() => {});
export function Shell({
  nav,
  children,
  cart,
  summary,
}: {
  nav: React.ReactNode;
  children: React.ReactNode;
  cart: React.ReactNode;
  summary: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <div className="shell">
      <GutterArt />
      <header>
        <Brand />
        {nav}
      </header>
      <div className="workspace">
        <main>
          <StageArt />
          {children}
          <Button
            variant="outline"
            className="mobile"
            onClick={() => setOpen(true)}
          >
            <ShoppingBag />
            {summary} · View cart
          </Button>
        </main>
        <aside aria-label="Your cart">{!open && cart}</aside>
        {open && (
          <Sheet title="Your cart" close={() => setOpen(false)}>
            <CloseCart.Provider value={() => setOpen(false)}>
              {cart}
            </CloseCart.Provider>
          </Sheet>
        )}
      </div>
    </div>
  );
}
