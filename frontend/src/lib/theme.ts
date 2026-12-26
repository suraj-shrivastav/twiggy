// Light or dark. The person's stored choice wins, else the device decides.
export type Theme = "light" | "dark";
const KEY = "twiggy-theme";

// Runs in <head>, before the first paint, so no page flashes in the wrong theme.
export const themeScript = `(function () {
  var device = matchMedia("(prefers-color-scheme: light)");
  function apply() {
    var chosen;
    try { chosen = localStorage.getItem("${KEY}"); } catch (e) {}
    document.documentElement.dataset.theme =
      chosen === "light" || chosen === "dark" ? chosen : device.matches ? "light" : "dark";
  }
  device.addEventListener("change", apply);
  addEventListener("storage", apply);
  apply();
})();`;

export const current = (): Theme =>
  document.documentElement.dataset.theme === "light" ? "light" : "dark";

export function choose(theme: Theme) {
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // Storage is blocked: the choice lasts as long as the page.
  }
  document.documentElement.dataset.theme = theme;
}

export function watch(changed: () => void) {
  const seen = new MutationObserver(changed);
  seen.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  return () => seen.disconnect();
}
