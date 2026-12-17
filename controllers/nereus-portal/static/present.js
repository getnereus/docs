// The speaker's deck (#1761, ADR 0028): /present.html, framed by the Sessions tab (the presentations reef's drive screen,
// leagore/ui/drive.js) from this same origin, the one page of the portal another may frame (portal.FRAMED). It holds no
// token and asks the API for nothing: the tab reads the Session's page with the speaker's notes and hands it here.
//
// The exchange, by postMessage between this origin's two windows only (any other origin or window is ignored):
//   here → tab   {type: "nereus-present-hello"}            the page is ready for its deck
//   tab → here   {type: "nereus-present-deck", page, step}  the page, put in this one in the engine's drive mode (every
//                                                           control kept), and the Session's step, reached at once
//   here → tab   {type: "nereus-present-step", step}       each move of the engine (its `nereus-step`): the tab posts it
//   tab → here   {type: "nereus-present-goto", step}       the step the API confirmed, when the screen must go back to it
//   tab → here   {type: "nereus-present-clock", text, over, short, pace} the talk's time, for the engine's bottom bar (`nereus-clock`)
//   tab → here   {type: "nereus-present-ending", show, label} End in the engine's bottom bar, in full screen on the last
//                                                           step (#1712, `nereus-ending`)
//   here → tab   {type: "nereus-present-end"}              the speaker pressed that End (the engine's `nereus-end`)
//   tab → here   {type: "nereus-present-turn", show, label, part} the room's turn in the engine's bottom bar, in full
//                                                           screen (#1882, `nereus-turn`): part "poll" on a poll slide not
//                                                           yet opened or open now (to close it, #1917), "rating" on the
//                                                           last step until the rating opens
//   here → tab   {type: "nereus-present-turned", part}     the speaker pressed it, or its key O (`nereus-turn-press`)
//   tab → here   {type: "nereus-present-poll", poll, left, over, language} a poll the speaker opened (#1722), drawn on
//                                                           its slide as the projector draws it; `over` counts the time
//                                                           past its seconds (#1917), the speaker's alone
//   tab → here   {type: "nereus-present-pace", show, slow, fast, text, label} the thermometer's gauge in the engine's
//                                                           bottom bar, next to the clock, in full screen while it is on
//                                                           (#1922, `nereus-pace`): text short, label its sentence
//   here → tab   {type: "nereus-present-share", url, on} the speaker pressed Show to the room (or Hide from it) under a
//                                                           reference's QR code (#1875, `nereus-share`), or the engine
//                                                           dropped it as the slide left the screen: on false
//   tab → here   {type: "nereus-present-shared", url}      the reference the room sees now, or null (`nereus-shared`)
// Every dependency is passed in, so the tests run it in node (controllers/nereus-portal/test_present.mjs).

import { adopt, drawPoll, pollOf, wordsOf } from "./follow.js";

export const HELLO = "nereus-present-hello";
export const DECK = "nereus-present-deck";
export const STEP = "nereus-present-step";
export const GOTO = "nereus-present-goto";
export const CLOCK = "nereus-present-clock";
export const ENDING = "nereus-present-ending";
export const END = "nereus-present-end";
// The room's turn in full screen (#1882): the host offers it ({show, label, part}: "poll" or "rating"), a press tells it.
export const TURN = "nereus-present-turn";
export const TURNED = "nereus-present-turned";
// A poll on the speaker's stage (#1722): {poll, left, language}, drawn as the projector draws it.
export const POLL = "nereus-present-poll";
// The thermometer's gauge in full screen (#1922): {show, slow, fast, text, label}, in the host's language.
export const PACE = "nereus-present-pace";
// A reference's QR code shown to the room (#1875): the engine asks ({url, on}), the tab answers what the room sees ({url}).
export const SHARE = "nereus-present-share";
export const SHARED = "nereus-present-shared";

const whole = (value) => Number.isInteger(value) && value >= 0;

