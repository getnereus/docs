// The projector's QR code (#1715): on the projector's view of the follow page (?projector), a card with the QR code of the
// follow link (<origin>/p/<code>, the phone's view, never ?projector) and the short code in large type, for the room to
// scan or type. It shows on the title slide (step 0), at the turn to the questions and while the speaker asks for it from
// the drive screen (#1859), and steps aside on every other slide; a phone's view never has it. The QR code is drawn here by the vendored qrcode-generator 2.0.4 (the same file the
// speaker's Share sheet uses, controllers/leagore/ui), no network.
//
// Kept apart from follow.js: it learns the step from the `nereus-goto` events follow.js sends the engine, and the turn to
// the questions and the speaker's ask from the `asking` and `qr-asked` classes follow.js puts on <body>. Under the portal's CSP: the image is a data: URL (img-src
// 'self' data:), the words go through textContent and the look changes by the `hidden` attribute and the `sharing` class
// on <body> (which moves the slide's column aside, follow.css) only.
//
// A reference's QR code on demand (#1875): while follow.js has the `ref-asked` class and the address in `data-ref` on <body>
// (the speaker shows a source to the room), the same card holds that source's QR code and its address instead of the follow
// link and the short code, on any slide, and goes back to the follow card when the speaker takes it down.
import qrcode from "./vendor/qrcode-generator-2.0.4.js";

const CODE = /^\/p\/([23456789ABCDEFGHJKMNPQRSTUVWXYZ]{4})$/;
const TEXT = {
  en: { follow: "Follow on your phone", label: "The QR code of this presentation's follow page", source: "Read the source", sourceLabel: "The QR code of the source" },
  pt: { follow: "Acompanhe pelo celular", label: "O QR code da página para acompanhar esta apresentação", source: "Leia a fonte", sourceLabel: "O QR code da fonte" },
};

const wordsOf = (language) => TEXT[String(language || "en").toLowerCase().startsWith("pt") ? "pt" : "en"];

// A QR code as an SVG data URL: one path of dark modules on white, with the four-module quiet zone scanners need (as
// drive.js draws the Share sheet's).
export function qrImage(url) {
  const code = qrcode(0, "M");
  code.addData(url);
  code.make();
  const count = code.getModuleCount();
  const size = count + 8;
  let path = "";
  for (let row = 0; row < count; row += 1) {
    for (let col = 0; col < count; col += 1) {
      if (code.isDark(row, col)) {
        path += `M${col + 4} ${row + 4}h1v1h-1z`;
      }
    }
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" shape-rendering="crispEdges">`
    + `<rect width="${size}" height="${size}" fill="#fff"/><path d="${path}" fill="#000"/></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

// Whether the card is on the wall: the title slide (before the first step), the questions' turn, the speaker's ask, or a
// reference the speaker shows (#1875).
export const shown = (step, asking, asked, reference = false) => step === 0 || asking || asked || reference;

// The card on the projector's view: drawn once, then shown or hidden on each step and on each turn to the questions.
export function share(env) {
  const { document, location } = env;
  const card = document.getElementById("share");
  const code = (CODE.exec(String(location.pathname)) || [])[1];
  if (!card || !code || !new URLSearchParams(location.search).has("projector")) {
    return false;
  }
  const words = wordsOf(env.language);
  const link = `${location.origin}/p/${code}`;
  // The word cloud's layer (#2790) invites at its bottom with the same follow link, drawn once: shown by follow.js's `cloud-asked`.
  const invite = document.getElementById("cloud-qr");
  if (invite) {
    invite.src = qrImage(link);
    invite.alt = words.label;
    document.getElementById("cloud-link").textContent = `${words.follow}: ${link}`;
  }
  const image = document.getElementById("share-qr");
  image.src = qrImage(link);
  image.alt = words.label;
  const text = document.getElementById("share-text");
  const label = document.getElementById("share-code");
  const follow = image.src;
  let step = null;
  let drawn;
  // The card's content: the follow link and its short code, or the reference the speaker shows (its address in place of the code).
  const draw = (reference) => {
    if (drawn === reference) {
      return;
    }
    drawn = reference;
    card.classList.toggle("ref", reference !== null);
    image.src = reference === null ? follow : qrImage(reference);
    image.alt = reference === null ? words.label : words.sourceLabel;
    text.textContent = reference === null ? words.follow : words.source;
    label.textContent = reference === null ? code : reference;
  };
  const update = () => {
    const { classList, dataset } = document.body;
    const reference = classList.contains("ref-asked") && typeof dataset.ref === "string" && dataset.ref !== "" ? dataset.ref : null;
    draw(reference);
    const on = shown(step, classList.contains("asking"), classList.contains("qr-asked"), reference !== null);
    card.hidden = !on;
    // Only on a change: the observer below hears every write of <body>'s class.
    if (classList.contains("sharing") !== on) {
      classList.toggle("sharing", on);
    }
  };
  document.addEventListener("nereus-goto", (event) => {
    step = event.detail && Number.isInteger(event.detail.step) ? event.detail.step : null;
    update();
  });
  new env.MutationObserver(update).observe(document.body, { attributes: true, attributeFilter: ["class", "data-ref"] });
  update();
  return true;
}

if (typeof document !== "undefined" && document.body && document.body.id === "follow") {
  share({ document, location, language: navigator.language, MutationObserver });
}
