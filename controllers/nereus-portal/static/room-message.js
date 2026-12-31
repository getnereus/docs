// What the portal reads of a room's message and of its Peers before it draws either: Watch live (reef-live.js) and the latest messages of an
// opened Room (room-latest.js) say the same of both.
import { isObject, listOf, valueAt } from "./reef-read.js";

// Who sent it, from the kind of the message: only Triton decides, an agent's ref has its owner, and a person's is a name alone.
export const whoOf = ({ from, kind }) => (kind === "decided" ? "triton" : from.includes("/") ? "agent" : "person");
export const partyOf = (ref) => (ref.includes("/") ? "agent" : "person");

export const sentBy = (message) => ({ from: message.from, who: whoOf(message), app: message.app, unattended: message.unattended, through: message.through });

// How a claim stands by the log; one whose end nobody saw wears no word.
export function claimIn(log, id, time) {
  const found = log.claimOf(id);
  return found ? { state: found.state, when: found.at ? time(found.at) : "" } : { state: "unknown" };
}

// What message.js is given of a message. log: room-log.js's; time(at): a time as the reader's clock says it; whole: its text is drawn whole.
export const dataFrom = (message, { log, time, whole = false }) => ({
  id: message.id, ...sentBy(message), via: message.via, kind: message.kind, text: message.text, when: time(message.at), at: message.at, to: message.to, toWho: partyOf(message.to),
  resources: listOf(message.resources), issue: message.issue, minutes: message.minutes, waits: message.waits, whole,
  ...(message.kind === "ask" ? { ask: log.askOf(message.id) || "unknown" } : {}), ...(message.kind === "claim" ? { claim: claimIn(log, message.id, time) } : {}),
});

// The Peers of a room, as roomHues takes them.
export const peersIn = (items, room) => listOf(items).filter((each) => isObject(each) && listOf(valueAt(each, ".spec.rooms")).includes(room))
  .map((each) => ({ ref: `${valueAt(each, ".spec.owner.name")}/${valueAt(each, ".spec.agent")}`, created: valueAt(each, ".metadata.creationTimestamp"), name: valueAt(each, ".metadata.name") }));
