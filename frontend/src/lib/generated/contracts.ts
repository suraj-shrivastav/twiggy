// Generated from backend/contracts/openapi.json by npm run generate.
export type Accepted = { status: "accepted" };
export type AddToCartInput = {
  cart_id?: string | null;
  constraints?: Constraints | null;
  dish_id: string;
  idempotency_key?: string | null;
  quantity: number;
  replace_cart?: boolean;
};
export type AddressInput = {
  city: City;
  label: string;
  locality: string;
  street: string;
};
export type AddressView = {
  city: City;
  label: string;
  locality: string;
  revision: number;
  serviceable: boolean;
  street: string;
};
export type Allergen =
  "dairy" | "egg" | "gluten" | "peanut" | "shellfish" | "soy" | "tree_nut";
export const AllergenValues = [
  "dairy",
  "egg",
  "gluten",
  "peanut",
  "shellfish",
  "soy",
  "tree_nut",
] as const;
export type ApprovalAction = { kind: "approve" | "decline" };
export type Availability = "AVAILABLE" | "UNAVAILABLE" | "RESTRICTED";
export const AvailabilityValues = [
  "AVAILABLE",
  "UNAVAILABLE",
  "RESTRICTED",
] as const;
export type BudgetApprovalInput = {
  cart_id: string;
  expected_cart_version: number;
  idempotency_key: string;
  new_cap_paise: number;
};
export type CancelBody = { idempotency_key: string };
export type CancelOrderInput = {
  idempotency_key?: string | null;
  order_id: string;
};
export type CancelOrderResult = { order: Order };
export type Cart = {
  blockers: Array<ErrorCode>;
  cart_id: string;
  cart_version: number;
  constraints: Constraints;
  eta_minutes: number | null;
  fees_paise: number;
  items: Array<CartLine>;
  max_total_paise: number;
  restaurant_id: string | null;
  subtotal_paise: number;
  total_paise: number;
};
export type CartLine = {
  diner_membership_id?: string | null;
  dish_id: string;
  line_total_paise: number;
  name: string;
  quantity: number;
  unit_price_paise: number;
};
export type CartUpdated = { cart: Cart };
export type CartUpdatedEvent = {
  conversation_id: string;
  payload: CartUpdated;
  seq: number;
  turn_id: string;
  type: "cart_updated";
};
export type City =
  "Bengaluru" | "Mumbai" | "Delhi" | "Hyderabad" | "Chennai" | "Pune";
export const CityValues = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
] as const;
export type CityWeather = { city: City; weather: Weather | null };
export type Constraints = {
  diet?: Diet | null;
  excluded_allergens?: Array<string> | null;
  max_eta_minutes?: number | null;
  max_total_paise?: number | null;
};
export type Credentials = { email: string; password: string };
export type Diet = "veg" | "jain" | "eggetarian" | "nonveg";
export const DietValues = ["veg", "jain", "eggetarian", "nonveg"] as const;
export type DiscardInput = {
  cart_id: string;
  expected_cart_version: number;
  idempotency_key: string;
};
export type Dish = {
  allergens: Array<Allergen> | null;
  availability: Availability;
  dish_id: string;
  eta_minutes: number | null;
  jain_friendly: boolean | null;
  name: string;
  prep_minutes: number | null;
  price_paise: number;
  spice_level: number | null;
  veg_type: VegType | null;
};
export type DishFilters = {
  diet?: Diet | null;
  excluded_allergens?: Array<string> | null;
  max_eta_minutes?: number | null;
  max_price_paise?: number | null;
  max_spice_level?: number | null;
  min_spice_level?: number | null;
};
export type DishHabit = {
  dish_id: string;
  name: string;
  quantity: number;
  restaurant_name: string;
  times: number;
};
export type Done = {
  language?: "en" | "hinglish" | null;
  state: "completed" | "failed";
};
export type DoneEvent = {
  conversation_id: string;
  payload: Done;
  seq: number;
  turn_id: string;
  type: "done";
};
export type ErrorBody = {
  code: string;
  details?: Record<string, unknown> | null;
  message: string;
};
export type ErrorCode =
  | "INVALID_ARGUMENT"
  | "NOT_FOUND"
  | "UNKNOWN_ALLERGEN"
  | "UNAUTHENTICATED"
  | "CSRF_FAILED"
  | "RATE_LIMITED"
  | "TEMPORARILY_UNAVAILABLE"
  | "ALLERGEN_BLOCKED"
  | "DIET_BLOCKED"
  | "CONSTRAINT_WEAKENING"
  | "BUDGET_EXCEEDED"
  | "ETA_EXCEEDED"
  | "RESTAURANT_CLOSED"
  | "DISH_UNAVAILABLE"
  | "CART_CONFLICT"
  | "CART_RESTAURANT_CONFLICT"
  | "EMPTY_CART"
  | "STALE_PREVIEW"
  | "EXPIRED_CONFIRMATION"
  | "CONFIRMATION_CONSUMED"
  | "INVALID_HIGH_VALUE_CHALLENGE"
  | "CANCELLATION_NOT_ALLOWED"
  | "IDEMPOTENCY_CONFLICT"
  | "IDEMPOTENCY_EXPIRED"
  | "SHARED_ITEM_BLOCKED";
