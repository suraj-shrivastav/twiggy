"use client";
import { ThemeToggle } from "@/components/ThemeToggle";
import { useState, useEffect, useRef, useSyncExternalStore } from "react";
import { Landing } from "@/features/landing/Landing";
import { Api, message } from "@/lib/api";
import { onComeback } from "@/lib/comeback";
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
// A request already on its way. Whoever awaits it reports its failure.
function ahead<T>(request: Promise<T>) {
  request.catch(() => {});
  return request;
}
// Set while this browser holds a session, so its owner does not see the landing page.
const SEEN = "twiggy-signed-in";
function watchHash(changed: () => void) {
  addEventListener("hashchange", changed);
  return () => removeEventListener("hashchange", changed);
}
// What the address and this browser say before the session check answers.
function arrival() {
  if (location.hash === "#signin") return "login";
  if (location.hash === "#signup") return "signup";
  if (new URL(location.href).searchParams.has("auth")) return "callback";
  return globalThis.localStorage?.getItem(SEEN) ? "returning" : "visitor";
}
export default function Page() {
  // The built page is the landing page: the server snapshot is a first-time visitor.
  const arrived = useSyncExternalStore(watchHash, arrival, () => "visitor");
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
        // One round: the profile and the cart leave with the session check. They are
        // early reads, so a visitor who is not signed in is not told a session expired,
        // and they are used only when the check finds a complete account. A reset link
        // shows its own form and reads neither.
        const checking = api.session();
        const early = callback !== "reset" && {
          profile: ahead(api.early<ProfileView>("/profile")),
          cart: ahead(api.early<Cart>("/cart")),
        };
        const session = await checking;
        const ready =
          early && session.authenticated && session.profile_complete;
        const cart = ready ? early.cart : undefined;
        const profile = ready ? await early.profile : undefined;
        if (api.signal.aborted) return;
        if (session.authenticated) globalThis.localStorage?.setItem(SEEN, "1");
        else globalThis.localStorage?.removeItem(SEEN);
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
    const stop = onComeback(recheck);
    return () => {
      api.close();
      channel.close();
      live.current = undefined;
      tabs.current = undefined;
      stop();
    };
  }, [epoch]);
  // Keeps the landing page from flashing between sign-in and the workspace.
  function signedIn(info?: string) {
    globalThis.localStorage?.setItem(SEEN, "1");
    changed(info);
  }
  function dismiss() {
    history.replaceState(null, "", location.pathname + location.search);
    // replaceState is silent, so say that the address changed.
    dispatchEvent(new HashChangeEvent("hashchange"));
  }
  // `at` is where a signed-out tab lands: the landing page, or the sign-in form.
  function changed(info = "", at = "") {
    account?.api.close();
    const channel = new BroadcastChannel("twiggy-session");
    channel.postMessage("changed");
    channel.close();
    const url = new URL(location.href);
    url.searchParams.delete("auth");
    url.hash = at;
    history.replaceState(null, "", url);
    reload(info);
  }
  // A visitor reads the landing page without waiting for the session check, and
  // signs up or in over it. Email links and expired sessions get the full page.
  const asking = arrived === "login" || arrived === "signup";
  const guest =
    (arrived === "visitor" || (asking && !error)) &&
    !notice &&
    !account?.callback &&
    !account?.session.authenticated;
  if (guest)
    return (
      <>
        <Landing />
        {asking && account && (
          <AuthForm
            key={epoch + arrived}
            api={account.api}
            start={arrived}
            reset={false}
            notice=""
            reload={signedIn}
            close={dismiss}
          />
        )}
      </>
    );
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
      // The session is known here: a 401 on this read signs the person out.
      cart: ahead(api.request<Cart>("/cart")),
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
          key={epoch + arrived}
          start={arrived === "signup" ? "signup" : "login"}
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
      globalThis.localStorage?.removeItem(SEEN);
      changed("", "signin");
    } catch (e) {
      if (!api.signal.aborted) setNotice(message(e));
    }
  }
  const preferences = <ProfileForm api={api} profile={profile} saved={saved} />;
  const memory = session.features.memory === true;
  if (profile)
    return (
      <>
        {warning}
        <Workspace
          key={account.saves}
          api={api}
          profile={profile}
          initialCart={account.cart}
          preferences={preferences}
          habits={memory ? <MemoryPanel api={api} auto /> : undefined}
          access={<TokenPanel api={api} auto />}
          signOut={logout}
          notice={notice}
          voice={session.features.voice === true}
          speech={session.features.speech === true}
          scheduling={session.features.scheduling === true}
          memory={memory}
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
        {preferences}
        {memory && <MemoryPanel api={api} />}
        <TokenPanel api={api} />
        <Button variant="ghost" onClick={logout}>
          Sign out
        </Button>
      </section>
      <ThemeToggle />
    </main>
  );
}
