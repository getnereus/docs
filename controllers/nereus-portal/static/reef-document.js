// The form of a kind the API makes from a whole document (#3737, a data Product's contract; ADR 0022), in the kit's sheet: one
// box of several lines, whose text is sent as it was pasted. The API reads the name and everything else from it, so this module
// parses nothing, and shows the text only as a box's value. reef-screen.js opens it in the place of reef-form.js's formSheet.
import { whyOf } from "./onboard.js";
import { boxes, commandWith, formWords, noticeIn, redOf, replaces, same } from "./reef-form.js";
import { isHeld, isObject, own, said, sentenceOf, valueAt } from "./reef-read.js";

// What the API says of a document names the place in it: longer than a form's.
const REFUSAL_MOST = 400;
const ROWS = 12;

// The file the shown command takes.
export const fileOfText = (kind, name, text) => ({ name: name || kind.name, file: `${name || kind.command.split(" ").at(-1)}.yaml`, text: text.endsWith("\n") ? text : `${text}\n` });

// What a refused write says and where: { at: "box" | "form", line }, lost when the API may have taken it.
export function refusalOf(answer, lang) {
  const words = formWords(lang);
  if (!answer.status || answer.status >= 500) {
    return { at: "form", line: whyOf({ ...answer, message: null }, lang), lost: true };
  }
  if (answer.status === 401 || answer.status === 403) {
    return { at: "form", line: answer.status === 403 ? words.forbidden : whyOf(answer, lang) };
  }
  return { at: "box", line: sentenceOf(answer.message, answer.status === 413 ? words.tooLong : words.refused, REFUSAL_MOST) };
}

// Whether an object holds everything a spec asks for: a key the API wrote by itself is no difference.
export function covers(asked, has) {
  if (Array.isArray(asked)) {
    return Array.isArray(has) && asked.length === has.length && asked.every((each, at) => covers(each, has[at]));
  }
  return isObject(asked) ? isObject(has) && Object.keys(asked).every((key) => Object.hasOwn(has, key) && covers(asked[key], has[key])) : asked === has;
}

