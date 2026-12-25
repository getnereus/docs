// The test live view (#3766, journey #3596, ADR 0022): the custom element <nereus-checks>, which the reference Nereid of the
// data Reef serves from ui/ and the portal mounts as Checks. It shows Nereus's own check and test runs as they go, from the
// followed list of the live events of nereus-checks (GET /v1/data/products/nereus-checks/events/follow), read through the api
// the portal sets. The approved mockup: docs/specs/portal-pattern/checks-live.html; the NDS entry: nds/screens/checks-live/.
//
// It fills the kit's Split: the runs, and the one on the main shot, which the screen picks (a failure, a lost run, the longest
// running) until the person picks one. A phone shows the list, summarized, and a tap opens a run. The layers sit under both.
//
// Followed only while the person sees it: a person holds five followed lists at most. The API ends a list after 30 seconds, so
// it is opened again from where it was. checks-model.js computes what is shown, checks-view.js writes it, checks-text.js says it;
// checks-history.js is the other tab, History, over the runs already recorded.
import { GROUPS, historyOf, lanesHtml, rowsHtml, sheetOf } from "./checks-history.js";
import { Runs, layersOf, worldOf } from "./checks-model.js";
import { answered, follow, timeOf } from "./checks-stream.js";
import { TONES, emptyHtml, icon, itemHtml, listHtml, stripHtml } from "./checks-view.js";
import { wordsOf } from "./checks-text.js";

const PRODUCT = "/v1/data/products/nereus-checks";
export const FOLLOW = `${PRODUCT}/events/follow?mark=true`;
export const EVENTS = `${PRODUCT}/events`;
const MINE = "nereus.checks.mine";
const GROUP = "nereus.checks.group";
const TICK_MS = 1000;
// How often the history is read, and how long after a run ended, once its record is there too.
const HISTORY_MS = 60000;
const RECORDED_MS = 8000;
// The least time between two such reads, however many runs end.
const APART_MS = 15000;
// How often the followed list proves it is alive, at the least: the API ends and opens it again every 30 seconds.
const EVERY = 30;
// A list opened again asks only for the last two minutes, when it was read this lately; else for the whole hour.
const AGAIN_MS = 90000;
const SHORT_MS = 3000;
const SKEW_MS = 3000;
const RETRY_MS = [1000, 3000, 10000, 30000];
const FULL_WAIT_MS = 10000;

const Base = globalThis.HTMLElement ?? class {};

// The History tab's widths, in pixels: from WIDE it has lanes, and from PAIRS a check's go two to a row; a bar takes SLOT, and
// what is beside a lane's bars, its words and its failures, SIDES (PAIR_SLOT and PAIR_SIDES in a pair).
const WIDE = 760;
const PAIRS = 1120;
const SLOT = 44;
const PAIR_SLOT = 34;
const SIDES = 500;
const PAIR_SIDES = 300;

const kept = {
  group: () => { try { const found = localStorage.getItem(GROUP); return GROUPS.includes(found) ? found : "layer"; } catch { return "layer"; } },
  keepGroup: (group) => { try { localStorage.setItem(GROUP, group); } catch { /* private browsing: for this visit alone */ } },
  mine: () => { try { return localStorage.getItem(MINE) === "on"; } catch { return false; } },
  keep: (on) => { try { localStorage.setItem(MINE, on ? "on" : "off"); } catch { /* private browsing: for this visit alone */ } },
};

