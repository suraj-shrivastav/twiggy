import { expect, it } from "vitest";
import { globSync, readFileSync } from "node:fs";

const imports = (path: string) =>
  [
    ...readFileSync(path, "utf8").matchAll(
      /(?:from|import\()\s*["']([^"']+)["']/g,
    ),
  ].map((m) => m[1]);

it("keeps the mascot's domain free of React, the DOM and other features", () => {
  const files = globSync("src/features/mascot/domain/*.ts");
  expect(files.length).toBeGreaterThan(0);
  for (const path of files) {
    for (const source of imports(path))
      expect(source, path).toMatch(/^\.\/[a-z]+$/);
    expect(readFileSync(path, "utf8"), path).not.toMatch(
      /\b(?:document|window|localStorage|fetch)\b/,
    );
  }
});
it("points dependencies inward: ui to application to domain", () => {
  for (const path of globSync("src/features/mascot/application/*.ts"))
    for (const source of imports(path))
      expect(source, path).not.toMatch(/\/ui\/|features\/(?!mascot)/);
  for (const path of globSync("src/features/mascot/ui/*.tsx"))
    for (const source of imports(path))
      expect(source, path).not.toMatch(/^@\/features|lib\/api/);
});
it("lets the rest of the app in through index.ts only", () => {
  const outside = globSync("src/**/*.{ts,tsx}").filter(
    (p) => !p.includes("features/mascot/"),
  );
  for (const path of outside)
    for (const source of imports(path))
      if (source.includes("mascot"))
        expect(source, path).toMatch(/(?:^|\/)mascot$/);
});
it("reads the feature flag in one place", () => {
  const readers = globSync("src/**/*.{ts,tsx}").filter((p) =>
    readFileSync(p, "utf8").includes("NEXT_PUBLIC_FEATURE_MASCOT"),
  );
  expect(readers).toEqual(["src/features/mascot/index.ts"]);
});