export const ErrorCodeValues = [
  "INVALID_ARGUMENT",
  "NOT_FOUND",
  "UNKNOWN_ALLERGEN",
  "UNAUTHENTICATED",
  "CSRF_FAILED",
  "RATE_LIMITED",
  "TEMPORARILY_UNAVAILABLE",
  "ALLERGEN_BLOCKED",
  "DIET_BLOCKED",
  "CONSTRAINT_WEAKENING",
  "BUDGET_EXCEEDED",
  "ETA_EXCEEDED",
  "RESTAURANT_CLOSED",
  "DISH_UNAVAILABLE",
  "CART_CONFLICT",
  "CART_RESTAURANT_CONFLICT",
  "EMPTY_CART",
  "STALE_PREVIEW",
  "EXPIRED_CONFIRMATION",
  "CONFIRMATION_CONSUMED",
  "INVALID_HIGH_VALUE_CHALLENGE",
  "CANCELLATION_NOT_ALLOWED",
  "IDEMPOTENCY_CONFLICT",
  "IDEMPOTENCY_EXPIRED",
  "SHARED_ITEM_BLOCKED",
] as const;
export type ErrorEnvelope = { error: ErrorBody };
export type EvalTokenResult = { token: string };
export type GetMenuInput = {
  cursor?: string | null;
  filters?: DishFilters | null;
  limit?: number;
  restaurant_id: string;
};
export type GetMenuResult = {
  dishes: Array<Dish>;
  next_cursor: string | null;
  restaurant: Restaurant;
};
export type GetProfileInput = {};
export type Habits = { meals: Array<MealHabit>; orders_counted: number };
export type IssuedToken = { expires_at: string; id: string; token: string };
export type ItemInput = { dish_id: string; quantity: number };
export type ListOrdersInput = {
  cursor?: string | null;
  limit?: number;
  scheduled?: boolean;
};
export type ListOrdersResult = {
  next_cursor: string | null;
  orders: Array<OrderSummary>;
};
export type Meal = "breakfast" | "lunch" | "snack" | "dinner";
export const MealValues = ["breakfast", "lunch", "snack", "dinner"] as const;
export type MealHabit = {
  last: Array<DishHabit>;
  meal: Meal;
  orders: number;
  usual: Array<DishHabit>;
  usual_spend_paise: number | null;
};
export type Memory = {
  habits: Habits;
  meal_now: Meal;
  preferences: Array<Preference>;
};
export type Nothing = {};
export type Order = {
  can_cancel: boolean;
  created_at: string;
  delivery_window: Window | null;
  items: Array<CartLine>;
  order_id: string;
  placed_at: string | null;
  restaurant_id: string;
  scheduled_for?: string | null;
  status: OrderStatus;
  total_paise: number;
  updated_at: string;
};
export type OrderEvent = {
  at: string;
  reason?: string | null;
  status: OrderStatus;
};
export type OrderSnapshot = { order: Order; verified_at: string };
export type OrderStatus =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED"
  | "SCHEDULED"
  | "ACTION_REQUIRED";
