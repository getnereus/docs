// Who read a message (#4753), from what Triton knows of each agent (GET .../agents: read.at, the time of the last message its session read of those the
// person may see, controllers/triton/facts.py). Triton keeps it in memory, so after a restart it does not know until the next heartbeats: not known is an
// answer of its own, never "not read".
const WORDS = {
  en: { by: (name) => `Read by ${name}`, unread: "Not read yet", unknown: "Not known if read", all: "Read by all agents", some: (count, of) => `Read by ${count} of ${of}`, nobody: "Not known who read it", none: "Nobody yet", untold: "Not known", every: "All agents", count: (count, of) => `${count} of ${of}`,
    names: { read: "Read", unread: "Not yet", unknown: "Not known" } },
  "pt-BR": { by: (name) => `Lida por ${name}`, unread: "Ainda não lida", unknown: "Não se sabe se foi lida", all: "Lida por todos os agentes", some: (count, of) => `Lida por ${count} de ${of}`, nobody: "Não se sabe quem leu", none: "Ninguém ainda", untold: "Não se sabe", every: "Todos os agentes", count: (count, of) => `${count} de ${of}`,
    names: { read: "Leram", unread: "Ainda não", unknown: "Não se sabe" } },
};

// How an agent stands to a message: "read", "unread" or "unknown".
export function standOf(agent, message) {
  const [read, at] = [Date.parse(agent?.read?.at), Date.parse(message.at)];
  return Number.isNaN(read) || Number.isNaN(at) ? "unknown" : read >= at ? "read" : "unread";
}

// What to say of it: { state, text, value, more }, text a sentence and value what stands under the label "Read by". A direct message is read by the one agent it is to; one to the room, by the agents connected now, without its
// sender. Options: agents, what the API said; stale, whether that is of before a read that failed; receipt, an ask's own; nameOf(ref); lang. What was read
// stays read, and that alone is taken from what is stale and from a receipt: Triton's `unread` is also what it answers when it no longer knows
// (controllers/triton/asks.py). A person has no session that reads.
export function readingOf(message, { agents, stale = false, receipt = "", nameOf, lang }) {
  const stands = (agent) => {
    const found = standOf(agent, message);
    return stale && found === "unread" ? "unknown" : found;
  };
  const words = Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en;
  if (message.to) {
    const state = receipt === "read" ? receipt : stands(agents.find((each) => each.agent === message.to));
    return { state, text: state === "read" ? words.by(nameOf(message.to)) : words[state], value: state === "read" ? nameOf(message.to) : state === "unread" ? words.none : words.untold, more: "" };
  }
  const here = agents.filter((each) => each.phase !== "away" && each.agent !== message.from);
  const by = { read: [], unread: [], unknown: [] };
  here.forEach((each) => by[stands(each)].push(nameOf(each.agent)));
  const more = Object.entries(by).filter(([, all]) => all.length).map(([state, all]) => `${words.names[state]}: ${all.sort().join(", ")}.`).join(" ");
  if (!by.read.length && (by.unknown.length || !here.length)) {
    return { state: "unknown", text: words.nobody, value: words.untold, more };
  }
  if (!by.read.length) {
    return { state: "unread", text: words.unread, value: words.none, more };
  }
  return by.read.length === here.length ? { state: "read", text: words.all, value: words.every, more }
    : { state: "some", text: words.some(by.read.length, here.length), value: words.count(by.read.length, here.length), more };
}
