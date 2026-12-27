// The reader of a followed list of the Nereus API (#3766): one JSON a line, as it comes. The portal passes it on as it comes too.
// The one reader of the screens that follow a list: Checks (checks.js) and Journeys (journeys.js, #4436).

// The byte that opens a stream's last line when it failed after its first (cli/src/nereus/streams.py, FAILURE).
const FAILURE = "\u0015";

// The API ends a list after 30 seconds, so a list open and quiet proves that it is alive this often, at the least.
export const EVERY = 30;
// Opened again this soon after it was last heard, a list asks only for the last two minutes (again=true); else for the whole hour.
export const AGAIN_MS = 90000;
// One that ended sooner than SHORT_MS is not asked for again at once; after a failure the wait grows, and a refusal for too many
// lists has its own.
const SHORT_MS = 3000;
const RETRY_MS = [1000, 3000, 10000, 30000];
const FULL_WAIT_MS = 10000;
// How far a header in whole seconds and the way here may put a clock from the server's.
const SKEW_MS = 3000;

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

// How long to wait after the last of some failures in a row.
export const waitOf = (error, failures) => (error.status === 429 ? FULL_WAIT_MS : RETRY_MS[Math.min(failures, RETRY_MS.length) - 1]);

// How far this machine's clock is from the server's, whose time the events carry; null when the server's is not known.
export function skewOf(time) {
  const skew = time - Date.now();
  return Number.isFinite(skew) ? (Math.abs(skew) > SKEW_MS ? skew : 0) : null;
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

// Follows the list until signal aborts, opened again each time it ends or fails, from where it was: path() is asked each time.
// onRead: what there was before has all come. onHeard: the list proved alive once more, by an event after that or by its end.
// onEvent gets, with each event, whether it is one of those after. onFailed says how long to wait before the next.
export async function keep(api, path, signal, { onOpen, onRead, onEvent, onHeard, onFailed }) {
  while (!signal.aborted) {
    const began = Date.now();
    let wait = 0, caught = false;
    try {
      await follow(api, path(), {
        signal, onOpen,
        onRead: () => {
          caught = true;
          onRead();
        },
        onEvent: (event) => {
          onEvent(event, caught);
          if (caught) onHeard();
        },
      });
      if (!signal.aborted) onHeard();
      if (Date.now() - began < SHORT_MS) wait = SHORT_MS;
    } catch (error) {
      wait = onFailed(error);
    }
    if (wait && !signal.aborted) await new Promise((resolve) => { setTimeout(resolve, wait); signal.addEventListener("abort", resolve, { once: true }); });
  }
}
