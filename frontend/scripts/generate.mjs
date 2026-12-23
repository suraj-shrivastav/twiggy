import { readFileSync, writeFileSync } from "node:fs";
import { format } from "prettier";
const {
  components: { schemas },
} = JSON.parse(readFileSync("../backend/contracts/openapi.json", "utf8"));
function type(s) {
  if (s.$ref) return s.$ref.split("/").pop();
  if ("const" in s) return JSON.stringify(s.const);
  if (s.enum) return s.enum.map((v) => JSON.stringify(v)).join("|");
  if (s.anyOf || s.oneOf) return (s.anyOf ?? s.oneOf).map(type).join("|");
  if (s.type === "array") return "Array<" + type(s.items) + ">";
  if (s.type === "object") {
    if (!s.properties) return "Record<string,unknown>";
    return (
      "{" +
      Object.entries(s.properties)
        .map(
          ([k, v]) =>
            JSON.stringify(k) +
            (s.required?.includes(k) ? "" : "?") +
            ":" +
            type(v),
        )
        .join(";") +
      "}"
    );
  }
  if (s.type === "integer") return "number";
  if (["null", "boolean", "string", "number"].includes(s.type)) return s.type;
  throw Error("Unsupported OpenAPI construct " + JSON.stringify(s));
}
const source = Object.entries(schemas)
  .map(
    ([name, s]) =>
      "export type " +
      name +
      " = " +
      type(s) +
      (s.enum
        ? "\nexport const " +
          name +
          "Values = " +
          JSON.stringify(s.enum) +
          " as const"
        : ""),
  )
  .join("\n");
const output = await format(
  "// Generated from backend/contracts/openapi.json by npm run generate.\n" +
    source,
  { parser: "typescript" },
);
const file = "src/lib/generated/contracts.ts";
if (process.argv.includes("--check")) {
  if (readFileSync(file, "utf8") !== output)
    throw Error("Regenerate contracts");
} else writeFileSync(file, output);
// Only publish the web stream schemas. Do not ship the MCP or credential schemas.
const web = {};
function include(name) {
  if (web[name]) return;
  web[name] = schemas[name];
  for (const match of JSON.stringify(schemas[name]).matchAll(
    /#\/components\/schemas\/(\w+)/g,
  ))
    include(match[1]);
}
include("StreamEvent");
include("TurnStatus");
const eventsFile = "src/lib/generated/events.json";
const events = JSON.stringify({ components: { schemas: web } }, null, 2) + "\n";
if (process.argv.includes("--check")) {
  if (readFileSync(eventsFile, "utf8") !== events)
    throw Error("Regenerate event schemas");
} else writeFileSync(eventsFile, events);
const { paths } = JSON.parse(
  readFileSync("../backend/contracts/openapi.json", "utf8"),
);
const available = Boolean(
  paths["/api/chat/turns"]?.post && paths["/api/chat/turns/{turn_id}"]?.get,
);
const featureFile = "src/lib/generated/routes.ts";
const feature =
  "// Generated from the implemented routes only.\nexport const chatAvailable = " +
  available +
  ";\n";
if (process.argv.includes("--check")) {
  if (readFileSync(featureFile, "utf8") !== feature)
    throw Error("Regenerate routes");
} else writeFileSync(featureFile, feature);
