import type { ExtraKind } from "./faces";

// Small marks beside the head. They add feeling, never information.
export function Extra({ kind }: { kind: ExtraKind }) {
  if (kind === "zzz")
    return (
      <path
        className="miso-line miso-float"
        d="M160 40h12l-12 14h12M178 20h9l-9 10h9"
      />
    );
  if (kind === "dots")
    return (
      <g className="miso-float">
        <circle className="miso-ink" cx="164" cy="52" r="3" />
        <circle className="miso-ink" cx="175" cy="42" r="4" />
        <circle className="miso-ink" cx="188" cy="30" r="5" />
      </g>
    );
  if (kind === "glass")
    return (
      <g className="miso-sway">
        <circle className="miso-line" cx="168" cy="196" r="12" />
        <path className="miso-line" d="M177 205l10 11" />
      </g>
    );
  if (kind === "pause")
    return <path className="miso-line" d="M170 34v16M180 34v16" />;
  return (
    <path
      className="miso-scarf miso-float"
      d="M176 20q0 12 12 14-12 2-12 14-1-12-12-14 11-2 12-14ZM22 46q0 7 7 8-7 1-7 8-1-7-7-8 6-1 7-8Z"
    />
  );
}
