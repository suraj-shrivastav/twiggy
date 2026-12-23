import { useLayoutEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { Button } from "./button";
export function Sheet({
  title,
  close,
  children,
  open = true,
}: {
  // A sheet that closes with open={false} keeps what is inside it for the next time.
  open?: boolean;
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [used, setUsed] = useState(open);
  if (open && !used) setUsed(true);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || !open) return;
    el.showModal();
    return () => el.close();
  }, [open]);
  if (!used) return null;
  return (
    <dialog ref={ref} aria-label={title} onCancel={close}>
      <div className="row sheet-title">
        <h2>{title}</h2>
        <Button variant="ghost" aria-label="Close" onClick={close}>
          <X />
        </Button>
      </div>
      {children}
    </dialog>
  );
}
