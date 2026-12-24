// Line art. Decoration only: hidden from assistive technology, never a control,
// and it carries no information. Colour and strength come from the stylesheet.
const glyphs = {
  chilli: (
    <path d="M10 20c16-6 34 2 44 20-18-2-34-8-44-20zM10 20c-4-4-4-9 0-13" />
  ),
  leaf: <path d="M8 50C8 26 26 8 52 8c0 26-18 44-44 42zM8 50L40 20" />,
  anise: (
    <>
      <path d="M30 6l5 15 15-5-9 14 13 8-16 2 2 16-10-12-10 12 2-16-16-2 13-8-9-14 15 5z" />
      <circle cx="30" cy="31" r="4" />
    </>
  ),
  lemon: (
    <>
      <circle cx="30" cy="30" r="22" />
      <circle cx="30" cy="30" r="17" />
      <path d="M30 13v34M13 30h34M18 18l24 24M42 18L18 42" />
    </>
  ),
  bowl: (
    <path d="M6 30h48c0 15-11 23-24 23S6 45 6 30zM22 22c-4-6 4-8 0-14M34 22c-4-6 4-8 0-14M20 53h20" />
  ),
  spoon: <path d="M30 5a8 11 0 100 22 8 11 0 000-22zM30 27v29" />,
  fork: <path d="M23 5v14a7 7 0 0014 0V5M30 5v51" />,
  garlic: (
    <path d="M30 8c-2 8-18 14-18 28 0 11 8 16 18 16s18-5 18-16c0-14-16-20-18-28zM30 18v34M22 26c-4 8-4 18 0 25M38 26c4 8 4 18 0 25" />
  ),
  samosa: <path d="M30 8l23 42H7zM18 42c8 4 16 4 24 0" />,
  glass: <path d="M16 8h28l-4 46H20zM18 22h24M38 8l8-6" />,
};
// A glyph, where its centre sits, its turn in degrees and its size.
type Spot = [keyof typeof glyphs, number, number, number, number];
function Glyphs({ spots }: { spots: Spot[] }) {
  return spots.map(([name, x, y, turn, size], i) => (
    <g
      key={i}
      transform={`translate(${x} ${y}) rotate(${turn}) scale(${size}) translate(-30 -30)`}
    >
      {glyphs[name]}
    </g>
  ));
}
function Art({
  name,
  box,
  fit,
  side,
  children,
}: {
  name: string;
  box: string;
  fit: string;
  side?: string;
  children: React.ReactNode;
}) {
  return (
    <svg
      className={"art art-" + name}
      data-side={side}
      viewBox={box}
      preserveAspectRatio={fit}
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  );
}
const table: Spot[] = [
  ["chilli", 110, 520, -15, 1.3],
  ["leaf", 300, 500, 10, 0.9],
  ["samosa", 400, 580, -8, 0.85],
  ["anise", 480, 515, 0, 0.8],
  ["lemon", 640, 505, 0, 0.95],
  ["fork", 715, 575, -22, 0.85],
  ["bowl", 800, 525, 0, 1.5],
  ["spoon", 905, 578, 24, 0.9],
];
// Behind the stage: a pot on the welcome, a laid table once the talk starts.
export function StageArt() {
  return (
    <>
      <Art name="welcome" box="0 0 980 760" fit="xMaxYMax slice">
        <g transform="translate(305 84) scale(.75)">
          <path d="M650 250c-18-26 18-40 0-66s18-40 0-66M700 262c-18-26 18-40 0-66s18-40 0-66M750 250c-18-26 18-40 0-66s18-40 0-66" />
          <ellipse cx="700" cy="300" rx="150" ry="22" />
          <path d="M552 304c-34 80 6 190 148 190s182-110 148-190M590 300c20-34 60-48 110-48s90 14 110 48M548 330c-28 0-40 16-36 34M852 330c28 0 40 16 36 34" />
          <circle cx="700" cy="244" r="9" />
        </g>
        <path d="M40 560h900M880 70c20 4 34 20 36 44-22-2-36-18-36-44zM880 70l30 38M560 96c22-12 48-8 70 12-26 4-48 2-70-12zM560 96c-8-4-10-10-8-18" />
        <ellipse cx="300" cy="610" rx="200" ry="22" />
        <ellipse cx="300" cy="610" rx="150" ry="15" />
        <ellipse cx="300" cy="610" rx="96" ry="8" />
        <ellipse cx="760" cy="640" rx="130" ry="14" />
        <ellipse cx="760" cy="640" rx="84" ry="8" />
      </Art>
      <Art name="chat" box="0 0 980 760" fit="xMidYMax slice">
        <path d="M0 628h980" />
        <ellipse cx="210" cy="676" rx="190" ry="20" />
        <ellipse cx="210" cy="676" rx="140" ry="13" />
        <ellipse cx="210" cy="676" rx="88" ry="7" />
        <ellipse cx="620" cy="690" rx="120" ry="12" />
        <ellipse cx="620" cy="690" rx="76" ry="7" />
        <Glyphs spots={table} />
        <circle cx="350" cy="540" r="3" />
        <circle cx="585" cy="555" r="3" />
        <circle cx="160" cy="595" r="2.5" />
      </Art>
    </>
  );
}
const left: Spot[] = [
  ["leaf", 54, 190, -20, 0.9],
  ["chilli", 46, 330, 40, 1],
  ["anise", 58, 470, 0, 0.7],
  ["spoon", 46, 610, -15, 0.9],
  ["lemon", 56, 750, 0, 0.8],
];
const right: Spot[] = [
  ["bowl", 54, 200, 0, 1],
  ["garlic", 48, 340, 0, 0.8],
  ["chilli", 58, 480, -140, 1],
  ["fork", 48, 620, 15, 0.9],
  ["glass", 54, 760, 6, 0.8],
];
// In the page margins, on wide screens only.
export function GutterArt() {
  return (
    <>
      <Art name="gutter" side="left" box="0 0 104 900" fit="xMidYMid meet">
        <Glyphs spots={left} />
      </Art>
      <Art name="gutter" side="right" box="0 0 104 900" fit="xMidYMid meet">
        <Glyphs spots={right} />
      </Art>
    </>
  );
}
const setting: Spot[] = [
  ["fork", 40, 210, -12, 0.9],
  ["spoon", 332, 210, 12, 0.9],
];
// At the foot of the cart: a covered dish while it is empty, a place setting after.
export function CartArt({ empty }: { empty: boolean }) {
  return (
    <Art name="cart" box="0 0 372 300" fit="xMidYMax meet">
      <ellipse cx="186" cy="258" rx="130" ry="14" />
      <ellipse cx="186" cy="258" rx="92" ry="9" />
      {empty ? (
        <path d="M96 256c0-40 40-64 90-64s90 24 90 64M186 192v-14M176 178h20" />
      ) : (
        <Glyphs spots={setting} />
      )}
    </Art>
  );
}
