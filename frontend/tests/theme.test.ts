import { it, expect } from "vitest";
import { globSync, readFileSync } from "node:fs";
it("keeps presentation tokens and interface colours global", () => {
  const files = globSync("src/**/*.{tsx,css,svg}");
  for (const path of files.filter((p) => !p.endsWith("/globals.css"))) {
    const body = readFileSync(path, "utf8");
    expect(body, path).not.toMatch(
      /#[a-f0-9]{3,8}\b|(?:rgba?|hsla?|oklch|color-mix)\(|style\s*=|(?:fill|stroke)="(?!none|currentColor)|(?:bg|text|border|ring|fill|stroke|shadow|outline)-(?:\[|white|black|\w+-\d{2,3}\b)/i,
    );
  }
  const css = readFileSync("src/app/globals.css", "utf8");
  expect(css.match(/#[a-f0-9]{6}/gi)).toHaveLength(29);
});
