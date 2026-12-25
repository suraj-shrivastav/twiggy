// Runs `check` when what is on screen may be old: the tab is shown again, the
// connection is back, or the page was restored from the back/forward cache.
// The browser also fires `pageshow` on every first load. That one is left alone:
// the first read is already on its way.
export function onComeback(check: () => void) {
  const restored = (e: PageTransitionEvent) => {
    if (e.persisted) check();
  };
  document.addEventListener("visibilitychange", check);
  window.addEventListener("online", check);
  window.addEventListener("pageshow", restored);
  return () => {
    document.removeEventListener("visibilitychange", check);
    window.removeEventListener("online", check);
    window.removeEventListener("pageshow", restored);
  };
}
