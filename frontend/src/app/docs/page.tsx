/* A full load is wanted: "/" reads the hash when it starts. */
/* eslint-disable @next/next/no-html-link-for-pages */
import { ThemeToggle } from "@/components/ThemeToggle";
import type { Metadata } from "next";
import { MCP_URL, tools } from "@/features/landing/content";
import { Mark, Snippets } from "@/features/landing/parts";
import "@/features/landing/landing.css";

export const metadata: Metadata = {
  title: "Connect over MCP · Twiggy Genie",
  description: "Connect your AI assistant to Twiggy Genie in three steps.",
};

const contents = [
  ["before", "Before you start"],
  ["token", "Get a token"],
  ["connect", "Connect"],
  ["try", "Try it"],
  ["tools", "Tools"],
  ["rules", "Ordering rules"],
  ["errors", "Errors"],
];
const prompts = [
  "Show my Twiggy profile.",
  "I am craving something sweet under ₹300.",
  "Add the Gulab Jamun and preview the order.",
  "Where is my order?",
  "Order my usual.",
];
const errors = [
  [
    "UNAUTHENTICATED (401)",
    "Token missing, expired or revoked",
    "Issue a new token",
  ],
  [
    "CART_RESTAURANT_CONFLICT",
    "Cart holds another restaurant",
    "Agree to replace it",
  ],
  [
    "BUDGET_EXCEEDED",
    "Over the cap",
    "Remove items, or raise the cap on the web",
  ],
  [
    "ALLERGEN_BLOCKED, DIET_BLOCKED",
    "Breaks your limits",
    "Choose another dish",
  ],
  ["RESTAURANT_CLOSED", "Closed now", "Choose another restaurant"],
  ["EXPIRED_CONFIRMATION, STALE_PREVIEW", "Preview is old", "Preview again"],
];

export default function Docs() {
  return (
    <div className="landing ink docs">
      <nav className="bar" aria-label="Main">
        <a href="/" aria-label="Twiggy Genie home">
          <Mark />
        </a>
        <ThemeToggle />
        <a className="quiet signin" href="/#signin">
          Sign in
        </a>
        <a className="act" href="/#signup">
          Start ordering
        </a>
      </nav>
      <div className="toc">
        <ul>
          {contents.map(([id, label]) => (
            <li key={id}>
              <a href={"#" + id}>{label}</a>
            </li>
          ))}
        </ul>
      </div>
      <main>
        <h1>Connect your AI assistant</h1>
        <p>
          Twiggy speaks MCP. Server URL: <code>{MCP_URL}</code>
        </p>
        <section id="before">
          <h2>Before you start</h2>
          <p>
            <a href="/#signup">Create an account</a> and save your preferences:
            city, diet, allergens, budget and address.
          </p>
        </section>
        <section id="token">
          <h2>Get a token</h2>
          <ol className="list">
            <li>
              Open your preferences and choose <b>View external access</b>.
            </li>
            <li>
              Choose <b>Issue MCP token</b> and copy it. It is shown once.
            </li>
            <li>
              Keep it in an environment variable named <code>TWIGGY_TOKEN</code>
              . Do not commit it or paste it into a chat.
            </li>
          </ol>
          <p>
            A token lasts 30 days. Revoke it in the same place. A password reset
            revokes every token.
          </p>
        </section>
        <section id="connect">
          <h2>Connect</h2>
          <Snippets />
        </section>
        <section id="try">
          <h2>Try it</h2>
          <ul className="list">
            {prompts.map((p) => (
              <li key={p}>“{p}”</li>
            ))}
          </ul>
        </section>
        <section id="tools">
          <h2>Tools</h2>
          <table>
            <thead>
              <tr>
                <th>Tool</th>
                <th>What it does</th>
              </tr>
            </thead>
            <tbody>
              {tools.map(([name, what]) => (
                <tr key={name}>
                  <td>
                    <code>{name}</code>
                  </td>
                  <td>{what}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section id="rules">
          <h2>Ordering rules</h2>
          <ul className="list">
            <li>One cart holds dishes from one restaurant.</li>
            <li>Every order needs a preview, valid for five minutes.</li>
            <li>Your assistant shows the preview and waits for your yes.</li>
            <li>Above ₹2,000 you approve twice.</li>
            <li>Money in tool results is integer paise.</li>
          </ul>
        </section>
        <section id="errors">
          <h2>Errors</h2>
          <table>
            <thead>
              <tr>
                <th>Error</th>
                <th>Meaning</th>
                <th>Fix</th>
              </tr>
            </thead>
            <tbody>
              {errors.map(([code, meaning, fix]) => (
                <tr key={code}>
                  <td>
                    <code>{code}</code>
                  </td>
                  <td>{meaning}</td>
                  <td>{fix}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </main>
    </div>
  );
}
