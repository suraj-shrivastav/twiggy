import { useLayoutEffect, useRef } from "react";
import { X } from "lucide-react";
import { Button } from "./button";
export function Sheet({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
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
