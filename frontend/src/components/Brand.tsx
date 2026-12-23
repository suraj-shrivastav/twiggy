export function Bowl() {
  return (
    <svg
      className="bowl"
      viewBox="0 0 56 52"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M4 29Q26 32 48 29Q44 44 26 44Q8 44 4 29ZM19 47H33M17 24C9 17 23 16 17 10M26 24C17 15 34 15 25 4M34 24Q31 20 35 16" />
      <path
        className="text-brand-accent"
        fill="currentColor"
        d="M44 4Q44 11 51 12Q44 13 44 20Q43 13 37 12Q43 11 44 4Z"
      />
    </svg>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <Bowl />
      Twiggy Genie
    </div>
  );
}
