// A Delivery's logs (#3724; the mockup docs/specs/portal-pattern/ship-reefs.html), the piece `logs` a Reef's contract names
// (ADR 0022: a contract names a piece of the portal's kit and never brings one): the button in the item's bar, which opens
// the NDS's sheet of logs (logs.js, #3791). reef-screen.js draws it for a kind that asks for it.
//
// The API decides who reads them and what they hold: GET /v1/delivery/deliveries/{name}/logs asks for `logs` at its
// Workload's owner and `deploy` on its Environment (ran_asks, api/delivery_routes.py), and refuses in its own words. What a
// workload prints is untrusted, and logs.js shows it as text.
import { logsSheet } from "./logs.js";
import { ranQuestions } from "./reef-deploy.js";
import { own } from "./reef-read.js";
import { shellWord } from "./teams.js";

const textAt = (object, part, key) => {
  const value = own(own(object, part), key);
  return typeof value === "string" ? value : "";
};

export const logs = {
  id: "logs",
  icon: "list",
  // The right the API asks for it.
  verb: "logs",
  // It reads and changes nothing: no confirmation, and open() in place of an ask.
  reads: true,
  label: () => "Logs",

  // Whether something of it ever ran: its image was found. Whether it runs now is the API's to say.
  offered: (object) => textAt(object, "status", "digest") !== "",

  // What can-i is asked before the button.
  questions: (object, around) => ranQuestions("logs", object, around),

  // No card.
  read: () => null,

  // The command that prints the same: the Workload in its Environment, else the Delivery by its name.
  command(object) {
    const [workload, environment] = [textAt(object, "spec", "workload"), textAt(object, "spec", "environment")];
    return `nereus workload logs ${shellWord(workload && environment ? `${workload}@${environment}` : textAt(object, "metadata", "name"))} --follow`;
  },

  // The sheet, over the object's address; resolves once it closes, which ends the read.
  open(anchor, { api, path, object, name, lang }) {
    return logsSheet(anchor, { name, lang, command: this.command(object), read: (signal) => api.get(`${path}/logs?follow=true`, { signal }) });
  },
};