// Makes the children of `node` the ones of `next`, keeping what is the same, so a redraw every second keeps the focus and a
// tap under way: a child is matched by its data-key, else by its place. The ones gone leave first, so the others need no move.
export function morph(node, next) {
  const wanted = new Set([...next.children].map((child) => child.dataset.key).filter(Boolean));
  for (const child of [...node.children]) if (child.dataset.key && !wanted.has(child.dataset.key)) child.remove();
  const keyed = new Map([...node.children].filter((child) => child.dataset.key).map((child) => [child.dataset.key, child]));
  const wants = [...next.childNodes];
  wants.forEach((want, place) => {
    const key = want.nodeType === 1 ? want.dataset.key : undefined, here = node.childNodes[place];
    const had = key ? keyed.get(key) : here && !(here.nodeType === 1 && here.dataset.key) ? here : null;
    if (!had || had.nodeType !== want.nodeType || had.nodeName !== want.nodeName) {
      node.insertBefore(want, here || null);
      return;
    }
    if (had !== here) node.insertBefore(had, here || null);
    if (had.nodeType === 3) {
      if (had.data !== want.data) had.data = want.data;
      return;
    }
    for (const { name } of [...had.attributes]) if (name !== "style" && !want.hasAttribute(name)) had.removeAttribute(name);
    for (const { name, value } of [...want.attributes]) if (had.getAttribute(name) !== value) had.setAttribute(name, value);
    morph(had, want);
  });
  while (node.childNodes.length > wants.length) node.lastChild.remove();
}

export class NereusChecks extends Base {
  constructor() {
    super();
    this.root = this.attachShadow({ mode: "open" });
    this.language = "en";
    this.mine = kept.mine();
    [this.shownTab, this.group, this.layer, this.pastRun, this.more, this.counted] = ["live", kept.group(), "", "", "", ""];
    this.me = "";
    this.reading = false;
    this.failures = 0;
    this.skew = 0;
    this.reset();
    this.onChange = () => this.follow();
  }

  // Nothing read yet: the runs, the history, the layers and the steps (null, not read), when the followed list was last known to be read
  // whole (caught), when it first opened (opened, 0 for never), whether the history was asked, and what went wrong.
  reset() {
    this.runs = new Runs();
    [this.past, this.layers, this.steps, this.checks, this.failedRuns, this.caught, this.problem, this.world] = [null, null, null, null, null, null, null, null];
    [this.opened, this.settled, this.chosen, this.historyAt, this.soonAt, this.later] = [0, false, "", 0, 0, 0];
    this.historyRead = false;
    this.age = (this.age ?? 0) + 1;
  }

  get lang() {
    return this.language;
  }

  set lang(value) {
    this.language = value === "pt-BR" ? "pt-BR" : "en";
    if (this.frame) this.render();
  }

  connectedCallback() {
    for (const name of ["visibilitychange", "nereus-prefs"]) document.addEventListener(name, this.onChange);
    this.addEventListener("nereus-screen-shown", this.onChange);
    this.sizes?.observe(this);
    this.timer ??= setInterval(() => this.tick(), TICK_MS);
    if (this.built) return;
    this.built = true;
    this.setAttribute("data-frame", "split");
    this.root.innerHTML = `<link rel="stylesheet" href="${this.kit}"><link rel="stylesheet" href="${new URL("./checks.css", import.meta.url)}">`
      + '<div class="screen"><div class="nk-split" id="frame" data-pane="list" data-panes="one"><section class="nk-pane-list" id="list-pane"><div class="nk-pane-rows list" id="list"></div></section>'
      + '<section class="nk-pane-item" id="item-pane"><div class="nk-item-body item" id="item"></div></section></div><section class="strip" id="strip" hidden></section><section class="history" id="history" hidden></section><div id="empty" hidden></div></div>'
      + `<dialog class="nk-sheet" id="sheet" aria-labelledby="sheet-title"><div class="nk-sheet-head"><h2 class="nk-sheet-title" id="sheet-title"></h2><button type="button" class="nk-icon-action" id="sheet-close" data-action="close">${icon("close", 24)}</button></div><div class="nk-sheet-body" id="sheet-body"></div></dialog>`;
    this.$ = (id) => this.root.getElementById(id);
    this.root.addEventListener("click", (event) => {
      const target = event.target.closest?.("[data-action]");
      if (target) this.act(target.dataset.action, target.dataset.run ?? target.dataset.value);
    });
    // Escape closes the sheet by itself; a tap beside it lands on the dialog.
    this.$("sheet").addEventListener("close", () => this.look("", ""));
    // The scrim: a press and its release both outside the sheet, as the portal's own sheets do (static/actions.js).
    const outside = (event) => {
      const sheet = this.$("sheet"), at = sheet.getBoundingClientRect();
      return event.target === sheet && (event.clientX < at.left || event.clientX > at.right || event.clientY < at.top || event.clientY > at.bottom);
    };
    let pressed = false;
    this.$("sheet").addEventListener("mousedown", (event) => { pressed = outside(event); });
    this.$("sheet").addEventListener("click", (event) => pressed && outside(event) && this.$("sheet").close());
    // It is told too when the portal hides the screen: a sheet left open there would hold every click of the page.
    this.sizes = new ResizeObserver(() => {
      if (this.closest("[hidden]")) {
        if (this.$("sheet").open) this.$("sheet").close();
      } else if (this.shownTab === "history") this.render();
    });
    this.sizes.observe(this);
    Promise.all([import(this.split), import(this.itemHeader)]).then(([split, { itemHeader }]) => {
      const t = () => wordsOf(this.language);
      this.header = itemHeader(document);
      this.header.head.hidden = true;
      this.$("item-pane").prepend(this.header.head, this.header.bar);
      this.frame = split.splitFrame(this.$("frame"), { words: () => ({ widen: t().widen, narrow: t().narrow }), onClose: () => this.choose(""), onLayout: () => this.frame && this.render() });
      this.liveFrame = this.$("frame");
      this.loading = split.loading;
      this.skeleton();
      this.declare();
      this.follow();
    }).catch((error) => this.dispatchEvent(new CustomEvent("nereus-error", { bubbles: true, composed: true, detail: { message: "the Checks screen could not be drawn", cause: String(error && error.message), check: "reload the tab", fix: "reload the tab" } })));
  }

