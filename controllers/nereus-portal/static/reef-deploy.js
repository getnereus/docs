// A Delivery's Deploy (#3724; the mockup docs/specs/portal-pattern/ship-reefs.html), the piece `deploy` a Reef's contract names
// (ADR 0022: a contract names a piece of the portal's kit and never brings one): the shell's plus for a new Delivery and the
// button in an opened one's bar, in the place of Create and Edit. reef-screen.js draws both and sends what this module asks.
//
// The API decides everything: POST /v1/delivery/deliveries (api/delivery_routes.py) names the Delivery, finds a Build's image,
// asks for both rights and refuses in its own words. Each deploy is asked with dryRun first, and the confirmation says that
// answer. A deploy with no answer may have been done, so the next try looks for it before it sends another. Lists and answers
// are untrusted: every value reaches the page through textContent.
import { nextOf } from "./onboard.js";
import { blamed, boxes, flag, formWords, noticeIn, redOf } from "./reef-form.js";
import { isHeld, isObject, listOf, matches, own, sentenceOf, valueAt } from "./reef-read.js";
import { shellWord } from "./teams.js";

const TEXTS = {
  en: {
    act: "Deploy", fresh: "New delivery", title: (name) => `Deploy ${name}`, workload: "Workload", environment: "Environment", what: "What to run", image: "Image", imageHelp: "With a tag or a digest.",
    wrong: "It takes an image with a tag or a digest.", any: "An image", anyLine: "Any image, with its tag or digest.", newest: "The newest",
    ask: (name) => `Deploy ${name}?`, creates: (name, where) => `It creates ${name} in ${where}.`, runs: (image) => `It runs ${image} now.`, unseen: "It changes what runs there now.",
    again: "It has this image already: its tag is read again.", will: (image) => `It will run ${image}.`, held: "Nothing runs until its Approval.", doubt: "The last try had no answer: this may deploy it twice.",
    ends: (name) => ({ saved: ["Deploy of ", name, " requested"], failed: ["Deploy of ", name, " was not requested"], unknown: ["Deploy of ", name, " may not have been requested"] }),
    waits: (name) => `${name} waits for its Approval`, notYet: "It was not requested yet.", before: "The deploy before this one was requested; this one was not.", unchecked: "The API could not check it: try again.", refused: "The API refused it.", forbidden: "You may not deploy there: ask an administrator.",
    changed: "It changed meanwhile: deploy again to see how.", going: (name) => `${name} is being deleted: wait until it is gone.`, other: (name) => `${name} already runs it there: deploy from that one.`,
  },
  "pt-BR": {
    act: "Fazer deploy", fresh: "Criar delivery", title: (name) => `Fazer deploy de ${name}`, workload: "Workload", environment: "Ambiente", what: "O que rodar", image: "Imagem", imageHelp: "Com uma tag ou um digest.",
    wrong: "Este campo leva uma imagem com uma tag ou um digest.", any: "Uma imagem", anyLine: "Qualquer imagem, com a tag ou o digest.", newest: "O mais novo",
    ask: (name) => `Fazer deploy de ${name}?`, creates: (name, where) => `Isto cria ${name} em ${where}.`, runs: (image) => `Agora roda ${image}.`, unseen: "Isto muda o que roda lá agora.",
    again: "A imagem já é esta: a tag é lida de novo.", will: (image) => `Vai rodar ${image}.`, held: "Nada roda até a Approval.", doubt: "A última tentativa ficou sem resposta: isto pode fazer o deploy duas vezes.",
    ends: (name) => ({ saved: ["Deploy pedido: ", name, ""], failed: ["Deploy não pedido: ", name, ""], unknown: ["Deploy talvez não pedido: ", name, ""] }),
    waits: (name) => `${name} aguarda a Approval`, notYet: "Ainda não foi pedido.", before: "O deploy anterior foi pedido; este não.", unchecked: "A API não conseguiu verificar: tente de novo.", refused: "A API recusou.", forbidden: "Você não pode fazer deploy ali: peça a um administrador.",
    changed: "Houve uma mudança nesse meio-tempo: faça o deploy de novo para ver qual.", going: (name) => `${name} está sendo apagada: espere terminar.`, other: (name) => `${name} já roda isto lá: faça o deploy por ela.`,
  },
};
const textsOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

const NAME = /^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$/;
const DIGEST = /^sha256:[a-f0-9]{64}$/;
// The choice that is no Build: a Build's own starts with "build/".
const IMAGE = "image";
// A refusal of a deploy names both rights, or what an Environment serves: longer than a form's.
const REFUSAL_MOST = 400;

