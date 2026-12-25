import type { Mood } from "../domain/mascot";
import type { Prop } from "../domain/food";
import { faces, type Arms, type Eyes, type Mouth } from "./faces";
import { Extra } from "./extras";
import { Held } from "./props";

// One base body. Mood changes only the face, the arms and a small extra,
// so Miso is the same character in every state. The toque is always drawn.
function EyesOf({ kind }: { kind: Eyes }) {
  if (kind === "closed")
    return <path className="miso-line" d="M72 123q7 6 14 0M114 123q7 6 14 0" />;
  if (kind === "happy")
    return <path className="miso-line" d="M72 125q7-8 14 0M114 125q7-8 14 0" />;
  if (kind === "flat")
    return <path className="miso-line" d="M72 123h14M114 123h14" />;
  if (kind === "squeezed")
    return (
      <path className="miso-line" d="M72 118l12 5-12 5M128 118l-12 5 12 5" />
    );
  const r = kind === "wide" ? 9 : 7.5;
  // The chat field is below Miso and to its left.
  const dx = kind === "side" ? 3 : kind === "down" ? -2.5 : 0;
  const dy = kind === "up" ? -3 : kind === "down" ? 3 : 0;
  return (
    <g>
      {[79, 121].map((x) => (
        <g key={x}>
          <circle className="miso-ink" cx={x + dx} cy={122 + dy} r={r} />
          <circle
            className="miso-glint"
            cx={x + dx + 2.5}
            cy={119.5 + dy}
            r={r / 3}
          />
          <circle
            className="miso-glint"
            cx={x + dx - 2.5}
            cy={125 + dy}
            r={r / 6}
          />
        </g>
      ))}
    </g>
  );
}
function MouthOf({ kind }: { kind: Mouth }) {
  if (kind === "flat") return <path className="miso-line" d="M93 138h14" />;
  if (kind === "worried")
    return <path className="miso-line" d="M92 140q8-6 16 0" />;
  if (kind === "small")
    return <path className="miso-line" d="M94 136q6 5 12 0" />;
  if (kind === "o")
    return <ellipse className="miso-mouth" cx="100" cy="139" rx="5" ry="6" />;
  if (kind === "grin")
    return <path className="miso-mouth" d="M88 133q12 17 24 0Z" />;
  if (kind === "wavy")
    return <path className="miso-line" d="M90 139l5-4 5 4 5-4 5 4" />;
  if (kind === "chew")
    return <path className="miso-line" d="M92 137q4 4 8 0t8 0" />;
  return <path className="miso-mouth" d="M91 134q9 12 18 0Z" />;
}
const leftDown = (
  <>
    <ellipse
      className="miso-plush"
      cx="55"
      cy="188"
      rx="10"
      ry="19"
      transform="rotate(32 55 188)"
    />
    <circle className="miso-plush" cx="46" cy="202" r="10" />
  </>
);
const rightDown = (
  <>
    <ellipse
      className="miso-plush"
      cx="145"
      cy="188"
      rx="10"
      ry="19"
      transform="rotate(-32 145 188)"
    />
    <circle className="miso-plush" cx="154" cy="202" r="10" />
  </>
);
const rightUp = (
  <>
    <ellipse
      className="miso-plush"
      cx="150"
      cy="164"
      rx="10"
      ry="20"
      transform="rotate(40 150 164)"
    />
    <circle className="miso-plush" cx="163" cy="148" r="11" />
    <path className="miso-seam" d="M158 143v6M163 141v7M168 143v6" />
  </>
);
const leftUp = (
  <>
    <ellipse
      className="miso-plush"
      cx="50"
      cy="164"
      rx="10"
      ry="20"
      transform="rotate(-40 50 164)"
    />
    <circle className="miso-plush" cx="37" cy="148" r="11" />
    <path className="miso-seam" d="M32 143v6M37 141v7M42 143v6" />
  </>
);
// Arms drawn behind the body.
function ArmsBehind({ kind }: { kind: Arms }) {
  if (kind === "wave")
    return (
      <>
        {leftDown}
        {rightUp}
      </>
    );
  if (kind === "up")
    return (
      <>
        {leftUp}
        {rightUp}
      </>
    );
  if (kind === "cheek") return leftDown;
  if (kind === "hold" || kind === "belly") return null;
  return (
    <>
      {leftDown}
      {rightDown}
    </>
  );
}
// Arms drawn in front of the body or the face.
function ArmsFront({ kind }: { kind: Arms }) {
  if (kind === "cheek")
    return (
      <>
        <ellipse
          className="miso-plush"
          cx="148"
          cy="170"
          rx="10"
          ry="18"
          transform="rotate(-18 148 170)"
        />
        <circle className="miso-plush" cx="143" cy="150" r="11" />
      </>
    );
  if (kind === "hold" || kind === "belly") {
    const y = kind === "hold" ? 192 : 198;
    return (
      <>
        <ellipse
          className="miso-plush"
          cx="68"
          cy={y - 6}
          rx="10"
          ry="17"
          transform={"rotate(-52 68 " + (y - 6) + ")"}
        />
        <circle className="miso-plush" cx="80" cy={y} r="10" />
        <ellipse
          className="miso-plush"
          cx="132"
          cy={y - 6}
          rx="10"
          ry="17"
          transform={"rotate(52 132 " + (y - 6) + ")"}
        />
        <circle className="miso-plush" cx="120" cy={y} r="10" />
      </>
    );
  }
  return null;
}