  disconnectedCallback() {
    for (const name of ["visibilitychange", "nereus-prefs"]) document.removeEventListener(name, this.onChange);
    this.removeEventListener("nereus-screen-shown", this.onChange);
    clearInterval(this.timer);
    this.sizes?.disconnect();
    this.timer = undefined;
    this.leave();
  }

  shown() {
    return this.isConnected && document.visibilityState === "visible" && !this.closest("[hidden]");
  }

  // Settings' Live updates, kept by the portal on <html>.
  live() {
    return document.documentElement.getAttribute("data-live") !== "off";
  }

  // ---- What is read.

  // Follows the list while the person sees the screen with Live on, and leaves it otherwise; with Live off, reads it once.
  follow() {
    if (!this.frame) return;
    const wanted = this.shown() && this.live();
    if (wanted && !this.left) {
      this.left = new AbortController();
      this.run(this.left.signal);
    } else if (!wanted) {
      this.leave();
      if (this.shown() && !this.caught && !this.reading) this.refresh();
    }
    this.declare();
  }

  leave() {
    this.left?.abort();
    this.left = null;
  }

  async run(signal) {
    while (!signal.aborted) {
      const again = this.caught !== null && Date.now() - this.caught < AGAIN_MS;
      const began = Date.now();
      let wait = 0, caught = false;
      try {
        await follow(this.api, again ? `${FOLLOW}&again=true` : FOLLOW, {
          signal,
          onOpen: (time) => {
            this.opened = Date.now();
            this.timed(time);
            if (Date.now() - this.historyAt > HISTORY_MS) this.history();
          },
          onRead: () => {
            caught = true;
            this.heard();
          },
          onEvent: (event) => {
            this.take(event);
            if (!caught) return;
            this.failures = 0;
            this.heard();
          },
        });
        if (!signal.aborted) {
          this.failures = 0;
          this.heard();
        }
        // A list that ends at once is not asked for again at once.
        if (Date.now() - began < SHORT_MS) wait = SHORT_MS;
      } catch (error) {
        wait = this.failed(error);
      }
      if (wait && !signal.aborted) await new Promise((resolve) => { setTimeout(resolve, wait); signal.addEventListener("abort", resolve, { once: true }); });
    }
    this.left = this.left?.signal === signal ? null : this.left;
  }

  // The list was read whole up to now, whether or not it said anything.
  heard() {
    this.caught = Date.now();
    this.opened ||= this.caught;
    this.problem = null;
    this.declare();
  }

