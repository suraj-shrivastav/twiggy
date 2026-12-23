"use client";
import { useState, useEffect } from "react";
import { Api, message } from "@/lib/api";
import type { ProfileView, SessionState } from "@/lib/generated/contracts";
import { AuthForm } from "@/features/account/AuthForm";
import { ProfileForm } from "@/features/account/ProfileForm";
import { TokenPanel } from "@/features/account/TokenPanel";
import { Workspace } from "@/features/Workspace";
import { Brand } from "@/components/Brand";
import { Button } from "@/components/ui/button";

type Account = {
  api: Api;
  session: SessionState;
  profile?: ProfileView;
  callback: string;
};
export default function Page() {
  const [unverified, setUnverified] = useState(false);
  const [epoch, setEpoch] = useState(0),
    [account, setAccount] = useState<Account>(),
    [notice, setNotice] = useState(""),
    [error, setError] = useState("");
  function reload(info = "") {
    setUnverified(false);
    setNotice(info);
    setAccount(undefined);
    setError("");
    setEpoch((v) => v + 1);
  }
  useEffect(() => {
    const api = new Api(() => {
      const currentUrl = new URL(location.href);
      if (currentUrl.searchParams.get("auth") === "reset") {
        currentUrl.searchParams.delete("auth");
        history.replaceState(null, "", currentUrl);
        reload(
          "Your password was not changed. Request a new reset link to try again.",
        );
        return;
      }
      reload("Your session expired. Please sign in again.");
    });
    const url = new URL(location.href),
      callback = url.searchParams.get("auth") ?? "";
    const channel = new BroadcastChannel("twiggy-session");
    channel.onmessage = () => reload();
    let current: Account | undefined;
    async function initialize() {
      try {
        const session = await api.session();
        const profile =
          session.authenticated &&
          session.profile_complete &&
          callback !== "reset"
            ? await api.request<ProfileView>("/profile")
            : undefined;
        if (api.signal.aborted) return;
        if (callback && callback !== "reset") {
          url.searchParams.delete("auth");
          history.replaceState(null, "", url);
        }
        current = { api, session, profile, callback };
        setAccount(current);
      } catch (e) {
        if (!api.signal.aborted) setError(message(e));
      }
    }
    let checks = 0;
    async function recheck() {
      if (!current || document.hidden) return;
      const check = ++checks;
      try {
        const session = await api.session();
        if (
          current.session.actor_id !== session.actor_id ||
          current.session.profile_complete !== session.profile_complete
        ) {
          reload();
          return;
        }
        if (current.profile) {
          const profile = await api.request<ProfileView>("/profile");
          if (
            profile.revision !== current.profile.revision ||
            profile.address?.revision !== current.profile.address?.revision
          )
            reload();
        }
        if (check === checks) setUnverified(false);
      } catch {
        if (check === checks && !api.signal.aborted) setUnverified(true);
      }
    }
    void initialize();
    document.addEventListener("visibilitychange", recheck);
    window.addEventListener("online", recheck);
    window.addEventListener("pageshow", recheck);
    return () => {
      api.close();
      channel.close();
      document.removeEventListener("visibilitychange", recheck);
      window.removeEventListener("online", recheck);
      window.removeEventListener("pageshow", recheck);
    };
  }, [epoch]);
  function changed(info = "") {
    account?.api.close();
    const channel = new BroadcastChannel("twiggy-session");
    channel.postMessage("changed");
    channel.close();
    const url = new URL(location.href);
    url.searchParams.delete("auth");
    history.replaceState(null, "", url);
    reload(info);
  }
  if (!account)
    return (
      <main className="center">
        <Brand />
        {error ? (
          <>
            <p role="alert">{error}</p>
            <Button onClick={() => reload()}>Try again</Button>
          </>
        ) : (
          <p role="status">Checking your session…</p>
        )}
      </main>
    );
  const { api, session, callback, profile } = account;
  const warning = unverified && (
    <p role="alert">
      Could not verify your session. Check your connection and return to this
      tab to retry.
    </p>
  );
  if (!session.authenticated || callback === "reset")
    return (
      <>
        {warning}
        <AuthForm
          key={epoch}
          api={api}
          reset={callback === "reset" && session.authenticated}
          notice={notice || (callback ? "Please sign in to continue." : "")}
          reload={changed}
        />
      </>
    );
  async function logout() {
    try {
      await api.request("/auth/logout", "POST");
      changed();
    } catch (e) {
      if (!api.signal.aborted) setNotice(message(e));
    }
  }
  const settings = (
    <>
      <ProfileForm
        api={api}
        profile={profile}
        saved={() => changed("Preferences saved.")}
      />
      <TokenPanel api={api} />
      <Button variant="ghost" onClick={logout}>
        Sign out
      </Button>
    </>
  );
  if (profile)
    return (
      <>
        {warning}
        <Workspace
          api={api}
          profile={profile}
          settings={settings}
          notice={notice}
        />
      </>
    );
  return (
    <main className="center">
      {warning}
      <Brand />
      <section className="account stack">
        <h2>Your preferences</h2>
        {notice && <p role="status">{notice}</p>}
        {settings}
      </section>
    </main>
  );
}
