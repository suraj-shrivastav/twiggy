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
  if (kind === "rumble")
    return (
      <path
        className="miso-line miso-float"
        d="M22 180q5-5 10 0t10 0M158 196q5-5 10 0t10 0"
      />
    );
  if (kind === "drool")
    return <path className="miso-ice" d="M108 142q5 9 0 13-5-4 0-13Z" />;
  if (kind === "flame")
    return (
      <g className="miso-float">
        <path
          className="miso-scarf"
          d="M106 139q12-16 30-8 12 5 12 8t-12 8q-18 8-30-8Z"
        />
        <path
          className="miso-flame-core"
          d="M112 139q7-7 16-3 6 2 6 3t-6 3q-9 4-16-3Z"
        />
        <path className="miso-ice" d="M172 96q5 9 0 13-5-4 0-13Z" />
      </g>
    );
  if (kind === "ice")
    return (
      <path
        className="miso-ice-line miso-float"
        d="M172 28v24M162 34l20 12M182 34l-20 12M28 50v18M20 55l16 8M36 55l-16 8"
      />
    );
  if (kind === "question")
    return (
      <g className="miso-float">
        <path className="miso-line" d="M166 36q0-10 10-10t10 9q0 6-10 10v6" />
        <circle className="miso-ink" cx="176" cy="60" r="2.6" />
      </g>
    );
  if (kind === "steam")
    return (
      <path
        className="miso-line miso-float"
        d="M160 50q-6-8 0-16t0-16M176 56q-6-8 0-16t0-16"
      />
    );
  if (kind === "kiss")
    return (
      <path
        className="miso-scarf miso-float"
        d="M170 116c-6-9-18-2-12 8l12 12 12-12c6-10-6-17-12-8Z"
      />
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
