// Types for validators.js, which npm run generate writes.
import type { StreamEvent, TurnStatus } from "./contracts";
export function eventValid(data: unknown): data is StreamEvent;
export function statusValid(data: unknown): data is TurnStatus;
