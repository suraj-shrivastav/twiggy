import { ThemeToggle } from "@/components/ThemeToggle";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { Api, Failure, message } from "@/lib/api";
import type {
  Credentials,
  RecoverInput,
  ResetInput,
} from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { Brand } from "@/components/Brand";
import { Sheet } from "@/components/ui/Sheet";
const titles = {
  login: "Sign in",
  signup: "Create account",
  recover: "Send reset link",
  reset: "Set new password",
};
type Mode = keyof typeof titles;
export function AuthForm({
  api,
  reset,
  notice,
  reload,
  start = "login",
  close,
}: {
  api: Api;
  reset: boolean;
  notice: string;
  reload: (notice?: string) => void;
  start?: "login" | "signup";
  close?: () => void; // Set when the form is a dialog over the landing page.
}) {
  const [mode, setMode] = useState<Mode>(reset ? "reset" : start);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [info, setInfo] = useState(notice);
  function switchMode(next: Mode) {
    setMode(next);
    setInfo("");
    setError("");
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const fields = new FormData(e.currentTarget);
    const email = String(fields.get("email") ?? "").trim(),
      password = String(fields.get("password") ?? "");
    setBusy(true);
    setError("");
    setInfo("");
    try {
      const body: Credentials | RecoverInput | ResetInput =
        mode === "recover"
          ? { email }
          : mode === "reset"
            ? { password }
            : { email, password };
      await api.request("/auth/" + mode, "POST", body);
      if (mode === "login" || mode === "reset") {
        reload(mode === "reset" ? "Password saved. Please sign in." : "");
        return;
      }
      switchMode("login");
      setInfo(
        mode === "signup"
          ? "Check your inbox. Open the verification link in this browser before signing in."
          : "If your account exists, open the reset link in this browser.",
      );
    } catch (e) {
      setError(
        mode === "login" && e instanceof Failure && e.status === 401
          ? "Could not sign in. Check your email and password."
          : message(e),
      );
    } finally {
      setBusy(false);
    }
  }
  const heading = mode === "login" ? "Welcome back" : titles[mode];
  const body = (
    <>
      <form key={mode} onSubmit={submit}>
        {mode !== "reset" && (
          <label>
            Email
            <input
              type="email"
              autoComplete="email"
              required
              maxLength={254}
              name="email"
              placeholder="you@example.com"
            />
          </label>
        )}
        {mode !== "recover" && (
          <label>
            {mode === "reset" ? "New password" : "Password"}
            <input
              name="password"
              type="password"
              minLength={8}
              maxLength={72}
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              placeholder="At least 8 characters"
              required
            />
          </label>
        )}
        {error && <p role="alert">{error}</p>}
        {info && (
          <p role={info.startsWith("Could") ? "alert" : "status"}>{info}</p>
        )}
        <Button disabled={busy} type="submit">
          {busy ? "Please wait…" : titles[mode]}
          <ArrowRight />
        </Button>
      </form>
      {mode === "login" ? (
        <div className="row">
          <Button
            disabled={busy}
            variant="ghost"
            onClick={() => switchMode("recover")}
          >
            Forgot password?
          </Button>
          <Button
            disabled={busy}
            variant="ghost"
            onClick={() => switchMode("signup")}
          >
            Create account
          </Button>
        </div>
      ) : mode === "reset" ? (
        <Button disabled={busy} variant="ghost" onClick={() => reload()}>
          Cancel reset
        </Button>
      ) : (
        <Button
          disabled={busy}
          variant="ghost"
          onClick={() => switchMode("login")}
        >
          Back to sign in
        </Button>
      )}
    </>
  );
  if (close)
    return (
      <Sheet title={heading} close={close}>
        <div className="account-bare stack">{body}</div>
      </Sheet>
    );
  return (
    <main className="auth">
      <section className="welcome">
        <Brand />
        <h1>
          Your next meal,
          <br />
          <em>in your words.</em>
        </h1>
        <p>
          Find dishes that fit your taste, timing and budget. Review every item
          before you confirm.
        </p>
        <small>Simulated orders · No payment required</small>
      </section>
      <section className="account stack">
        <h2>{heading}</h2>
        {body}
      </section>
      {/* Last in order, so the first Tab still reaches the form. */}
      <ThemeToggle />
    </main>
  );
}
