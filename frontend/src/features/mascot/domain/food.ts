// What a dish is, judged from its name alone. Names are untrusted catalogue text:
// they are only ever matched against these words, never shown or run.
export type FoodCategory =
  | "burger"
  | "pizza"
  | "rice"
  | "southIndian"
  | "noodles"
  | "curry"
  | "dessert"
  | "drink"
  | "unknown";
export const PROPS = [
  "burger",
  "pizza",
  "rice",
  "southIndian",
  "noodles",
  "curry",
  "dessert",
  "drink",
  "spoon",
] as const;
export type Prop = (typeof PROPS)[number];
export type Course = "main" | "side" | "dessert";

const words = (list: string) => new RegExp("\\b(?:" + list + ")\\b", "i");

// First match wins, so a salad with paneer is not a curry and a vada pav is not a vada.
const menu: [FoodCategory, RegExp][] = [
  ["unknown", words("salad|chaat|bhel|pani puri")],
  [
    "dessert",
    words(
      "brownie|custard|gulab jamun|jamun|rasmalai|chikki|halwa|kheer|ice cream|kulfi|falooda|sundae|cake|pastry|laddu|barfi|payasam|sorbet|gelato",
    ),
  ],
  [
    "drink",
    words(
      "lassi|chai|tea|coffee|juice|shake|milkshake|soda|cola|sharbat|smoothie|buttermilk|chaas|mojito|lemonade",
    ),
  ],
  ["burger", words("burger|vada pav|dabeli|slider")],
  ["pizza", words("pizza")],
  ["rice", words("biryani|pulao|rice|khichdi")],
  ["southIndian", words("dosa|idli|vada|uttapam|upma|sambar")],
  ["noodles", words("noodles?|chow mein|hakka|ramen|pasta")],
  [
    "curry",
    words(
      "curry|masala|makhani|paneer|butter chicken|rogan josh|chole|bhaji|kadai|korma|paratha|naan|roti|dal|thali|chettinad",
    ),
  ],
];
const cold = words(
  "ice cream|kulfi|falooda|sundae|sorbet|gelato|lassi|shake|milkshake|juice|soda|cola|smoothie|iced|cold|mojito|lemonade|buttermilk|chaas|sharbat",
);
const sides = words(
  "salad|chaat|bhel|pani puri|vada|idli|manchurian|tikka|raita|soup|fries|papad",
);
const mains: FoodCategory[] = [
  "burger",
  "pizza",
  "rice",
  "southIndian",
  "noodles",
  "curry",
];

export function categoryOf(dish: string): FoodCategory {
  return menu.find(([, pattern]) => pattern.test(dish))?.[0] ?? "unknown";
}
export function propFor(dish: string): Prop {
  const category = categoryOf(dish);
  return category === "unknown" ? "spoon" : category;
}
export function isCold(dish: string) {
  return cold.test(dish);
}
export function courseOf(dish: string): Course | undefined {
  const category = categoryOf(dish);
  if (category === "dessert") return "dessert";
  if (category === "burger") return "main";
  if (sides.test(dish)) return "side";
  if (mains.includes(category)) return "main";
}
