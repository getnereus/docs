// Environments' New environment (#3201; five steps since #3296, the mockup docs/specs/0017-user-onboarding/
// project-picker.html): a dialog of five steps, one thing each (Projects, Mandate, Name, Expiry, Review), that ends with
// the command `nereus environment create` runs, and creates the Environment. The Organization comes from the context.
// The track: a bar per step, its name and what was chosen under it; under 600 px one line, "Step 2 of 5 · Mandate", over
// five segments. A done step is a tap back to it, and a step opens only once those before it are ready. Its pure parts
// live in environments.js (test_environment_create.mjs) and expiry.js (test_expiry.mjs).
import { CREATE_STEPS, createBody, createCommand, createMandates, createPlaces, nameProblem, stepOpen, stepReady, stepState, suggestedName, trackLine, trackSummary } from "./environments.js";
import { busy, commandButton, field, modal } from "./actions.js";
import { expiryChips } from "./expiry.js";
import { icon } from "./icons.js";
import { dialogView, servesBlock } from "./serves.js";

// newEnvironment(anchor, {read, create, lost, taken, project, context}): read() answers [organizations, projects,
// mandates, environments], the items of their list routes; create(name, body) sends the PUT, says it was done, and throws
// with the API's message when refused; lost(message): a refusal that comes once the dialog is closed; taken: the names in
// use. Resolves with the name created, or a falsy value when closed (Escape, the close, the scrim). project: a Project's
// id that starts chosen (#3259, the Organizations' Project detail); none starts with the active Project. context: the
// context panel (context.js): its Organization is the one the Environment goes to, and its multi mode picks the
// Projects (#3296).
export function newEnvironment(anchor, { read, create, lost = () => {}, taken = [], project = null, context = null }) {
  const doc = anchor.ownerDocument;
  const make = (tag, className = "", words = null) => {
    const made = doc.createElement(tag);
    if (className) {
      made.className = className;
    }
    if (words !== null) {
      made.textContent = words;
    }
    return made;
  };
  const button = (className, words, data = {}) => {
    const made = make("button", className, words);
    made.type = "button";
    Object.assign(made.dataset, data);
    return made;
  };
  const st = {
    step: 0, furthest: 0, organization: null, ids: [], name: "", typed: false, mandate: null,
    places: null, items: null, mandates: null, failure: "", all: false, sending: false,
  };
  const expiry = expiryChips(doc, { value: "4h", field });
  // The Projects chosen, by their path in the Organization; an id it does not list is left out.
  const projects = () => {
    const known = new Map((st.organization ? st.organization.projects : []).map((each) => [each.id, each]));
    return st.ids.filter((id) => known.has(id)).map((id) => known.get(id));
  };
  const chosen = () => ({ organization: st.organization, projects: projects(), name: st.name, mandate: st.mandate, expiry: expiry.read() });
  // The name follows the choices before it until the person types one.
  const follow = () => {
    if (!st.typed) {
      const first = projects()[0];
      st.name = first ? suggestedName(first.name, st.mandate ? st.mandate.name : "", taken) : "";
    }
  };

  // A window that changes size may show or hide the pane's shadows.
  const view = doc.defaultView;
  let onResize = () => {};
  const resized = () => onResize();
  view.addEventListener("resize", resized);

  const shown = modal(anchor, (box, close) => {
    box.className = "env-wiz";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "New environment");
    const top = make("div", "env-wiz-top");
    const head = make("header", "env-wiz-head");
    const shut = button("nk-icon-action", null, { act: "close" });
    shut.setAttribute("aria-label", "Close");
    shut.append(icon(doc, "close"));
    head.append(shut, make("h2", "env-wiz-title", "New environment"));
    const track = make("nav", "env-track");
    track.setAttribute("aria-label", "Steps");
    const compact = make("div", "env-track-c");
    top.append(head, track, compact);
    const pane = make("div", "env-wiz-pane");
    pane.setAttribute("role", "group");
    pane.tabIndex = -1;
    const foot = make("footer", "env-wiz-foot");
    const failure = make("p", "env-wiz-error");
    failure.setAttribute("role", "alert");
    const back = button("nk-button", "Back", { act: "back", variant: "outlined" });
    const next = button("nk-button", "Next", { act: "next", variant: "filled" });
    foot.append(failure, back, make("span", "env-wiz-gap"), next);
    box.append(top, pane, foot);

    // The head and the actions hold still; only the pane scrolls, with a shadow on the edge it was scrolled away from.
    const lift = () => {
      box.toggleAttribute("data-lift-top", pane.scrollTop > 0);
      box.toggleAttribute("data-lift-end", pane.scrollTop + pane.clientHeight < pane.scrollHeight - 1);
    };
    pane.addEventListener("scroll", lift, { passive: true });
    onResize = lift;

    const ready = (at) => stepReady(at, chosen(), taken);
    const drawTrack = () => {
      const now = chosen();
      track.replaceChildren(...CREATE_STEPS.map((title, at) => {
        const state = stepState(at, st.step, now, taken);
        const marker = button("", null, { step: String(at), st: state });
        if (at === st.step) {
          marker.setAttribute("aria-current", "step");
        }
        marker.disabled = !stepOpen(at, now, taken);
        marker.append(make("i", "env-track-bar"), make("b", "env-track-t", title), make("small", "env-track-v", trackLine(at, st.step, now, st.furthest)));
        return marker;
      }));
      const said = trackSummary(st.step, now);
      const segments = make("span", "env-track-segs");
      segments.setAttribute("aria-hidden", "true");
      segments.append(...CREATE_STEPS.map((_, at) => {
        const segment = make("i");
        segment.toggleAttribute("data-done", at <= st.step);
        return segment;
      }));
      const where = make("b", "env-track-where", `${said.step} · `);
      where.append(make("span", "", said.title));
      compact.replaceChildren(segments, where, make("small", "", said.line));
      back.hidden = st.step === 0;
      back.disabled = st.sending;
      pane.setAttribute("aria-label", CREATE_STEPS[st.step]);
      next.textContent = st.step === CREATE_STEPS.length - 1 ? "Create" : "Next";
      next.disabled = st.sending || !ready(st.step);
    };

    const titled = (words) => make("h3", "env-wiz-h", words);
    const wait = (words) => make("div", "env-wiz-wait", words);
    const star = () => make("span", "nk-field-star", "*");

    // Step 1, Projects: the Serves card (serves.js, the one Edit Environment shows). Only the Projects ticked by name are
    // served.
    const servesCard = () => {
      const n = projects().length;
      let note = "";
      if (st.places && !st.organization) {
        note = "No Organization yet: create one with nereus organization create.";
      } else if (!n) {
        note = "None yet: choose at least one";
      }
      return servesBlock(doc, {
        view: dialogView(projects().map((each) => each.id), st.items, st.all),
        active: context ? context.project() : null,
        wait: st.places ? "" : st.failure || "Loading…",
        note,
        canChange: Boolean(context && st.organization),
      });
    };
    const servesStep = () => [titled("Projects"), servesCard()];

    // Step 2, Mandate: who makes it, and with which Nereid.
    const mandateStep = () => {
      const mandates = make("div", "env-kinds");
      mandates.setAttribute("role", "group");
      mandates.setAttribute("aria-label", "Mandate");
      const label = make("p", "env-kinds-label", "Who makes it, and with which Nereid");
      label.append(star());
      if (!st.mandates) {
        mandates.append(wait(st.failure || "Loading…"));
      } else if (!st.mandates.length) {
        mandates.append(wait("No Mandate makes Environments: create one with nereus mandate create <mandate> --reef environment --nereid <nereid> --default."));
      }
      for (const each of st.mandates || []) {
        const card = button("", null, { mandate: each.name });
        card.setAttribute("aria-pressed", String(Boolean(st.mandate && st.mandate.name === each.name)));
        const glyph = make("span", "env-kind-icon");
        glyph.setAttribute("aria-hidden", "true");
        glyph.append(icon(doc, "cloud"));
        const words = make("span", "env-kind-text");
        words.append(make("b", "", `${each.name}${each.default ? " (default)" : ""}`), make("small", "", `Nereid ${each.nereid}`));
        card.append(glyph, words);
        mandates.append(card);
      }
      return [titled("Mandate"), label, mandates];
    };

    // Step 3, Name: suggested from the choices before it, checked as typed.
    const nameBox = field(doc, { name: "name", label: "Name", required: true });
    const nameInput = nameBox.querySelector("input");
    nameInput.autocomplete = "off";
    nameInput.spellcheck = false;
    const nameSaid = make("span", "env-name-said");
    nameSaid.setAttribute("aria-live", "polite");
    nameBox.querySelector(".nk-field-error").before(nameSaid);
    nameSaid.id = "env-wiz-name-said";
    nameInput.setAttribute("aria-describedby", `${nameSaid.id} ${nameInput.getAttribute("aria-describedby") || ""}`.trim());
    const nameChecked = () => {
      const problem = st.name || st.typed ? nameProblem(st.name, taken) : "";
      nameSaid.textContent = problem || "Lowercase letters, digits and hyphens";
      nameSaid.dataset.level = problem ? "error" : "help";
      nameBox.toggleAttribute("data-invalid", Boolean(problem));
      nameInput.setAttribute("aria-invalid", String(Boolean(problem)));
    };
    nameInput.addEventListener("input", () => {
      st.name = nameInput.value.trim();
      st.typed = true;
      nameChecked();
      drawTrack();
    });
    const nameStep = () => {
      nameInput.value = st.name;
      nameChecked();
      const form = make("div", "env-wiz-form");
      form.append(nameBox);
      return [titled("Name"), form];
    };

    // Step 4, Expiry: the chips 1h, 4h, 1d, 7d, Never and Custom.
    const expiryStep = () => [titled("Expiry"), expiry.element];

    // Step 5, Review: a card per step, each with Edit back to it, then the command.
    const card = (at, title, lines) => {
      const part = make("section", "env-rv-card");
      const top = make("header");
      const edit = button("nk-button", "Edit", { step: String(at), variant: "text" });
      edit.setAttribute("aria-label", `Edit ${title}`);
      top.append(make("h4", "", title), edit);
      part.append(top, ...lines.map(([key, value]) => {
        const row = make("div", "env-rv-row");
        row.append(make("span", "", key), make("b", "", value));
        return row;
      }));
      return part;
    };
    const review = () => {
      const now = chosen();
      const ex = now.expiry;
      const cards = make("div", "env-rv-cards");
      cards.append(
        card(0, "Projects", [["Organization", st.organization.name], ["Serves", now.projects.map((each) => each.name).join(", ")]]),
        card(1, "Mandate", [["Mandate", `${st.mandate.name}${st.mandate.default ? " (default)" : ""}`], ["Nereid", st.mandate.nereid]]),
        card(2, "Name", [["Name", st.name]]),
        card(3, "Expiry", [["Expires", ex.never ? "Never" : ex.label === ex.cli ? ex.cli : `${ex.label}, sent as ${ex.cli}`]]),
      );
      const cli = make("div", "env-rv-cli");
      cli.append(commandButton(doc, () => createCommand(chosen())));
      return [titled("Review"), make("p", "env-wiz-lead", "Check it, then create. The portal runs the same as this command."), cards, cli];
    };

    const drawPane = () => {
      pane.replaceChildren(...[servesStep, mandateStep, nameStep, expiryStep, review][st.step]());
      drawTrack();
      view.requestAnimationFrame(lift);
    };
    // Where the focus lands on a step: its control, or the pane itself (Review: never on Create, so a second click or a
    // held Enter that brought it there does not create).
    const focusStep = () => {
      const first = [
        () => pane.querySelector('.env-srv-foot [data-act="change"]:not(:disabled)'),
        () => pane.querySelector('[data-mandate][aria-pressed="true"]') || pane.querySelector("[data-mandate]"),
        () => nameInput,
        () => (expiry.element.querySelector('.nk-expiry-custom:not([hidden]) input') || expiry.element.querySelector('[data-expiry][aria-pressed="true"]')),
        () => pane,
      ][st.step]();
      (first || pane).focus();
    };
    const go = (at) => {
      if (at >= 2) {
        follow();
      }
      st.step = at;
      st.furthest = Math.max(st.furthest, at);
      failure.textContent = "";
      drawPane();
      pane.scrollTop = 0;
      focusStep();
    };

    // The Projects, from the context panel in its multi mode: every tick draws the card and the track again.
    const change = (from) => {
      if (!context || !st.organization) {
        return;
      }
      context.chooseMany(from, {
        values: st.ids,
        // The wizard's Organization, which a Project given may set apart from the bar's.
        org: st.organization.id,
        pick: (ids) => {
          st.ids = [...ids];
          if (st.furthest >= 2) {
            follow();
          }
          if (box.isConnected && st.step === 0) {
            drawPane();
          }
        },
      }).then(() => {
        const again = box.isConnected && st.step === 0 && pane.querySelector('.env-srv-foot [data-act="change"]');
        if (again && !box.contains(doc.activeElement)) {
          again.focus();
        }
      });
    };

    box.addEventListener("input", (event) => {
      if (st.step === 3 && expiry.element.contains(event.target)) {
        drawTrack();
      }
    });
    box.addEventListener("click", (event) => {
      const target = event.target;
      // While Create is on its way, the dialog holds still: what it sends is what was reviewed.
      if (st.sending) {
        return;
      }
      if (target.closest("[data-act='close']")) {
        close(null);
        return;
      }
      const changing = target.closest("[data-act='change']");
      if (changing && !changing.disabled) {
        change(changing);
        return;
      }
      if (target.closest("[data-act='all']")) {
        st.all = !st.all;
        drawPane();
        const more = pane.querySelector("[data-act='all']");
        if (more) {
          more.focus();
        }
        return;
      }
      const mandate = target.closest("[data-mandate]");
      if (mandate) {
        st.mandate = st.mandates.find((each) => each.name === mandate.dataset.mandate);
        if (st.furthest >= 2) {
          follow();
        }
        drawPane();
        pane.querySelector(`[data-mandate="${CSS.escape(st.mandate.name)}"]`).focus();
        return;
      }
      const step = target.closest("[data-step]");
      if (step && !step.disabled) {
        go(Number(step.dataset.step));
        return;
      }
      if (target.closest("[data-act='back']")) {
        go(st.step - 1);
        return;
      }
      if (target.closest("[data-act='next']") && !next.disabled) {
        if (st.step < CREATE_STEPS.length - 1) {
          go(st.step + 1);
          return;
        }
        // A double click on Next at Expiry lands its second click here: it creates nothing.
        if (event.detail > 1) {
          return;
        }
        const name = st.name;
        st.sending = true;
        nameInput.disabled = true;
        drawTrack();
        // Busy until the answer (#3397): Create disabled with aria-busy, a second click sends nothing.
        busy(next, () => create(name, createBody(chosen())).then(() => close(name), (refused) => {
          st.sending = false;
          nameInput.disabled = false;
          if (!box.isConnected) {
            lost(refused.message);
            return;
          }
          failure.textContent = refused.message;
          drawTrack();
        })).catch((error) => console.error(error));
      }
    });

    read().then(([organizations, projectItems, mandates, environments]) => {
      st.places = createPlaces(organizations, projectItems, environments);
      st.items = projectItems;
      st.mandates = createMandates(mandates);
      st.mandate = st.mandates.find((each) => each.default) || st.mandates[0] || null;
      // The Organization: the one the Project given sits in, else the context's, else the first.
      const holds = (id) => (place) => place.projects.some((one) => one.id === id);
      const current = context ? context.current() : null;
      st.organization = (project && st.places.find(holds(project))) || st.places.find((each) => each.id === current) || st.places[0] || null;
      const start = project || (context ? context.project() : null);
      st.ids = start && st.organization && holds(start)(st.organization) ? [start] : [];
    }, (refused) => {
      st.failure = `Could not read the Projects and the Mandates: ${refused.message}`;
    }).then(() => {
      if (box.isConnected) {
        const focused = box.contains(doc.activeElement) && doc.activeElement !== shut;
        drawPane();
        if (!focused && st.step === 0) {
          focusStep();
        }
      }
    });
    drawPane();
    return shut;
  });
  shown.then(() => view.removeEventListener("resize", resized));
  return shown;
}