  // How far this machine's clock is from the server's, whose time the events carry: the difference counts past what a header
  // in whole seconds and the way here explain.
  timed(time) {
    const skew = time - Date.now();
    if (Number.isFinite(skew)) this.skew = Math.abs(skew) > SKEW_MS ? skew : 0;
  }

  // What went wrong with a read; how long to wait before the next. A cut that the next read mends is not worth a word. Drawn
  // by the next tick, or by who asked.
  failed(error) {
    this.failures += 1;
    if (error.code === "AccessRequired") this.reset();  // what an ended Access showed is not kept
    if (error.code === "AccessRequired" || error.status === 401 || this.failures > 1 || !this.opened) this.problem = error;
    return error.status === 429 ? FULL_WAIT_MS : RETRY_MS[Math.min(this.failures, RETRY_MS.length) - 1];
  }

  take(event) {
    if (!this.runs.take(event)) return;
    // The run's own record comes apart, a moment after its end.
    if (event?.data?.status === "running") return;
    const due = Math.max(Date.now() + RECORDED_MS, this.soonAt + APART_MS);
    if (due - HISTORY_MS >= this.historyAt) {
      // The read already due may come before this run's record: one more, then. The runs of a replay come within a second.
      if (Date.now() + RECORDED_MS - 1000 > this.historyAt + HISTORY_MS) this.later = due;
      return;
    }
    [this.historyAt, this.soonAt] = [due - HISTORY_MS, due];
  }

  // The history, the layers and the steps, and who the person is, for Mine. What cannot be read keeps what was there.
  async history() {
    this.historyAt = Date.now();
    if (this.later > this.historyAt) [this.historyAt, this.soonAt] = [this.later - HISTORY_MS, this.later];
    this.later = 0;
    const { age } = this;
    const read = async (path) => { try { return await (await answered(await this.api.get(path))).json(); } catch { return null; } };
    const query = (name, wanted = true) => (wanted ? read(`${PRODUCT}/queries/${name}`) : null), history = this.shownTab === "history";
    const [last, layers, steps, failures, checks, me] = await Promise.all([
      query("last-runs"), query("layer-budgets"), query("last-steps"), query("last-failures", history), query("last-check-runs", history), this.me ? null : read("/v1/me"),
    ]);
    if (typeof me?.user === "string") this.me = me.user;
    if (age !== this.age) return;  // asked before the Access ended
    this.past = last?.rows ?? this.past;
    this.layers = layers?.rows ?? this.layers;
    this.steps = steps?.rows ?? this.steps;
    this.failedRuns = failures?.rows ?? this.failedRuns;
    this.checks = checks?.rows ?? this.checks;
    this.settled = true;
    this.historyRead ||= history;
    this.render();
  }

  // The person's refresh, and the one read with Live off.
  async refresh() {
    if (this.reading) return;
    this.reading = true;
    this.declare();
    try {
      const response = await answered(await this.api.get(EVENTS)), { items } = await response.json();
      this.timed(timeOf(response));
      for (const event of items) this.take(event);
      this.failures = 0;
      this.heard();
      await this.history();
    } catch (error) {
      this.failures = 1;  // the person asked, so it is said at once
      this.failed(error);
    }
    this.reading = false;
    this.render();
  }

  // ---- What the person does.

  act(action, run) {
    if (action === "open") this.choose(run);
    if (action === "retry") this.refresh();
    if (action === "past") this.look(run, this.more);
    if (action === "more") this.look("", run);
    if (action === "close") this.$("sheet").close();
    if (action === "layer") {
      this.layer = run;
      this.render();
    }
    if (action === "group") {
      this.group = run;
      kept.keepGroup(run);
      this.look("", "");
    }
    if (action === "count") this.count(run);
    if (action === "mine") {
      this.mine = !this.mine;
      kept.keep(this.mine);
      this.render();
    }
  }

  // The shell's tabs, as declare() names them.
  tab(id) {
    if (!["live", "history"].includes(id) || id === this.shownTab) return;
    this.shownTab = id;
    this.look("", "");
    if (id === "history") this.history();
  }

