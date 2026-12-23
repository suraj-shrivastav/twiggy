import type { Prop } from "../domain/food";

// What Miso holds between its paws. Each prop is a separate layer over the
// same body, so new artwork can replace one without touching the others.
const bowl = (
  <>
    <path className="food-dish" d="M78 184h44q0 20-22 20t-22-20Z" />
    <path className="food-line" d="M92 206h16" />
  </>
);
const layers: Record<Prop, React.ReactNode> = {
  burger: (
    <>
      <path className="food-bread" d="M78 184q0-16 22-16t22 16Z" />
      <path className="food-leaf" d="M76 186q6 6 12 0t12 0 12 0 12 0v4H76Z" />
      <rect
        className="food-brown"
        x="78"
        y="190"
        width="44"
        height="8"
        rx="4"
      />
      <path className="food-bread" d="M78 199h44q0 8-8 8H86q-8 0-8-8Z" />
    </>
  ),
  pizza: (
    <>
      <path className="food-cream" d="M76 172l48 6-30 34Z" />
      <path className="food-bread" d="M74 168l52 7-2 7-52-7Z" />
      <circle className="food-red" cx="92" cy="186" r="4" />
      <circle className="food-red" cx="106" cy="184" r="3.5" />
      <circle className="food-red" cx="97" cy="198" r="3" />
    </>
  ),
  rice: (
    <>
      <path className="food-cream" d="M80 184q2-18 20-18t20 18Z" />
      <path className="food-line" d="M92 174l3 3M103 171l3 3M108 178l3 2" />
      {bowl}
    </>
  ),
  southIndian: (
    <>
      <path className="food-bread" d="M70 196l60-26-8 22-44 12Z" />
      <path className="food-line" d="M82 194l34-14" />
      <ellipse className="food-dish" cx="88" cy="204" rx="10" ry="5" />
      <ellipse className="food-warm" cx="88" cy="203" rx="7" ry="3" />
    </>
  ),
  noodles: (
    <>
      <path
        className="food-noodle"
        d="M84 184q-2-10 4-12t4 12M94 184q-2-14 4-16t4 16M106 184q-2-10 4-12t4 12"
      />
      <path className="food-line" d="M112 160l-14 26M120 162l-16 24" />
      {bowl}
    </>
  ),
  curry: (
    <>
      <path className="food-bread" d="M104 176q16-14 26-2-4 14-22 12Z" />
      {bowl}
      <ellipse className="food-warm" cx="100" cy="184" rx="20" ry="4" />
    </>
  ),
  dessert: (
    <>
      <path className="food-dish" d="M84 190h32l-4 18H88Z" />
      <path className="food-brown" d="M80 190q0-18 20-18t20 18Z" />
      <circle className="food-red" cx="100" cy="168" r="5" />
    </>
  ),
  drink: (
    <>
      <path className="food-dish" d="M86 170h28l-4 38H90Z" />
      <path className="food-warm" d="M88 182h24l-3 24H91Z" />
      <path className="food-line" d="M104 180l8-22h8" />
    </>
  ),
  spoon: (
    <>
      <path className="food-line" d="M100 180v30" />
      <ellipse className="food-dish" cx="100" cy="170" rx="9" ry="12" />
    </>
  ),
};

export function Held({ prop }: { prop: Prop }) {
  return (
    <g className="miso-prop" data-prop={prop}>
      <g transform="translate(100 190) scale(1.4) translate(-100 -190)">
        {layers[prop]}
      </g>
    </g>
  );
}
