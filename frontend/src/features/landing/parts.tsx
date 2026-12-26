"use client";
import { useState } from "react";
import { Bowl } from "@/components/Brand";
import { Button } from "@/components/ui/button";
import { clients } from "./content";

export function Spark({ className = "" }: { className?: string }) {
  return (
    <svg
      className={"spark " + className}
      viewBox="0 0 16 16"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M8 0Q8 7 16 8Q8 9 8 16Q7 9 0 8Q7 7 8 0Z" />
    </svg>
  );
}

export function Corners() {
  return (
    <div className="corners" aria-hidden="true">
      <i />
      <i />
      <i />
      <i />
    </div>
  );
}

export function Mark() {
  return (
    <span className="logo">
      <Bowl />
      <span className="name">Twiggy Genie</span>
    </span>
  );
}

export function Snippets({ start = clients[0].name }: { start?: string }) {
  const [name, setName] = useState(start);
  const [notice, setNotice] = useState("");
  const client = clients.find((c) => c.name === name) ?? clients[0];
  async function copy() {
    try {
      await navigator.clipboard.writeText(client.code);
      setNotice("Copied.");
    } catch {
      setNotice("Select the text and copy it.");
    }
  }
  return (
    <div className="snippets">
      <div className="clients" role="group" aria-label="MCP client">
        {clients.map((c) => (
          <Button
            key={c.name}
            variant="outline"
            aria-pressed={c.name === client.name}
            onClick={() => {
              setName(c.name);
              setNotice("");
            }}
          >
            {c.name}
          </Button>
        ))}
      </div>
      <p>{client.where}</p>
      <pre tabIndex={0}>
        <code>{client.code}</code>
      </pre>
      <div className="copy">
        <Button onClick={copy}>Copy</Button>
        <span role="status">{notice}</span>
      </div>
    </div>
  );
}
