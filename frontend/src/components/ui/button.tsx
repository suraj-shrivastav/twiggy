import { Button as Primitive } from "@base-ui/react/button";
export function Button({
  variant = "default",
  className = "",
  ...props
}: React.ComponentProps<"button"> & {
  variant?: "default" | "outline" | "ghost" | "destructive";
}) {
  return (
    <Primitive
      type="button"
      data-slot="button"
      data-variant={variant}
      className={"button " + className}
      {...props}
    />
  );
}
