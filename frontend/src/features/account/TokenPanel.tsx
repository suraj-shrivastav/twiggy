import { useEffect, useState } from "react";
import { MCP_URL } from "@/features/landing/content";
import { Api, message } from "@/lib/api";
import type { IssuedToken, TokenList } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";

function TokenReveal({
  issued,
  dismiss,
}: {
  issued: IssuedToken;
  dismiss: () => void;
}) {
  const [notice, setNotice] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(issued.token);
      setNotice("Token copied.");
    } catch {
      setNotice(
        "Could not copy automatically. Select the token and copy it manually.",
      );
    }
  }
  return (
    <section className="stack" aria-label="New MCP token">
      <p>Copy this token now. You cannot view it again after dismissal.</p>
      <code dir="ltr">{issued.token}</code>
      <small>Expires {new Date(issued.expires_at).toLocaleString()}</small>
      <div className="cluster">
        <Button onClick={copy}>Copy token</Button>
        <Button variant="outline" onClick={dismiss}>
          Dismiss token
        </Button>
      </div>
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}

export function TokenPanel({
  api,
  auto = false,
}: {
  api: Api;
  auto?: boolean; // In its own dialog it lists the tokens at once.
}) {
  const [list, setList] = useState<TokenList>();
  const [issued, setIssued] = useState<IssuedToken>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load(id?: string) {
    setBusy(true);
    setError("");
    try {
      if (id)
        await api.request("/mcp-tokens/" + encodeURIComponent(id), "DELETE");
      setList(await api.request<TokenList>("/mcp-tokens"));
    } catch (e) {
      setList(undefined);
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }

  async function issue() {
    setBusy(true);
    setError("");
    try {
      setIssued(await api.request<IssuedToken>("/mcp-tokens", "POST", {}));
    } catch {
      setError(
        "Could not confirm issuance. Check external access before trying again.",
      );
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (!auto) return;
    api
      .request<TokenList>("/mcp-tokens")
      .then(setList, (e) => setError(message(e)));
  }, [api, auto]);

  if (issued)
    return (
      <TokenReveal
        issued={issued}
        dismiss={() => {
          setIssued(undefined);
          setList(undefined);
          void load();
        }}
      />
    );
  return (
    <section className="stack">
      {auto ? (
        <div className="endpoint">
          <small>Server URL</small>
          <code>{MCP_URL}</code>
          <a href="/docs" target="_blank" rel="noreferrer">
            How to connect your client
          </a>
        </div>
      ) : (
        <Button variant="ghost" disabled={busy} onClick={() => load()}>
          View external access
        </Button>
      )}
      {auto && !list && !error && <p role="status">Reading your tokens…</p>}
      {auto && !list && error && (
        <Button variant="outline" disabled={busy} onClick={() => load()}>
          Try again
        </Button>
      )}
      {list && (
        <>
          <p>
            Use an external MCP token to connect a trusted client to your
            account. Keep it private.
          </p>
          <Button
            variant={auto ? "default" : "outline"}
            disabled={busy}
            onClick={issue}
          >
            Issue MCP token
          </Button>
          {list.tokens.length === 0 && <small>No credentials issued.</small>}
          {list.tokens.map((t) => (
            <div className="row" key={t.id}>
              <small>
                …{t.id.slice(-6)} · Expires{" "}
                {new Date(t.expires_at).toLocaleDateString()}
              </small>
              {t.revoked_at ? (
                "Revoked"
              ) : (
                <Button
                  variant="outline"
                  disabled={busy}
                  aria-label={"Revoke token ending " + t.id.slice(-6)}
                  onClick={() => load(t.id)}
                >
                  Revoke
                </Button>
              )}
            </div>
          ))}
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
