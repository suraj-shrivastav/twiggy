"use client";
import { useState, useEffect, useRef } from "react";
import { Api, message } from "@/lib/api";
import type {
  Cart,
  ProfileView,
  SessionState,
} from "@/lib/generated/contracts";
import { AuthForm } from "@/features/account/AuthForm";
import { MemoryPanel } from "@/features/account/MemoryPanel";
import { ProfileForm } from "@/features/account/ProfileForm";
import { TokenPanel } from "@/features/account/TokenPanel";
import { Workspace } from "@/features/Workspace";
import { Brand } from "@/components/Brand";
import { Button } from "@/components/ui/button";

type Account = {
  api: Api;
  session: SessionState;
  profile?: ProfileView;
  // A cart request already on its way, for the workspace's first read.
  cart?: Promise<Cart>;
  // Counts preference saves. Each one gives the workspace a fresh start.
  saves: number;
  callback: string;
};
// Only after the session check: a 401 here signs the person out.
function readCart(api: Api) {
  const cart = api.request<Cart>("/cart");
  // The workspace reports a failure when it reads this.
  cart.catch(() => {});
  return cart;
}
export default function Page() {
  const [unverified, setUnverified] = useState(false);
  const [epoch, setEpoch] = useState(0),
    [account, setAccount] = useState<Account>(),
    [notice, setNotice] = useState(""),
    [error, setError] = useState("");
  const live = useRef<Account>(undefined),
    tabs = useRef<BroadcastChannel>(undefined);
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
    tabs.current = channel;
    async function initialize() {
      try {
        const session = await api.session();
        const ready =
          session.authenticated &&
          session.profile_complete &&
          callback !== "reset";
        const cart = ready ? readCart(api) : undefined;
        const profile = ready
          ? await api.request<ProfileView>("/profile")
          : undefined;
        if (api.signal.aborted) return;
        if (callback && callback !== "reset") {
          url.searchParams.delete("auth");
          history.replaceState(null, "", url);
        }
        live.current = { api, session, profile, cart, saves: 0, callback };
        setAccount(live.current);
      } catch (e) {
        if (!api.signal.aborted) setError(message(e));
      }
    }
    // Returning to the tab fires several events. One check answers them all.
    let checking = false;
    async function recheck() {
      const current = live.current;
      if (!current || document.hidden || checking) return;
      checking = true;
      try {
        const [session, profile] = await Promise.all([
          api.session(),
          current.profile ? api.request<ProfileView>("/profile") : undefined,
        ]);
        // Preferences saved in this tab while the check ran.
        if (live.current !== current) return;
        if (
          current.session.actor_id !== session.actor_id ||
          current.session.profile_complete !== session.profile_complete ||
          (profile &&
            (profile.revision !== current.profile?.revision ||
              profile.address?.revision !== current.profile.address?.revision))
        ) {
          reload();
          return;
        }
        setUnverified(false);
      } catch {
        if (!api.signal.aborted) setUnverified(true);
      } finally {
        checking = false;
      }
    }
    void initialize();
    document.addEventListener("visibilitychange", recheck);
    window.addEventListener("online", recheck);
    window.addEventListener("pageshow", recheck);
    return () => {
      api.close();
      channel.close();
      live.current = undefined;
      tabs.current = undefined;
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
  // Later saves keep the session and read only the cart again.
  function saved(next: ProfileView) {
    // The first save completes the session, so it restarts like a sign-in.
    if (!account?.profile) return changed("Preferences saved.");
    const updated = {
      ...account,
      profile: next,
      cart: readCart(api),
      saves: account.saves + 1,
    };
    live.current = updated;
    setAccount(updated);
    setNotice("Preferences saved.");
    tabs.current?.postMessage("changed");
  }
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
      <ProfileForm api={api} profile={profile} saved={saved} />
      {session.features.memory === true && <MemoryPanel api={api} />}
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
          key={account.saves}
          api={api}
          profile={profile}
          initialCart={account.cart}
          settings={settings}
          notice={notice}
          voice={session.features.voice === true}
          speech={session.features.speech === true}
          scheduling={session.features.scheduling === true}
          memory={session.features.memory === true}
          tracking={session.features.tracking === true}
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