  // The run, or the lane whose failures, the sheet shows; "" for neither.
  look(run, more) {
    [this.pastRun, this.more] = [run, more];
    this.render();
  }

  // The count whose runs the list shows alone; the same one again gives the whole list back.
  count(state) {
    this.counted = this.counted === state ? "" : state;
    this.render();
    if (this.counted) this.$("list").querySelector(".group .card")?.scrollIntoView({ block: "nearest" });
  }

  choose(run) {
    this.chosen = run;
    this.render();
  }

  back() {
    this.choose("");
  }

  // ---- What is drawn.

  tick() {
    if (!this.frame) return;
    if (Boolean(this.left) !== (this.shown() && this.live())) this.follow();
    if (!this.shown()) return;
    if (this.live() && this.opened && Date.now() - this.historyAt > HISTORY_MS) this.history();
    // With Live off the times stay as they were read, as the line over the list says.
    if (this.live()) this.render();
  }

  skeleton() {
    const rows = '<div class="nk-pane-row"><span class="nk-pane-row-tile"></span><span class="nk-pane-row-name">test-something</span><span class="nk-pane-row-meta">a layer, a machine</span></div>'.repeat(4);
    this.$("list").innerHTML = rows;
    this.$("item").replaceChildren();
    for (const id of ["strip", "history", "sheet-title", "sheet-body"]) this.$(id).replaceChildren();
    this.drawn = {};
    if (this.header) this.header.head.hidden = true;
    this.loading(this.$("frame"), true);
    this.waiting = true;
  }

  draw(node, html) {
    const next = document.createElement("template"), held = this.root.activeElement;
    next.innerHTML = html;
    morph(node, next.content);
    // A node that moved lost the focus it had.
    if (held && held.isConnected && this.root.activeElement !== held) held.focus({ preventScroll: true });
    // A count that went to none is no button any more.
    if (held && !held.isConnected && held.matches(".count")) node.querySelector("button.count, .card")?.focus({ preventScroll: true });
    for (const each of node.querySelectorAll("[data-h]")) each.style.height = `${each.dataset.h}px`;
    for (const each of node.querySelectorAll("[data-b]")) each.style.bottom = `${each.dataset.b}px`;
    for (const each of node.querySelectorAll(".bar > span")) {
      each.style.width = each.dataset.w ? `${each.dataset.w}%` : "";
      each.style.left = each.dataset.l ? `${each.dataset.l}%` : "";
    }
  }

  // The same markup is not drawn again: the History tab has hundreds of bars and is asked for each second.
  drawChanged(id, html) {
    if (this.drawn[id] === html) return;
    this.drawn[id] = html;
    this.draw(this.$(id), html);
  }

  render() {
    if (!this.frame) return;
    const lang = this.language, now = (this.live() || !this.caught ? Date.now() : this.caught) + this.skew;
    const nothing = this.settled && this.caught && !this.runs.held.size && this.past && !this.past.length;
    const empty = this.problem && !this.opened ? (this.problem.code === "AccessRequired" ? "noAccess" : "failed") : nothing ? "noData" : "";
    const ready = this.opened && this.settled, history = this.shownTab === "history";
    this.$("empty").hidden = !empty;
    this.$("frame").hidden = Boolean(empty) || (history && ready);
    this.$("history").hidden = Boolean(empty) || !history || !ready;
    if (this.$("history").hidden && this.$("sheet").open) this.$("sheet").close();
    if (empty) {
      if (!this.waiting) this.skeleton();
      this.$("strip").hidden = true;
      this.draw(this.$("empty"), emptyHtml(empty, lang, this.problem && this.problem.message));
    } else if (ready) {
      this.runs.prune(now);
      const layers = this.layers && layersOf(this.layers, this.past);
      const world = worldOf({ runs: this.runs, now, readTo: this.caught ? this.caught + this.skew : 0, past: this.past, steps: this.steps, layers, mine: this.mine, me: this.me, chosen: this.chosen, state: this.frame.two() ? "" : this.counted });
      this.counted = world.picked;  // none left, or a window with two panes, which has no counts
      if (this.chosen && world.why !== "chosen") this.chosen = "";
      if (this.waiting) {
        this.waiting = false;
        this.$("list").replaceChildren();
        this.loading(this.$("frame"), false);
      }
      this.world = world;
      if (history) {
        this.$("strip").hidden = true;
        this.drawHistory(layers, now);
        this.declare();
        return;
      }
      this.frame.set({ chosen: Boolean(this.chosen) });
      this.draw(this.$("list"), listHtml(world, lang));
      this.draw(this.$("item"), itemHtml(world, lang, { headed: Boolean(this.chosen) }));
      this.head(world.main);
      this.$("strip").hidden = Boolean(layers) && !layers.length;
      this.draw(this.$("strip"), stripHtml(layers, lang));
      const t = wordsOf(lang);
      this.$("list-pane").setAttribute("aria-label", t.list);
      this.$("item-pane").setAttribute("aria-label", t.item);
    }
    this.declare();
  }

