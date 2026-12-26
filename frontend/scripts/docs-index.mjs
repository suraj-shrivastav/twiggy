// The export writes docs.html. The API image serves folders by their index.html,
// so /docs needs the page at docs/index.html.
import { copyFileSync, existsSync, mkdirSync } from "node:fs";

if (existsSync("out/docs.html")) {
  mkdirSync("out/docs", { recursive: true });
  copyFileSync("out/docs.html", "out/docs/index.html");
}