export const OrderStatusValues = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
  "CANCELLED",
  "SCHEDULED",
  "ACTION_REQUIRED",
] as const;
export type OrderSummary = {
  items: Array<OrderedDish>;
  order_id: string;
  placed_at: string | null;
  restaurant_id: string;
  restaurant_name: string;
  scheduled_for: string | null;
  status: OrderStatus;
  total_paise: number;
};
export type OrderUpdated = { order: Order };
export type OrderUpdatedEvent = {
  conversation_id: string;
  payload: OrderUpdated;
  seq: number;
  turn_id: string;
  type: "order_updated";
};
export type OrderedDish = { dish_id: string; quantity: number };
export type PlaceOrderInput = {
  confirmation_id: string;
  high_value_challenge?: string | null;
  idempotency_key?: string | null;
};
export type PlaceOrderResult = {
  expires_at?: string | null;
  high_value_challenge?: string | null;
  order?: Order | null;
  outcome: "PLACED" | "HIGH_VALUE_CONFIRMATION_REQUIRED";
  total_paise?: number | null;
};
export type Preference = { kind: PreferenceKind; term: string };
export type PreferenceKind = "like" | "dislike";
export const PreferenceKindValues = ["like", "dislike"] as const;
export type PreviewOrderInput = {
  cart_id?: string | null;
  idempotency_key?: string | null;
  order_at?: string | null;
};
export type PreviewOrderResult = {
  cart: Cart;
  confirmation_id: string;
  delivery_window: Window | null;
  destination_label: string;
  expires_at: string;
  order_at?: string | null;
  requires_second_approval: boolean;
};
export type ProfileInput = {
  address?: AddressInput | null;
  allergens: Array<string>;
  city: City;
  default_budget_paise: number;
  diet: Diet;
};
export type ProfileSummary = {
  allergens: Array<Allergen>;
  city: City;
  default_budget_paise: number;
  diet: Diet;
  has_delivery_address: boolean;
};
export type ProfileView = {
  address: AddressView | null;
  allergens: Array<Allergen>;
  city: City;
  default_budget_paise: number;
  diet: Diet;
  revision: number;
};
export type Recommendation = {
  dish: Dish;
  rank: number;
  reason: string;
  restaurant: Restaurant;
};
export type Recommendations = {
  cards: Array<Recommendation>;
  recommendation_id: string;
};
export type RecommendationsEvent = {
  conversation_id: string;
  payload: Recommendations;
  seq: number;
  turn_id: string;
  type: "recommendations";
};
export type RecoverInput = { email: string };
export type ReplacementAction = {
  cart_id: string;
  expected_cart_version: number;
  kind: "confirm_replacement";
  offer_ref: string;
  restaurant_id: string;
};
export type ReplacementRequired = {
  cart_id: string;
  expected_cart_version: number;
  expires_at: string;
  offer_ref: string;
  restaurant_id: string;
};
export type ReplacementRequiredEvent = {
  conversation_id: string;
  payload: ReplacementRequired;
  seq: number;
  turn_id: string;
  type: "replacement_required";
};
export type ResetInput = { password: string };
export type Restaurant = {
  city: City;
  cuisine: string;
  is_open: boolean;
  name: string;
  rating: number;
  restaurant_id: string;
};
export type RestaurantMatch = {
  eta_minutes: number | null;
  matching_dishes: Array<Dish>;
  restaurant: Restaurant;
};
export type ReviewAction = {
  cart_id: string;
  kind: "review" | "refresh_review";
  order_at?: string | null;
};
export type ReviewAddress = {
  city: string;
  label: string;
  locality: string;
  street: string;
};
export type ReviewRequired = {
  address: ReviewAddress;
  cart: Cart;
  delivery_window: Window | null;
  destination_label: string;
  display_ref: string;
  expires_at: string;
  order_at?: string | null;
  step: "review" | "high_value";
};
export type ReviewRequiredEvent = {
  conversation_id: string;
  payload: ReviewRequired;
  seq: number;
  turn_id: string;
  type: "review_required";
};
export type Said = { text: string };
export type SearchRestaurantsInput = {
  city?: City | null;
  cuisine?: string | null;
  cursor?: string | null;
  dish_name?: string | null;
  filters?: DishFilters | null;
  limit?: number;
  min_rating?: number | null;
  restaurant_name?: string | null;
};
export type SearchRestaurantsResult = {
  next_cursor: string | null;
  restaurants: Array<RestaurantMatch>;
  similar_dish_names?: Array<string>;
};
export type SessionState = {
  actor_id: string | null;
  authenticated: boolean;
  csrf_token: string;
  features: Record<string, unknown>;
  profile_complete: boolean;
};
export type SignupResult = { verification_required: boolean };
export type Speech = { speech_id: string };
export type StreamError = { error: ErrorBody; recoverable: boolean };
export type StreamErrorEvent = {
  conversation_id: string;
  payload: StreamError;
  seq: number;
  turn_id: string;
  type: "error";
};
export type StreamEvent =
  | TextDeltaEvent
  | ToolStartedEvent
  | ToolFinishedEvent
  | RecommendationsEvent
  | CartUpdatedEvent
  | ReviewRequiredEvent
  | OrderUpdatedEvent
  | ReplacementRequiredEvent
  | StreamErrorEvent
  | DoneEvent;