  // The History tab: lanes with the bars there is room for, or one list on a phone; and its sheet.
  drawHistory(layers, now) {
    const lang = this.language, room = this.clientWidth, wide = room >= WIDE, pairs = this.group === "check" && room >= PAIRS;
    const slots = Math.max(4, Math.floor(pairs ? (room / 2 - PAIR_SIDES) / PAIR_SLOT : (room - SIDES) / SLOT));
    const world = historyOf({
      past: this.past, checks: this.checks, failures: this.failedRuns, layers: layers ?? [], steps: this.steps, group: wide ? this.group : "layer", layer: this.layer, slots,
      mine: this.mine, me: this.me, now, open: this.pastRun, more: this.more, reading: !this.historyRead,
    });
    this.$("history").dataset.form = wide ? "lanes" : "rows";
    this.drawChanged("history", wide ? lanesHtml(world, lang, { two: pairs }) : rowsHtml(world, lang));
    const sheet = this.$("sheet"), said = sheetOf(world, lang);
    if (!said) {
      if (sheet.open) sheet.close();
      return;
    }
    this.$("sheet-title").textContent = said.title;
    this.$("sheet-close").setAttribute("aria-label", wordsOf(lang).closeSheet);
    this.drawChanged("sheet-body", said.html);
    if (!sheet.open) sheet.showModal();
  }

  // The chosen run in the NDS's item header (#3514): its close gives the main shot back to the screen.
  head(run) {
    const { header } = this, t = wordsOf(this.language);
    header.head.hidden = !this.chosen;
    header.say({ close: t.close, back: t.all });
    if (!this.chosen) return;
    if (!header.tile.firstChild) header.tile.innerHTML = icon("science", 24);
    header.name.textContent = run.check;
    header.tags.className = "nk-state-chip";
    header.tags.dataset.tone = TONES[run.state];
    header.tags.textContent = t.state[run.state];
    header.line.textContent = t.why.chosen;
    if (this.headed !== run.id) header.act({ item: run.id });
    this.headed = run.id;
  }

  // What the shell draws (nereus-heading): the chosen run's name with the way back on a phone, and how old the data is.
  declare() {
    const t = wordsOf(this.language), alone = this.shownTab === "live" && this.chosen && this.world && this.frame && !this.frame.two();
    const failed = this.problem && (this.problem.status === 401 ? "ended" : true);
    const detail = {
      tabs: ["live", "history"].map((id) => ({ id, label: t.tabs[id] })), tab: this.shownTab,
      title: alone && this.world.main ? this.world.main.check : null, back: alone ? t.all : false,
      live: { on: this.live(), every: EVERY, updated: this.caught ?? (this.opened || null), reading: this.reading, ...(failed ? { failed } : {}) },
    };
    // Every event would date the line again: its minute is what a person reads.
    const said = JSON.stringify({ ...detail, live: { ...detail.live, updated: Math.floor((this.caught ?? this.opened) / 10000) } });
    if (said === this.declared) return;
    this.declared = said;
    this.dispatchEvent(new CustomEvent("nereus-heading", { detail, bubbles: true, composed: true }));
  }
}

if (globalThis.customElements && !customElements.get("nereus-checks")) customElements.define("nereus-checks", NereusChecks);
