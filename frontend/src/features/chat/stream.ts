import Ajv from "ajv/dist/2020";
import contracts from "../../lib/generated/events.json";
import type {
  StreamEvent,
  TurnStatus,
  TurnRequest,
} from "../../lib/generated/contracts";
import { Api, Failure } from "../../lib/api";

const validator = new Ajv({ strict: false, validateFormats: false });
const eventValid = validator.compile<StreamEvent>({
  ...contracts,
  $ref: "#/components/schemas/StreamEvent",
});
const statusValid = validator.compile<TurnStatus>({
  ...contracts,
  $ref: "#/components/schemas/TurnStatus",
});
export async function readEvents(
  body: ReadableStream<Uint8Array>,
  turn: string,
  conversation: string | undefined,
  emit: (event: StreamEvent) => void,
) {
  const reader = body.getReader(),
    decoder = new TextDecoder("utf-8", { fatal: true });
  let buffer = "",
    last = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) throw Error("Interrupted turn");
      buffer += decoder.decode(value, { stream: true });
      let boundary;
      while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
        const lines = buffer.slice(0, boundary.index).split(/\r?\n/);
        buffer = buffer.slice(boundary.index + boundary[0].length);
        const data = lines
          .filter((l) => l.startsWith("data:"))
          .map((l) => l.slice(5).trimStart());
        if (!data.length) continue;
        const e: unknown = JSON.parse(data.join("\n"));
        const id = lines
          .find((l) => l.startsWith("id:"))
          ?.slice(3)
          .trim();
        if (
          !eventValid(e) ||
          e.turn_id !== turn ||
          (conversation && conversation !== e.conversation_id) ||
          String(e.seq) !== id
        )
          throw Error("Unexpected event");
        conversation = e.conversation_id;
        if (e.seq <= last) continue;
        if (e.seq !== last + 1) throw Error("Missing event");
        last = e.seq;
        emit(e);
        if (e.type === "done") return;
      }
      if (buffer.length > 1048576) throw Error("Oversized event");
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}

export async function streamTurn(
  api: Api,
  request: TurnRequest,
  emit: (e: StreamEvent) => void,
) {
  const result = await api.send("/chat/turns", "POST", request, {
    Accept: "text/event-stream",
  });
  if (
    !result.body ||
    !result.headers.get("content-type")?.includes("text/event-stream")
  )
    throw Error("Stream unavailable");
  await readEvents(
    result.body,
    request.turn_id,
    request.conversation_id ?? undefined,
    emit,
  );
}

// Null means the server has no such turn, so sending the same request again is safe.
export async function recover(
  api: Api,
  request: TurnRequest,
  signal: AbortSignal,
) {
  let missing = 0;
  for (let attempt = 0; attempt < 24; attempt++) {
    signal.throwIfAborted();
    try {
      const result = await api.request<unknown>(
        "/chat/turns/" + encodeURIComponent(request.turn_id),
        "GET",
        undefined,
        undefined,
        signal,
      );
      if (
        !statusValid(result) ||
        result.turn_id !== request.turn_id ||
        (request.conversation_id &&
          request.conversation_id !== result.conversation_id)
      )
        throw Error("Cannot verify turn");
      if (result.state !== "pending" && result.recovery !== "pending")
        return result;
    } catch (e) {
      if (
        api.signal.aborted ||
        signal.aborted ||
        (e instanceof Failure && e.status === 429)
      )
        throw e;
      // The POST may still be on its way, so one "not found" is not an answer.
      missing = e instanceof Failure && e.status === 404 ? missing + 1 : 0;
      if (missing === 3) return null;
    }
    await new Promise((resolve) =>
      setTimeout(resolve, Math.min(500 * 2 ** attempt, 5000)),
    );
  }
  throw Error("Still pending");
}