const textAt = (object, path) => {
  const value = valueAt(object, path);
  return typeof value === "string" ? value : "";
};
const nameOf = (object) => textAt(object, ".metadata.name");

// The Builds of a Workload a deploy takes, those that pushed an image, the newest first.
export const buildsOf = (items, workload) => listOf(items)
  .filter((each) => textAt(each, ".spec.workload") === workload && matches(NAME, nameOf(each)) && textAt(each, ".status.phase") === "Succeeded" && DIGEST.test(textAt(each, ".status.digest")) && !valueAt(each, ".metadata.deletionTimestamp"))
  .sort((a, b) => textAt(b, ".metadata.creationTimestamp").localeCompare(textAt(a, ".metadata.creationTimestamp")) || nameOf(a).localeCompare(nameOf(b)));

// The command that deploys the same.
export function deployCommand({ workload = "", environment = "", build = "", image = "" }) {
  const target = workload && environment ? shellWord(`${workload}@${environment}`) : `${workload ? shellWord(workload) : "<workload>"}@${environment ? shellWord(environment) : "<environment>"}`;
  return `nereus workload deploy ${target} ${build ? flag("build", build) : image ? flag("image", image) : "--image <image>"}`;
}

// An image as a line of the confirmation says it: a long one is cut in the middle, so its tag and its digest are read.
const [IMAGE_MOST, IMAGE_END] = [300, 220];
export const imageShown = (image) => (image.length > IMAGE_MOST ? `${image.slice(0, IMAGE_MOST - IMAGE_END - 1)}…${image.slice(-IMAGE_END)}` : image);

// A Delivery as a deploy left it: another one's changes it, since each writes when it was asked.
const stampOf = (object) => (object ? JSON.stringify([textAt(object, ".metadata.uid"), object.spec]) : "");

// The can-i question of verb on Deliveries at the owner of a Delivery's Workload, since it has none of its own, or at the instance
// for a Workload that is not there or may not be seen. null for an owner that makes no sense.
function atItsWorkload(verb, object, items) {
  const found = listOf(items("catalog", "workloads")).find((each) => nameOf(each) === textAt(object, ".spec.workload"));
  const owner = valueAt(found, ".spec.owner");
  const key = ["id", "name"].find((each) => typeof own(owner, each) === "string");
  if (owner !== undefined && !(key && typeof own(owner, "kind") === "string")) {
    return null;
  }
  return { verb, reef: "delivery", kinds: "deliveries", ...(owner ? { owner: { kind: owner.kind, [key]: owner[key] } } : {}) };
}

// The one of a deploy into its Environment, on the Environment itself.
const onItsEnvironment = (object) => ({ verb: "deploy", reef: "environment", kinds: "environments", name: textAt(object, ".spec.environment") });

// What can-i is asked before a Delivery's Logs or Delete, as the API asks (ran_asks): verb at its Workload's owner, and deploy on its
// Environment. An Environment that is gone is asked on the instance, and no list here says which are, so either answer will do: who may
// on the instance may on each. A catalog the portal does not have, or that could not be read, is asked on the instance. null while the
// Workloads are still being read.
export function ranQuestions(verb, object, { reefs, items, state }) {
  if (listOf(reefs).some((each) => own(each, "name") === "catalog") && ["waiting", "slow"].includes(state("catalog", "workloads"))) {
    return null;
  }
  const at = atItsWorkload(verb, object, items);
  const there = onItsEnvironment(object);
  const { name, ...anywhere } = there;
  return at && [at, name ? [there, anywhere] : anywhere];
}

