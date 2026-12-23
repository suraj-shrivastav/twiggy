export function paise(value: string) {
  if (!/^\d+(\.\d{1,2})?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  const result = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return result <= 1e12 ? result : null;
}
export function inr(value: number) {
  return (
    "₹" +
    Math.floor(value / 100).toLocaleString("en-IN") +
    (value % 100 ? "." + String(value % 100).padStart(2, "0") : "")
  );
}
