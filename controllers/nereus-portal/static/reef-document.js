// The form of a kind the API makes from a whole document (#3737, a data Product's contract; ADR 0022), in the kit's sheet: one
// box of several lines, whose text is sent as it was pasted. The API reads the name and everything else from it, so this module
// parses nothing, and shows the text only as a box's value. reef-screen.js opens it in the place of reef-form.js's formSheet.
import { whyOf } from "./onboard.js";
import { boxes, commandWith, formWords, noticeIn, replaces } from "./reef-form.js";
import { isObject, own, said, sentenceOf, valueAt } from "./reef-read.js";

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

// Opens the form over anchor. object: the one to edit, with text, its document as the API keeps it; null for a new one. deps as formSheet's.
//   send(name, body, dryRun): the write, a promise of the API's answer (onboard.js asked); name is the object's, "" for a new one
//   read(): the text of the object now, the API's answer whose body has it
//   unsure(): the write may have been taken: nobody answered
// Resolves what formSheet does: { name, called, object, changed, kept }, or null when closed with nothing written.
export async function documentSheet(anchor, { doc, kit, lang }, { reef, kind, object, text = "", cli, send, read, unsure }) {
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
  const refused = (answer) => {
    const { at, line, lost } = refusalOf(answer, lang);
    if (lost) {
      unsure();
    }
    return at === "box" ? blame(line) : refuse(line);
  };
  const done = (found, changed) => {
    const called = valueAt(found, ".metadata.name") || name;
    result = { name: called, called, object: isObject(found) ? found : null, changed, kept: false };
    return true;
  };
  const write = async (sent) => {
    const answer = await send(name, sent);
    return answer.ok ? done(own(answer.body, "object"), own(answer.body, "result") !== "unchanged") : refused(answer);
  };
  // Whether the object is still as this form opened it, said on the form when it is not.
  const still = async () => {
    const now = await read();
    if (!now.ok) {
      return refuse(now.status === 404 ? words.gone(name) : words.unchecked);
    }
    return own(now.body, "text") === text || refuse(words.stale);
  };
  // An edit: never over a change made meanwhile (read again once the name is typed, which may take minutes), and with the object's name typed when the API says that it takes something away.
  const edit = async (sent) => {
    if (!(await still())) {
      return false;
    }
    const dry = await send(name, sent, true);
    if (!dry.ok) {
      return refused(dry);
    }
    if (own(dry.body, "takesAway") === true) {
      const yes = await kit.confirm(area, {
        verb: "save", name, title: words.ask(name), what: entry.confirm ? [said(entry.confirm, lang)] : [], button: words.save, cancel: words.cancel,
        typeName: true, typeLabel: words.typeName(name), icon: "edit", tone: "primary",
      });
      if (!yes) {
        area.focus();
        return false;
      }
      if (!(await still())) {
        return false;
      }
    }
    return write(sent);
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
      if (object && box.get() === first) {
        return done(object, false);
      }
      const sent = { [entry.id]: box.get() };
      return object ? edit({ ...sent, mustNotExist: false }) : write(sent);
    },
  });
  return result;
}