export const deploy = {
  id: "deploy",
  icon: "rocket-launch",
  verb: "deploy",
  // It makes one from the shell's plus and changes an opened one, by make() in place of an ask.
  makes: true,
  label: (lang) => textsOf(lang).act,
  fresh: (lang) => textsOf(lang).fresh,
  offered: (object) => textAt(object, ".spec.workload") !== "" && textAt(object, ".spec.environment") !== "",
  // No card.
  read: () => null,

  // What can-i is asked before the button of an opened one, both of what the API asks (deploy_asks). null while the Workloads are not read.
  questions(object, { items, state }) {
    const read = state("catalog", "workloads");
    const at = read === "read" || read === "refused" ? atItsWorkload("deploy", object, items) : null;
    return at && [at, onItsEnvironment(object)];
  },

  // What it is asked before its Delete, which stops what a deploy started.
  deletion: (object, around) => ranQuestions("delete", object, around),

  // Whether its Nereid still works on the last deploy: read again until it does not.
  waits(object) {
    const ready = listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready");
    return !isHeld(object) && (!ready || own(ready, "reason") === "Delivering" || valueAt(object, ".status.observedGeneration") !== valueAt(object, ".metadata.generation"));
  },

  // Opens the sheet over anchor. object: the Delivery to deploy again, null for a new one. The rest is the screen's:
  //   choices(entry): the objects of the kind entry.to names, as options (reef-form.js formSheet)
  //   list(path): { state: "read" | "failed" | "refused", items }
  //   send(body, dryRun): the deploy, a promise of the API's answer (onboard.js asked)
  //   unsure(): the deploy may have been done: nobody answered, or the API failed
  //   time(value): a time as a person reads it
  // It ends in the outcome that fills the sheet (#4473, NDS AF5): green says that the API took the deploy, never that it runs.
  // Resolves { name, object, said }, said the words of one an approval holds, else null; null when closed with nothing deployed.
  async make(anchor, { doc, kit, lang }, { path, object, cli, choices, list, send, unsure, time }) {
    const [words, own_] = [textsOf(lang), formWords(lang)];
    const { h, typed, pick, locked } = boxes(doc, kit, own_, lang);
    const entry = (id, more = {}) => ({ id, path: `.spec.${id}`, label: { en: words[id] }, help: null, example: "", required: true, control: "pick", options: [], type: { type: "string" }, ...more });
    const { element: refusal, refuse, clear } = noticeIn(h);
    const image = typed(entry("image", { control: "text", help: { en: words.imageHelp }, example: "registry.example.com/hello:1.0" }), object ? textAt(object, ".spec.image") : "");
    const place = h("div", "");

    let what = null;
    const showImage = () => {
      if (what.get() !== IMAGE) {
        image.element.remove();
      } else if (!image.element.isConnected) {
        place.append(image.element);
      }
    };
    // What to run, for one Workload: its Builds, read again for each, the newest chosen, or any image.
    const offer = (workload) => {
      const box = pick(entry("what"), "", async () => {
        const { state, items } = await list("/v1/build/builds");
        const builds = buildsOf(items, workload);
        if (!box.get()) {
          box.set(builds.length ? `build/${nameOf(builds[0])}` : IMAGE);
        }
        if (what === box) {
          showImage();
        }
        const line = (each, at) => [textAt(each, ".spec.branch"), time(textAt(each, ".metadata.creationTimestamp")), at ? "" : words.newest].filter(Boolean).join(" · ");
        return { state, options: [...builds.map((each, at) => ({ value: `build/${nameOf(each)}`, title: `build/${nameOf(each)}`, line: line(each, at) })), { value: IMAGE, title: words.any, line: words.anyLine }] };
      }, showImage);
      what = box;
      place.replaceChildren(box.element);
    };

    const workload = object ? null : pick(entry("workload"), "", () => choices({ to: "catalog/workloads" }), () => offer(workload.get()));
    const environment = object ? null : pick(entry("environment"), "", () => choices({ to: "environment/environments" }));
    const body = h("div", "reef-form", kit.legend(doc, own_.star), refusal,
      workload ? workload.element : locked("workload", words.workload, textAt(object, ".spec.workload")),
      environment ? environment.element : locked("environment", words.environment, textAt(object, ".spec.environment")), place);
    if (object) {
      offer(textAt(object, ".spec.workload"));
    }

    const asked = () => {
      const run = what ? what.get() : "";
      return {
        workload: workload ? workload.get() : textAt(object, ".spec.workload"), environment: environment ? environment.get() : textAt(object, ".spec.environment"),
        ...(run === IMAGE ? { image: image.get().trim() } : run ? { build: run.slice("build/".length) } : {}),
      };
    };
    // lost: the deploy whose answer never came, { name, image, stamp, asked }, kept until it is seen: the Delivery is read before another is sent.
    let [result, lost, called] = [null, null, object ? nameOf(object) : ""];
    const red = (answer, line = "") => {
      // A refusal of another deploy than the lost one is sure: that one was never sent.
      const same = Boolean(lost) && stillAsks();
      const found = redOf(answer, own_, lang, { known: !same, line, check: lost ? check : null });
      return !lost && line && nextOf(answer) === "change" ? { ...found, check: async () => () => refuse(line) } : found;
    };
    const refused = (answer) => {
      if (answer.code === "Held") {
        return () => refuse(words.waits(called));
      }
      if (answer.status === 401) {
        return red(answer);
      }
      const at = blamed(answer.message, [entry("image")], lang);
      if (at && at.id === "image" && image.element.isConnected) {
        return () => {
          // The API speaks English: what it says of the image's shape is said in the page's language.
          image.say(lang !== "en" && answer.message.startsWith("--image takes ") ? words.wrong : sentenceOf(at.text, words.refused, REFUSAL_MOST));
          image.focus();
        };
      }
      const ours = answer.status === 403 ? words.forbidden : !answer.status || answer.status >= 500 ? words.unchecked : words.refused;
      return red(answer, sentenceOf(answer.message, ours, REFUSAL_MOST));
    };
    // The Delivery of a name now, null when the list has none, undefined when it was not read.
    const latest = async (name) => {
      const { state, items } = await list(path);
      return state === "read" ? items.find((each) => nameOf(each) === name) || null : undefined;
    };

    const done = (name, found, held = false) => {
      const waits = held || isHeld(found);
      called = name;
      result = { name, object: found, said: waits ? words.waits(name) : null };
      return waits ? { held: true } : true;
    };
    // Whether the Delivery holds the deploy with no answer: it changed since, and runs what was asked.
    const landed = (now) => Boolean(now) && stampOf(now) !== lost.stamp && textAt(now, ".spec.image") === lost.image;
    // Before the form is back from a red.
    const stillAsks = () => JSON.stringify(asked()) === lost.asked;
    const check = async () => {
      const now = await latest(lost.name);
      if (now === undefined) {
        return () => refuse(own_.unknown);
      }
      if (!landed(now)) {
        return () => refuse(words.notYet);
      }
      // Green is for what the form asks for: something else was chosen since.
      if (!stillAsks()) {
        lost = null;
        return () => refuse(words.before);
      }
      return done(lost.name, now);
    };
    // What was agreed to, as the question said it: Try again asks no more while it would say the same.
    let agreed = "";
    const save = () => {
      clear();
      const all = [["workload", workload], ["environment", environment], ["what", what], ["image", what && what.get() === IMAGE ? image : null]].filter(([, box]) => box);
      all.forEach(([, box]) => box.say(""));
      const empty = all.filter(([, box]) => !box.get().trim());
      if (empty.length) {
        empty.forEach(([id, box]) => box.say(own_.wrong.required(words[id])));
        empty[0][1].focus();
        return false;
      }
      return write();
    };
    const write = async () => {
      const { workload: runs, environment: where, ...source } = asked();
      const deployment = { target: `${runs}@${where}`, ...source };
      called = object ? called : runs;
      const dry = await send(deployment, true);
      if (!dry.ok) {
        return refused(dry);
      }
      const [name, next] = [own(dry.body, "name"), textAt(dry.body, ".spec.image")];
      const before = matches(NAME, name) && next ? await latest(name) : undefined;
      if (before === undefined) {
        return red({}, words.unchecked);
      }
      if (object && name !== nameOf(object)) {
        return red({ status: 409 }, words.other(name));
      }
      called = name;
      if (valueAt(before, ".metadata.deletionTimestamp")) {
        return red({ status: 409 }, words.going(name));
      }
      const doubt = lost && lost.name === name;
      const now = textAt(before, ".spec.image");
      if (doubt && lost.image === next && landed(before)) {
        return done(name, before);
      }
      const held = isObject(own(dry.body, "held")) || isHeld(before);
      const what = [
        before ? (now === next ? words.again : words.runs(imageShown(now))) : own(dry.body, "exists") === true ? words.unseen : words.creates(name, where),
        words.will(imageShown(next)), held ? words.held : "", doubt ? words.doubt : "",
      ].filter(Boolean);
      const question = JSON.stringify([name, stampOf(before), what]);
      const yes = question === agreed || await kit.confirm(doc.activeElement && body.contains(doc.activeElement) ? doc.activeElement : body, {
        verb: "deploy", name, title: words.ask(name), button: words.act, cancel: own_.cancel, icon: "rocket-launch", tone: "primary",
        what,
      });
      if (!yes) {
        return false;
      }
      agreed = question;
      const after = await latest(name);
      if (after === undefined) {
        return red({}, words.unchecked);
      }
      if (stampOf(after) !== stampOf(before)) {
        return () => refuse(words.changed);
      }
      const answer = await send(deployment, false);
      if (!answer.ok && (!answer.status || answer.status >= 500)) {
        lost = { name, image: next, stamp: stampOf(before), asked: JSON.stringify(asked()) };
        unsure();
        return red(answer);
      }
      if (!answer.ok) {
        return refused(answer);
      }
      const written = own(answer.body, "object");
      const found = nameOf(written) ? written : null;
      return done(found ? nameOf(found) : name, found, isObject(own(answer.body, "held")));
    };

    await kit.sheet(anchor, {
      title: object ? words.title(nameOf(object)) : words.fresh, body, verb: words.act, words: { ...cli, cancel: own_.cancel, close: own_.close },
      command: () => deployCommand(asked()), save, feedback: () => words.ends(called),
    });
    return result;
  },
};
