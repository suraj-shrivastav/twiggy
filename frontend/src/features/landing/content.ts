export const MCP_URL = "https://twiggy-8ja9.onrender.com/mcp";
export const AUTHOR = {
  name: "Suraj Shrivastav",
  github: "https://github.com/suraj-shrivastav",
  linkedin: "https://www.linkedin.com/in/suraj-shrivastav/",
  portfolio: "https://newportfolio-nine-bice.vercel.app/",
};
export const REPO_URL = AUTHOR.github + "/twiggy";

const json = (server: object) =>
  JSON.stringify({ mcpServers: { twiggy: server } }, null, 2);
const bearer = (value: string) => ({ Authorization: "Bearer " + value });

export type Client = {
  name: string;
  logo: string; // In public/logos.
  where: string;
  code: string;
};
export const clients: Client[] = [
  {
    name: "Claude Code",
    logo: "/logos/claude-code.svg",
    where: "Add to .mcp.json in your project.",
    code: json({
      type: "http",
      url: MCP_URL,
      headers: bearer("${TWIGGY_TOKEN}"),
    }),
  },
  {
    name: "Claude app",
    logo: "/logos/claude.svg",
    where: "Settings, Connectors, Add custom connector.",
    code: `URL:            ${MCP_URL}
Sign-in method: API key
Send as:        Authorization: Bearer
Key:            your Twiggy token`,
  },
  {
    name: "Codex",
    logo: "/logos/codex.svg",
    where: "Add to ~/.codex/config.toml.",
    code: `[mcp_servers.twiggy]
url = "${MCP_URL}"
bearer_token_env_var = "TWIGGY_TOKEN"`,
  },
  {
    name: "Cursor",
    logo: "/logos/cursor.svg",
    where: "Add to ~/.cursor/mcp.json.",
    code: json({ url: MCP_URL, headers: bearer("${env:TWIGGY_TOKEN}") }),
  },
  {
    name: "VS Code",
    logo: "/logos/vscode.svg",
    where: "Add to .mcp.json in your workspace.",
    code: json({
      type: "http",
      url: MCP_URL,
      headers: bearer("${TWIGGY_TOKEN}"),
    }),
  },
  {
    name: "Gemini CLI",
    logo: "/logos/gemini-cli.svg",
    where: "Add to ~/.gemini/settings.json.",
    code: json({ httpUrl: MCP_URL, headers: bearer("<your token>") }),
  },
];

export const tools: [string, string][] = [
  ["get_profile", "City, diet, allergens and default budget"],
  ["search_restaurants", "Restaurants with matching dishes"],
  ["get_menu", "One restaurant's dishes"],
  ["add_to_cart", "Add a dish"],
  ["update_cart", "Change or remove items"],
  ["view_cart", "Cart, total and limits"],
  ["preview_order", "Price the order and get a confirmation"],
  ["place_order", "Place an approved order"],
  ["track_order", "Simulated delivery status"],
  ["cancel_order", "Cancel while still allowed"],
  ["list_orders", "Past orders"],
];

export const cravings = [
  "Something sweet under ₹300",
  "Spicy veg, no peanuts",
  "Biryani for two",
  "Jain dinner tonight",
  "Kuch teekha khana hai",
  "Order my usual",
];
