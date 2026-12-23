import type { Api } from "./api";

// What a session last read, shown while it is read again. It is dropped with its Api,
// so nothing passes from one account to the next.
const kept = new WeakMap<Api, Map<string, unknown>>();
export function recall<T>(api: Api, key: string) {
  return kept.get(api)?.get(key) as T | undefined;
}
export function keep(api: Api, key: string, value?: unknown) {
  const map = kept.get(api) ?? new Map<string, unknown>();
  kept.set(api, map);
  if (value === undefined) map.delete(key);
  else map.set(key, value);
}