export type TextDelta = { text: string };
export type TextDeltaEvent = {
  conversation_id: string;
  payload: TextDelta;
  seq: number;
  turn_id: string;
  type: "text_delta";
};
export type TokenList = { tokens: Array<TokenView> };
export type TokenView = {
  created_at: string;
  expires_at: string;
  id: string;
  revoked_at: string | null;
};
export type ToolFinished = {
  call_id: string;
  label: string;
  outcome: "success" | "failed";
};
export type ToolFinishedEvent = {
  conversation_id: string;
  payload: ToolFinished;
  seq: number;
  turn_id: string;
  type: "tool_finished";
};
export type ToolStarted = { call_id: string; label: string };
export type ToolStartedEvent = {
  conversation_id: string;
  payload: ToolStarted;
  seq: number;
  turn_id: string;
  type: "tool_started";
};
export type TrackOrderInput = { order_id: string };
export type TrackOrderResult = { events: Array<OrderEvent>; order: Order };
export type Transcript = { text: string };
export type TurnRequest = {
  action?: ReviewAction | ApprovalAction | ReplacementAction | null;
  conversation_id?: string | null;
  display_ref?: string | null;
  step?: "review" | "high_value" | null;
  text?: string | null;
  turn_id: string;
};
export type TurnStatus = {
  cart: Cart | null;
  conversation_id: string;
  error: ErrorBody | null;
  last_seq: number;
  order: Order | null;
  recovery: "pending" | "resolved" | "fresh_review_required";
  review: ReviewRequired | null;
  state: "pending" | "completed" | "failed";
  turn_id: string;
};
export type UpdateCartInput = {
  cart_id?: string | null;
  constraints?: Constraints | null;
  expected_cart_version: number;
  idempotency_key?: string | null;
  items: Array<ItemInput>;
  replace_cart?: boolean;
};
export type VegType = "veg" | "egg" | "nonveg";
export const VegTypeValues = ["veg", "egg", "nonveg"] as const;
export type ViewCartInput = { cart_id?: string | null };
export type Weather = {
  condition: "clear" | "cloudy" | "rain" | "storm" | "fog" | "hot" | "cold";
  observed_at: string;
  temperature_c: number;
};
export type WebAddInput = {
  cart_id: string;
  constraints?: Constraints | null;
  dish_id: string;
  quantity: number;
  replace_cart?: boolean;
};
export type WebUpdateInput = {
  cart_id: string;
  constraints?: Constraints | null;
  expected_cart_version: number;
  idempotency_key: string;
  items: Array<ItemInput>;
  replace_cart?: boolean;
};
export type Window = { end: string; start: string };
