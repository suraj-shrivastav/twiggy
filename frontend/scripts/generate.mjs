import { readFileSync, writeFileSync } from "node:fs";
import { format } from "prettier";
import Ajv from "ajv/dist/2020.js";
import standalone from "ajv/dist/standalone/index.js";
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
// The checks are compiled here, so the browser loads neither Ajv nor the schemas.
const ajv = new Ajv({
  strict: false,
  validateFormats: false,
  code: { source: true, esm: true },
  schemas: [{ $id: "web", components: { schemas: web } }],
});
const compiled = standalone
  .default(ajv, {
    eventValid: "web#/components/schemas/StreamEvent",
    statusValid: "web#/components/schemas/TurnStatus",
  })
  // The one helper Ajv would load at run time, written out here instead.
  .replace('require("ajv/dist/runtime/ucs2length").default', "ucs2length");
if (compiled.includes("require("))
  throw Error("Unsupported Ajv runtime helper");
const validators =
  "// Generated from backend/contracts/openapi.json by npm run generate.\n" +
  compiled +
  "\nfunction ucs2length(s){let n=0;for(let i=0;i<s.length;n++){const c=s.charCodeAt(i++);" +
  "if(c>=0xd800&&c<=0xdbff&&i<s.length&&(s.charCodeAt(i)&0xfc00)===0xdc00)i++}return n}\n";
const validatorsFile = "src/lib/generated/validators.js";
if (process.argv.includes("--check")) {
  if (readFileSync(validatorsFile, "utf8") !== validators)
    throw Error("Regenerate validators");
} else writeFileSync(validatorsFile, validators);
