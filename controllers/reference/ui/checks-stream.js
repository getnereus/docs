// The reader of a followed list of the Nereus API (#3766): one JSON a line, as it comes. The portal passes it on as it comes too.

// The byte that opens a stream's last line when it failed after its first (cli/src/nereus/streams.py, FAILURE).
const FAILURE = "\u0015";

// What the API said when it refused or stopped: status is 0 for a failure inside a stream.
export class Refused extends Error {
  constructor(status, said) {
    super(typeof said.message === "string" ? said.message : `the Nereus API answered ${status}`);
    this.status = status;
    this.code = typeof said.code === "string" ? said.code : "";
    this.said = said;
  }
}

const object = (value) => (value && typeof value === "object" ? value : {});

export const timeOf = (response) => Date.parse(response.headers?.get("Date") ?? "");

export async function answered(response) {
  if (response.ok) return response;
  throw new Refused(response.status, object(object(await response.json().catch(() => null)).error));
}

// Reads the list to its end, calling onOpen once it is open, with the server's time (NaN when it does not say), onEvent with
// each event, and onRead when what there was before it was opened has all come (the API's one empty line, with ?mark=true). An aborted signal closes it, which is
// no error; a refusal and a failure are a Refused, and a cut stream is what the browser says.
export async function follow(api, path, { onEvent, onOpen = () => {}, onRead = () => {}, signal = null }) {
  const response = await answered(await api.get(path));
  const reader = response.body.getReader();
  const leave = () => reader.cancel().catch(() => {});
  if (signal && signal.aborted) return leave();
  signal?.addEventListener("abort", leave, { once: true });
  const decoder = new TextDecoder();
  let rest = "";
  const line = (text) => {
    if (text.startsWith(FAILURE)) throw new Refused(0, object(JSON.parse(text.slice(1))));
    if (text.trim()) onEvent(JSON.parse(text));
    else if (text === "") onRead();
  };
  try {
    onOpen(timeOf(response));
    for (;;) {
      const { done, value } = await reader.read();
      if (signal && signal.aborted) return;
      rest += done ? decoder.decode() : decoder.decode(value, { stream: true });
      const lines = rest.split("\n");
      rest = done ? "" : lines.pop();
      (done && lines.at(-1) === "" ? lines.slice(0, -1) : lines).forEach(line);
      if (done) return;
    }
  } catch (error) {
    if (signal && signal.aborted) return;
    leave();
    throw error;
  } finally {
    signal?.removeEventListener("abort", leave);
  }
}