export function Miso({ mood, prop }: { mood: Mood; prop?: Prop }) {
  const face = faces[mood];
  const arms = prop ? "hold" : face.arms;
  return (
    <svg
      className="miso"
      viewBox="0 0 200 250"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <radialGradient id="miso-plush" cx="38%" cy="30%" r="80%">
          <stop offset="0" className="miso-stop-light" />
          <stop offset=".7" className="miso-stop-mid" />
          <stop offset="1" className="miso-stop-shade" />
        </radialGradient>
        <radialGradient id="miso-hat" cx="35%" cy="25%" r="85%">
          <stop offset="0" className="miso-stop-white" />
          <stop offset=".75" className="miso-stop-light" />
          <stop offset="1" className="miso-stop-shade" />
        </radialGradient>
      </defs>
      <ellipse className="miso-shadow" cx="100" cy="243" rx="52" ry="5" />
      <g className="miso-body">
        <rect
          className="miso-plush"
          x="72"
          y="200"
          width="22"
          height="36"
          rx="11"
        />
        <rect
          className="miso-plush"
          x="106"
          y="200"
          width="22"
          height="36"
          rx="11"
        />
        <ellipse className="miso-plush" cx="78" cy="236" rx="17" ry="9" />
        <ellipse className="miso-plush" cx="122" cy="236" rx="17" ry="9" />
        <ArmsBehind kind={arms} />
        <ellipse className="miso-plush" cx="100" cy="188" rx="40" ry="31" />
        <g className="miso-head">
          <path
            className="miso-plush"
            d="M100 68c40 0 70 22 70 54 0 30-30 48-70 48s-70-18-70-48c0-32 30-54 70-54Z"
          />
          <path
            className="miso-seam"
            d="M40 104q6-12 16-18M52 96q5-9 13-13M160 104q-6-12-16-18M148 96q-5-9-13-13"
          />
          <path
            className="miso-scarf"
            d="M58 160q42 15 84 0l4 10q-46 17-92 0Z"
          />
          <path className="miso-scarf-fold" d="M96 170l-15 19 17-6 4-11Z" />
          <path className="miso-scarf" d="M104 170l13 21-17-8-2-11Z" />
          <circle className="miso-scarf-fold" cx="100" cy="171" r="6.5" />
          <ellipse className="miso-face" cx="100" cy="124" rx="48" ry="33" />
          <ellipse className="miso-blush" cx="65" cy="136" rx="11" ry="7" />
          <ellipse className="miso-blush" cx="135" cy="136" rx="11" ry="7" />
          <g className="miso-eyes">
            <EyesOf kind={face.eyes} />
          </g>
          <MouthOf kind={face.mouth} />
          <g transform="rotate(-7 100 60)">
            <circle className="miso-hat" cx="70" cy="40" r="24" />
            <circle className="miso-hat" cx="130" cy="40" r="24" />
            <circle className="miso-hat" cx="100" cy="30" r="29" />
            <path className="miso-hat-fill" d="M58 40h84v26H58Z" />
            <rect
              className="miso-hat"
              x="50"
              y="60"
              width="100"
              height="22"
              rx="11"
            />
            <path
              className="miso-seam"
              d="M86 30q4 12 2 26M114 30q-4 12-2 26"
            />
            <circle className="miso-scarf" cx="132" cy="71" r="3.2" />
          </g>
        </g>
        {prop && <Held prop={prop} />}
        <ArmsFront kind={arms} />
      </g>
      {face.extra && (
        <g className="miso-extra">
          <Extra kind={face.extra} />
        </g>
      )}
    </svg>
  );
}