// Opens the form over anchor. object: the one to edit, with text, its document as the API keeps it; null for a new one. deps as formSheet's.
//   send(name, body, dryRun): the write, a promise of the API's answer (onboard.js asked); name is the object's, "" for a new one
//   read(): the text of the object now, the API's answer whose body has it
//   list(): the kind's objects now: { items }, or { answer } when they were not read; had(object): whether the list had it when the form opened;
//   is(one, other): whether two reads give the same object
//   unsure(): the write may have been taken: nobody answered
// It ends in the outcome that fills the sheet (#4473, NDS AF5). Resolves what formSheet does: { name, called, object, changed, kept, held }, or null when closed with nothing written.
export async function documentSheet(anchor, { doc, kit, lang }, { reef, kind, object, text = "", cli, send, read, list, had, is, unsure }) {
  const words = formWords(lang);
  const { document: entry } = kind.form;
  const { h, typed } = boxes(doc, kit, words, lang);
  const { element: refusal, refuse, clear } = noticeIn(h);
  const name = object ? valueAt(object, ".metadata.name") : "";
  const help = object ? { [lang]: words.rebuilt } : entry.help;
  const box = typed({ ...entry, help, example: "", control: "lines", type: { type: "string" }, rows: ROWS }, text);
  box.element.classList.add("reef-form-document");
  const area = box.element.querySelector("textarea");
  // The form gives it the focus: a long text stays at its top.
  area.addEventListener("focus", () => { area.setSelectionRange(0, 0); area.scrollTop = 0; }, { once: true });
  // As the box holds it, which writes a line's end its own way.
  const first = box.get();
  const body = h("div", "reef-form", kit.legend(doc, words.star), refusal, box.element);
  let result = null;

  const blame = (line) => {
    box.say(line);
    area.focus({ preventScroll: true });
    box.element.querySelector(".nk-field-error").scrollIntoView({ block: "nearest" });
    return false;
  };
  // The writes whose answer never came, each { text, spec }, what it asked for as the API's dry run said it, null when it did not: what
  // is there is read before anything is sent again, or said to be done.
  const tries = [];
  const check = () => looked();
  const red = (answer, more) => redOf(answer, words, lang, { check: tries.length ? check : null, ...more });
  // written: whether a write was sent, and not only a question about it.
  const refused = (answer, spec = null, written = true) => {
    const { at, line, lost } = refusalOf(answer, lang);
    if (answer.code === "Held") {
      return () => refuse(words.waits(name || said(kind.one, lang)));
    }
    if (lost && written) {
      tries.push({ text: box.get(), spec });
      unsure();
      return red(answer, { known: false });
    }
    return at === "box" ? () => blame(line) : red(answer, { line });
  };
  const done = (found, changed, held = false) => {
    const called = valueAt(found, ".metadata.name") || name;
    const waits = !object && (held || isHeld(found));
    result = { name: called, called, object: isObject(found) ? found : null, changed, kept: false, held: waits };
    // Neither green nor red: what waits for an approval, and what changed nothing.
    return waits || !changed ? { held: true } : true;
  };
  const write = async (sent, spec) => {
    const answer = await send(name, sent);
    return answer.ok ? done(own(answer.body, "object"), own(answer.body, "result") !== "unchanged" || tries.length > 0, Boolean(own(answer.body, "held"))) : refused(answer, spec);
  };
  // What a read that failed says: nothing was sent now, and what a write before did stays unknown.
  const unread = (answer) => {
    const ours = answer.status === 401 || (answer.status === 403 && !tries.length);
    return red(answer, tries.length ? { known: false, line: ours ? "" : words.unknown } : { line: ours ? "" : words.unchecked });
  };
  // A question refused or unanswered before a write: while what a try before did is unknown, it says no more than that.
  const unasked = (answer) => (tries.length && (!answer.status || answer.status >= 500 || answer.status === 401 || answer.status === 403) ? unread(answer) : refused(answer, null, false));
  // Whether an object holds what the box asks for. What the API writes by itself is no difference, unless the text is not the one of a
  // try before: what a person took out of it would look the same.
  const holds = (found, spec, text) => isObject(spec) && isObject(found.spec) && (tries.some((each) => each.text === text) ? covers(spec, found.spec) : same(spec, found.spec));
  const asking = (text) => ({ [entry.id]: text, mustNotExist: false });
  const specOf = (answer) => (answer.ok && isObject(own(answer.body, "object")) ? answer.body.object.spec || null : null);

  // What became of a create whose answer never came: what to answer, or null when it is not there and may be sent. The API alone reads
  // the name in the text, so it is asked, with a dry run, whether one of that name exists, and which of those made since is it.
  const lookedNew = async (sent) => {
    const dry = await send("", sent, true);
    if (dry.ok) {
      return null;
    }
    if (dry.code !== "AlreadyExists") {
      return unasked(dry);
    }
    const { items, answer } = await list();
    if (!items) {
      return unread(answer || {});
    }
    let silence = null;
    for (const one of items.filter((each) => !had(each))) {
      const called = valueAt(one, ".metadata.name");
      const now = await send(called, asking(sent[entry.id]), true);
      if (now.ok) {
        return holds(one, specOf(now), sent[entry.id]) ? done(one, true) : () => refuse(words.other(called));
      }
      // Any other refusal says that the text is not this one's.
      silence = silence || (!now.status || now.status >= 500 || now.status === 401 || now.status === 403 ? now : null);
    }
    return silence ? unread(silence) : refused(dry, null, false);
  };
  const create = async (sent) => {
    const before = tries.length ? await lookedNew(sent) : null;
    if (before) {
      return before;
    }
    const answer = await send("", sent);
    // One of a try before that landed after the API was asked is still this form's.
    const late = answer.code === "AlreadyExists" && tries.length ? await lookedNew(sent) : null;
    return late || (answer.ok ? done(own(answer.body, "object"), true, Boolean(own(answer.body, "held"))) : refused(answer));
  };

  // The object as it is now against the text this form opened with: what to answer, or null when the form may be sent.
  let stored = text;
  const still = async () => {
    const now = await read();
    if (!now.ok) {
      return now.status === 404 ? { why: words.gone(name), next: "" } : unread(now);
    }
    const { items, answer } = await list();
    if (!items) {
      return unread(answer || {});
    }
    const one = items.find((each) => valueAt(each, ".metadata.name") === name);
    // One made again under its name is not the one this form opened.
    if (!one || !is(one, object)) {
      return { why: words.gone(name), next: "" };
    }
    if (own(now.body, "text") === stored) {
      return tries.length && box.get() === first ? done(one, true) : null;
    }
    // Changed since: by a try of this form's own, whose answer never came, or by somebody else.
    if (tries.length) {
      const dry = await send(name, asking(box.get()), true);
      if (!dry.ok) {
        return unasked(dry);
      }
      if (holds(one, specOf(dry), box.get())) {
        return done(one, true);
      }
      // Exactly what a try wrote: a key somebody added since is theirs.
      if (tries.some((each) => isObject(each.spec) && same(each.spec, one.spec))) {
        // The person's last text stands, over what this form itself wrote.
        stored = now.body.text;
        return null;
      }
    }
    return () => refuse(words.stale);
  };
  // The text confirmed by the object's name, which Try again asks for no more.
  let agreed = null;
  // An edit: never over a change made meanwhile (read again once the name is typed, which may take minutes), and with the object's name typed when the API says that it takes something away.
  const edit = async (sent) => {
    const before = await still();
    if (before) {
      return before;
    }
    const dry = await send(name, sent, true);
    if (!dry.ok) {
      return unasked(dry);
    }
    if (own(dry.body, "takesAway") === true && agreed !== sent[entry.id]) {
      const yes = await kit.confirm(area, {
        verb: "save", name, title: words.ask(name), what: entry.confirm ? [said(entry.confirm, lang)] : [], button: words.save, cancel: words.cancel,
        typeName: true, typeLabel: words.typeName(name), icon: "edit", tone: "primary",
      });
      if (!yes) {
        return () => area.focus();
      }
      agreed = sent[entry.id];
      const since = await still();
      if (since) {
        return since;
      }
    }
    return write(sent, specOf(dry));
  };
  // Before the form is back from a red: what is there now, said on it when it is no news.
  const looked = async () => {
    const found = await (object ? still() : lookedNew({ [entry.id]: box.get() }));
    return found === true || (found && found.held) || typeof found === "function" ? found : () => refuse(found ? found.why : words.notYet);
  };

  const over = replaces(kind, Boolean(object));
  await kit.sheet(anchor, {
    title: object ? words.edit(name) : words.create(said(kind.one, lang)), body, verb: object ? words.save : words.make,
    words: { ...cli, ...(over ? { runs: words.replaces } : {}), cancel: words.cancel, close: words.close },
    command: () => commandWith(reef, kind, { name, edit: Boolean(object) }),
    yaml: () => ({ ...fileOfText(kind, name, box.get()), hint: over ? words.yamlReplaces : words.yamlHint }),
    save: () => {
      clear();
      box.say("");
      if (!box.get().trim()) {
        return blame(words.wrong.required(said(entry.label, lang)));
      }
      if (object && box.get() === first && !tries.length) {
        done(object, false);
        return true;
      }
      const sent = { [entry.id]: box.get() };
      return object ? edit({ ...sent, mustNotExist: false }) : create(sent);
    },
    feedback: () => (object ? words.ends.save : words.ends.create)((result && result.called) || name || said(kind.one, lang)),
  });
  return result;
}
