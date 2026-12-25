import type { ErrorBody, SessionState } from "./generated/contracts";
export class Failure extends Error {
  constructor(
    public status: number,
    public error: ErrorBody,
    public trace: string,
    public retryAfter: string | null,
  ) {
    super(
      status === 404
        ? "This resource is unavailable."
        : status === 429
          ? "Too many attempts. Try again " +
            (retryAfter ? "after " + retryAfter + " seconds." : "later.")
          : error.message,
    );
  }
}
export function message(e: unknown) {
  return e instanceof Failure
    ? e.message
    : "Could not reach Twiggy. Check your connection and try again.";
}

// One instance per session epoch. Even a transport ignoring abort cannot publish a late response.
export class Api {
  private controller = new AbortController();
  readonly signal = this.controller.signal;
  private csrf = "";
  constructor(private expired: () => void) {}
  close() {
    this.csrf = "";
    this.controller.abort();
  }
  async session() {
    const session = await this.request<SessionState>("/session");
    this.csrf = session.csrf_token;
    return session;
  }
  // A read sent beside the session check, before it has said who is signed in.
  early<T>(path: string) {
    return this.request<T>(path, "GET", undefined, undefined, undefined, true);
  }
  async send(
    path: string,
    method = "GET",
    body?: unknown,
    extra?: HeadersInit,
    signal?: AbortSignal,
    early = false,
  ) {
    this.signal.throwIfAborted();
    const headers = new Headers(extra);
    const trace = crypto.randomUUID();
    headers.set("X-Trace-ID", trace);
    if (method !== "GET") {
      if (!this.csrf) throw Error("Session required");
      headers.set("X-CSRF-Token", this.csrf);
    }
    // A recording is sent as it is. Everything else is JSON.
    const raw = body instanceof Blob;
    if (body !== undefined)
      headers.set("Content-Type", raw ? body.type : "application/json");
    const res = await fetch("/api" + path, {
      method,
      headers,
      body: raw ? body : JSON.stringify(body),
      cache: "no-store",
      credentials: "same-origin",
      redirect: "error",
      signal: AbortSignal.any([
        this.signal,
        AbortSignal.timeout(65000),
        ...(signal ? [signal] : []),
      ]),
    });
    this.signal.throwIfAborted();
    if (!res.ok) {
      const data = await res.json().catch(() => null);
      this.signal.throwIfAborted();
      // A refused sign-in or early read signs nobody out: nobody was known to be here.
      if (res.status === 401 && path !== "/auth/login" && !early) {
        this.close();
        this.expired();
      }
      throw new Failure(
        res.status,
        data?.error ?? {
          code: "HTTP_ERROR",
          message: "Request failed. Please try again.",
        },
        res.headers.get("X-Trace-ID") ?? trace,
        res.headers.get("Retry-After"),
      );
    }
    return res;
  }
  async request<T>(...args: Parameters<Api["send"]>): Promise<T> {
    const res = await this.send(...args);
    const result = res.status === 204 ? undefined : await res.json();
    this.signal.throwIfAborted();
    return result;
  }
}