export function run(env) {
  const { window, document } = env;
  const origin = window.location.origin;
  const host = window.parent;
  const tell = (message) => host.postMessage(message, origin);
  let mounted = false;
  let ready = false;
  let last = null;
  // The talk's time that came before the engine was ready: the tab sends it once on the hello and then each second only
  // while the talk runs, so a Session opened again before its next move would show no clock (2026-11-17).
  let time = null;
  // The same for End: the last word of the tab, given to the engine once it is ready.
  let ending = null;
  let turn = null;
  let polled = null;
  let gauged = null;
  const gauge = (data) => {
    const show = Boolean(data.show) && whole(data.slow) && whole(data.fast);
    document.dispatchEvent(new env.CustomEvent("nereus-pace", { detail: { show, slow: whole(data.slow) ? data.slow : 0, fast: whole(data.fast) ? data.fast : 0, text: String(data.text ?? ""), label: String(data.label ?? "") } }));
  };
  const turning = (data) => {
    const part = data.part === "poll" || data.part === "rating" ? data.part : "";
    document.dispatchEvent(new env.CustomEvent("nereus-turn", { detail: { show: Boolean(data.show) && part !== "", label: String(data.label ?? ""), part } }));
  };
  const drawn = (data) => {
    const poll = pollOf({ poll: data.poll });
    if (poll && Number.isFinite(data.left)) {
      drawPoll(document, poll, data.left, wordsOf(data.language), data.over === true);
    }
  };
  const offer = (data) => {
    document.dispatchEvent(new env.CustomEvent("nereus-ending", { detail: { show: Boolean(data.show), label: String(data.label ?? "") } }));
  };
  // The pace's mark (#1712): its text and behind, ahead or even; null for anything else.
  const mark = (pace) => (pace && typeof pace.text === "string" && ["behind", "ahead", "even"].includes(pace.kind) ? { text: pace.text, kind: pace.kind } : null);
  const clock = (data) => {
    document.dispatchEvent(new env.CustomEvent("nereus-clock", { detail: { text: String(data.text ?? ""), over: Boolean(data.over), short: String(data.short ?? ""), pace: mark(data.pace) } }));
  };
  const go = (step) => {
    last = step;
    document.dispatchEvent(new env.CustomEvent("nereus-goto", { detail: { step } }));
  };

  window.addEventListener("message", (event) => {
    const data = event.data;
    if (event.origin !== origin || event.source !== host || !data || typeof data !== "object") {
      return;
    }
    if (data.type === DECK && !mounted && typeof data.page === "string") {
      mounted = true;
      adopt(env, data.page, "drive").then((result) => {
        if (result !== "ok") {
          document.getElementById("status").textContent = "The deck engine did not load.";
          return;
        }
        // The engine reports its first step when it starts: only the moves after the Session's step are the speaker's.
        go(whole(data.step) ? data.step : 0);
        ready = true;
        if (time !== null) {
          clock(time);
        }
        if (ending !== null) {
          offer(ending);
        }
        if (turn !== null) {
          turning(turn);
        }
        if (polled !== null) {
          drawn(polled);
        }
        if (gauged !== null) {
          gauge(gauged);
        }
      });
    } else if (data.type === GOTO && ready && whole(data.step)) {
      go(data.step);
    } else if (data.type === CLOCK) {
      time = data;
      if (ready) {
        clock(data);
      }
    } else if (data.type === ENDING) {
      ending = data;
      if (ready) {
        offer(data);
      }
    } else if (data.type === TURN) {
      turn = data;
      if (ready) {
        turning(data);
      }
    } else if (data.type === POLL) {
      polled = data;
      if (ready) {
        drawn(data);
      }
    } else if (data.type === SHARED && ready) {
      document.dispatchEvent(new env.CustomEvent("nereus-shared", { detail: { url: typeof data.url === "string" ? data.url : null } }));
    } else if (data.type === PACE) {
      gauged = data;
      if (ready) {
        gauge(data);
      }
    }
  });

  document.addEventListener("nereus-end", () => {
    if (ready) {
      tell({ type: END });
    }
  });

  document.addEventListener("nereus-turn-press", (event) => {
    const part = event.detail && event.detail.part;
    if (ready && (part === "poll" || part === "rating")) {
      tell({ type: TURNED, part });
    }
  });

  document.addEventListener("nereus-share", (event) => {
    const detail = event.detail;
    if (ready && detail && typeof detail.url === "string" && typeof detail.on === "boolean") {
      tell({ type: SHARE, url: detail.url, on: detail.on });
    }
  });

  document.addEventListener("nereus-step", (event) => {
    const step = event.detail && event.detail.step;
    if (!ready || !whole(step) || step === last) {
      return;
    }
    last = step;
    tell({ type: STEP, step });
  });

  tell({ type: HELLO });
}

// In a page framed by the tab, run at once; in node (tests) there is no document to run on.
if (typeof document !== "undefined" && document.body && document.body.id === "present" && window.parent !== window) {
  run({ window, document, DOMParser, CustomEvent });
}
