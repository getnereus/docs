// The invitation's accept screen (#2890, spec 0017 "The PWA, phone and desktop", redone from the mockup of #3372,
// docs/specs/0017-user-onboarding/invitation-accept.html): /invitations/accept#<token>, the link the API's bare page sends
// to. One card per state: before the sign-in, the invitation (the team, its path from the root, the position, who
// invited), read from POST .../accept/preview, open, and "Sign in to accept"; back from the sign-in, the account that
// signed in, the User name proposed when there is no User yet, Accept and "Use another account"; the invitation's
// creator is told to send the link; an expired, used or revoked link gets one line; once accepted, "Open the team".
//
// The token: read from the fragment only in its shape (the browser never sends a fragment, so it stays out of every
// access log), sent only in the body of the preview and the acceptance, never in a URL. It crosses the sign-in's
// redirect in the tab's sessionStorage, taken out on the first read back, and kept at most KEEP_FOR; it is never logged.
// The pure part runs in node (test_accept.mjs); acceptScreen draws the screen. Every text through textContent.

export const PATH = "/invitations/accept";
export const KEY = "nereus.invitation";
// Long enough for a sign-in with Google, short enough that a tab left at the login keeps no link for long.
export const KEEP_FOR = 30 * 60 * 1000;
const TOKEN = /^[A-Za-z0-9_-]{43}$/;
// The API's rule for the name of an invited person's User (cli/src/nereus/user_service.py OWNER_NAME, #3316): the
// keycloak Nereid makes it their username and owner name, so it follows its USERNAME_PATTERN too (3 to 63 characters,
// admin, root, system, nereus and nereus-* reserved).
export const nameRule = /^(?!(?:admin|root|system|nereus)$)(?!nereus-)[a-z][a-z0-9-]{2,62}$/;
const ACCEPT = "/v1/authentication/invitations/accept";

const TEXTS = {
  en: {
    title: "You are invited",
    refusedTitle: "This link cannot be used",
    refused: "It expired, was used or was revoked. Ask whoever invited you for a new one.",
    noLink: "This page opens an invitation link, and this one carries no invitation: open the whole link you were sent.",
    unreachable: "The invitation could not be read: check the connection and open the link again.",
    teamIn: "Team in",
    position: "Position",
    invitedBy: "Invited by",
    signin: "Sign in to accept",
    other: "Use another account",
    nameTaken: "That User name is taken: choose another name.",
    tryAgain: "That did not go through: try again.",
    nameLabel: "Your username",
    nameHint: "3 to 63 lowercase letters, digits and dashes, starting with a letter.",
    nameInvalid: "That username cannot be used: 3 to 63 lowercase letters, digits and dashes, starting with a letter; admin, root, system, nereus and names starting with nereus- are reserved.",
    joinAs: "You join as",
    accept: "Accept",
    accepting: "Accepting…",
    creatorTitle: "You created this invitation",
    creator: "Send the link to the person it is for.",
    done: (team) => `You are in team ${team}`,
    open: "Open the team",
    placeholder: "loading",
  },
  "pt-BR": {
    title: "Você foi convidado",
    refusedTitle: "Este link não pode ser usado",
    refused: "Ele expirou, já foi usado ou foi revogado. Peça um novo a quem convidou você.",
    noLink: "Esta página abre um link de convite, e este não traz convite: abra o link inteiro que você recebeu.",
    unreachable: "Não foi possível ler o convite: confira a conexão e abra o link de novo.",
    teamIn: "Time em",
    position: "Posição",
    invitedBy: "Convidado por",
    signin: "Entrar para aceitar",
    other: "Usar outra conta",
    nameTaken: "Esse nome de User já existe: escolha outro nome.",
    tryAgain: "Não deu certo: tente de novo.",
    nameLabel: "Seu nome de usuário",
    nameHint: "De 3 a 63 letras minúsculas, dígitos e hífens, começando por uma letra.",
    nameInvalid: "Esse nome de usuário não pode ser usado: de 3 a 63 letras minúsculas, dígitos e hífens, começando por uma letra; admin, root, system, nereus e nomes que começam com nereus- são reservados.",
    joinAs: "Você entra como",
    accept: "Aceitar",
    accepting: "Aceitando…",
    creatorTitle: "Você criou este convite",
    creator: "Envie o link para a pessoa convidada.",
    done: (team) => `Você está no time ${team}`,
    open: "Abrir o time",
    placeholder: "carregando",
  },
};

export function textOf(lang) {
  return TEXTS[lang] || TEXTS.en;
}

// The token a fragment carries, only in its shape; null for anything else.
export function tokenOf(hash) {
  const token = typeof hash === "string" ? hash.replace(/^#/, "") : "";
  return TOKEN.test(token) ? token : null;
}

// Keeps the token in the tab for the sign-in's redirect; false when it is not one or the storage is blocked.
export function keep(storage, token, now = Date.now()) {
  if (!TOKEN.test(String(token))) {
    return false;
  }
  try {
    storage.setItem(KEY, JSON.stringify({ token, at: now }));
    return true;
  } catch {
    return false;
  }
}

// The token kept for the sign-in, taken out of the storage at once whatever it holds; null when none, too old or not in
// its shape.
export function take(storage, now = Date.now()) {
  let kept = null;
  try {
    kept = storage.getItem(KEY);
    storage.removeItem(KEY);
  } catch {
    return null;
  }
  try {
    const found = JSON.parse(kept);
    const fresh = found && typeof found.at === "number" && now - found.at >= 0 && now - found.at <= KEEP_FOR;
    return fresh && TOKEN.test(String(found.token)) ? found.token : null;
  } catch {
    return null;
  }
}

// The tab's copy of the token, gone: a sign-in that failed on its way back keeps no link behind.
export function forget(storage) {
  try {
    storage.removeItem(KEY);
  } catch {
    // Blocked: nothing was kept either.
  }
}

// Where the screen stands after the sign-in's return: the link's own address, the token in its fragment (never sent, in
// no log), so a reload finds the invitation again until it is accepted or refused for good.
export function urlOf(token) {
  return TOKEN.test(String(token)) ? `${PATH}#${token}` : PATH;
}

// Whether a refusal is about the account that signed in, which another sign-in can mend: the invitation is not for it
// (403 Refused) or its e-mail is another sign-in's User (409 EmailTaken).
export function wrongAccount(done) {
  return Boolean(done) && !done.ok && ((done.status === 403 && done.code === "Refused") || done.code === "EmailTaken");
}

// A retry the API asks for: its words speak to the CLI ("run the command again"), and the link itself still holds.
const RETRY = /the command again/;

// Whether the link itself cannot be used any more: expired (409 Expired), used (409 Used, but a read that failed half way
// and asks to try again) or not valid, revoked or replaced (404 NotFound). The three get one line (#3372).
export function gone(done) {
  if (!done || done.ok) {
    return false;
  }
  const used = done.status === 409 && (done.code === "Expired" || done.code === "Used") && !RETRY.test(done.message || "");
  return used || (done.status === 404 && done.code === "NotFound");
}

// Whether the API refused the invitation's own creator (409 Refused, invitation_service.CREATOR_REFUSED): the screen tells
// them to send the link to the person it is for (#3372).
export function creatorRefusal(done) {
  return Boolean(done) && !done.ok && done.status === 409 && done.code === "Refused" && typeof done.message === "string"
    && done.message.startsWith("you created this invitation");
}

// The words of a refusal in the portal: the API's own (ADR 0012) also speak to the CLI, so the two that tell the person to
// pass --name or to run a command again get the portal's wording, and a link that is gone the screen's one line; any other
// message stays the API's.
export function messageOf(done, texts) {
  if (done.message === null) {
    return texts.unreachable;
  }
  if (done.code === "NameTaken") {
    return texts.nameTaken;
  }
  if (/--[a-z]/.test(done.message || "") || RETRY.test(done.message || "")) {
    return texts.tryAgain;
  }
  return gone(done) ? texts.refused : done.message;
}

// Whether the login's state comes back to this screen: { invitation: true }, set by acceptScreen's sign-in.
export function invitationState(state) {
  return Boolean(state) && typeof state === "object" && state.invitation === true;
}

function request(url, body, accessToken) {
  const headers = { "Content-Type": "application/json", ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) };
  return { url, init: { method: "POST", headers, body: JSON.stringify(body), cache: "no-store", referrerPolicy: "no-referrer" } };
}

export function previewRequest(token, accessToken) {
  return request(`${ACCEPT}/preview`, { token }, accessToken);
}

export function acceptRequest(token, name, accessToken) {
  return request(ACCEPT, { token, ...(name ? { name } : {}) }, accessToken);
}

// The card's rows, [label, value]: the position and who invited, when the preview gives them.
export function rowsOf(preview, texts) {
  return [
    ...(preview.position ? [[texts.position, String(preview.position)]] : []),
    ...(preview.invitedBy ? [[texts.invitedBy, String(preview.invitedBy)]] : []),
  ];
}

// The card's path line: the names of the team's owners from the root, the preview's owners or the acceptance's path.
export function pathOf(nodes) {
  return Array.isArray(nodes) ? nodes.filter((node) => node && node.name).map((node) => String(node.name)) : [];
}

// The account that signed in, from the login's profile (oidc-client-ts's user.profile): its name, else its username or
// e-mail, and its e-mail.
export function accountOf(user) {
  const profile = (user && user.profile) || {};
  const text = (value) => (typeof value === "string" ? value.trim() : "");
  const mail = text(profile.email);
  return { name: text(profile.name) || text(profile.preferred_username) || mail, mail };
}

// The avatar's letters: the first of the first two words of a name.
export function initialsOf(name) {
  return String(name || "").trim().split(/\s+/).filter(Boolean).slice(0, 2).map((word) => word[0]).join("").toUpperCase();
}

// Where "Open the team" leads after the acceptance: the Teams screen with the team opened (teams.js's route,
// #/teams/open/<team>, #3293); the Organization of the path and its last Project are made the context (context.js's choose).
// The portal's home when the answer names no Organization or no team.
export function openOf(answer) {
  const path = answer && Array.isArray(answer.path) ? answer.path.filter((node) => node && node.id) : [];
  const org = path.find((node) => node.kind === "Organization");
  const team = answer && answer.team && answer.team.id;
  if (!org || !team) {
    return { where: "/", org: null, project: null };
  }
  const project = path.filter((node) => node.kind === "Project").pop();
  return {
    where: `/#/teams/open/${encodeURIComponent(team)}`,
    org: String(org.id),
    project: project ? String(project.id) : null,
  };
}

// An answer of the API: { ok, body } or { ok: false, code, message }, the message the API's own (ADR 0012), else a line
// that says the invitation could not be read.
export async function outcome(response, texts) {
  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  if (response.ok && body) {
    return { ok: true, body };
  }
  const error = (body && body.error) || {};
  return { ok: false, status: response.status, code: error.code || "", message: typeof error.message === "string" && error.message ? error.message : texts.unreachable };
}


// Draws the screen in its section of index.html and answers { redraw(lang) }, for a change of language. user: the
// signed-in user (oidc-client-ts) or null; token: the invitation's; signin(token, other): keeps it and leaves for the
// login, other asking for another account; go(where, org, project): leaves for the team once accepted (openOf), making
// the Project the active context; ready(view): the view, as soon as it shows, for a change of language while the card
// loads.
export async function acceptScreen({ doc, section, lang, fetcher, user, token, signin, go, ready }) {
  let texts = textOf(lang);
  const part = (id) => doc.getElementById(id);
  const title = part("accept-title");
  const say = part("accept-say");
  const card = part("accept-card");
  const facts = part("accept-facts");
  const refused = part("accept-refused");
  const who = part("accept-who");
  const form = part("accept-form");
  const field = part("accept-name-field");
  const name = part("accept-name");
  const hint = part("accept-name-hint");
  const acceptButton = part("accept-go");
  const signinButton = part("accept-signin");
  const openButton = part("accept-open");
  const otherButton = part("accept-other");
  const accessToken = user && !user.expired ? user.access_token : null;
  const account = accountOf(user);
  // What the screen shows, kept apart from its words so a change of language draws it again. mode: loading, signin (the
  // card before the sign-in), join (signed in: the account, the name when there is no User, Accept), creator, refused or
  // done. Then the card (the preview, null while it loads), the acceptance's answer, the refusal as a function of the
  // texts (null when none), whether the name was refused on the screen, whether a refusal offers another account and
  // whether the acceptance is on its way.
  const state = { mode: "loading", card: null, answer: null, refusal: null, bad: false, other: false, busy: false };
  const wording = (done) => (t) => messageOf(done, t);
  // A link spent or refused for good leaves the address bar and the history at once: the screen's own address stays,
  // and the token stays in memory (and in the tab, kept by signin) for "Use another account".
  const dropLink = () => {
    try {
      doc.defaultView.history.replaceState(null, "", PATH);
    } catch {
      // No history to rewrite (a document with no window): nothing holds the link either.
    }
  };
  const teamName = () => {
    const accepted = state.answer && state.answer.team && state.answer.team.name;
    return String(accepted || (state.card && state.card.team) || "");
  };

  // "Team in" and the path from the root: the last name in bold before the acceptance, the whole line plain after it.
  const pathLine = (nodes, plain) => {
    const names = pathOf(nodes);
    const pieces = [doc.createTextNode(`${texts.teamIn} `)];
    names.forEach((one, at) => {
      if (at > 0) {
        pieces.push(doc.createTextNode(" / "));
      }
      const piece = doc.createElement(at === names.length - 1 && !plain ? "b" : "span");
      piece.textContent = one;
      pieces.push(piece);
    });
    part("accept-path").replaceChildren(...pieces);
  };
  const paintCard = () => {
    const done = state.mode === "done";
    const loading = { team: texts.placeholder, position: texts.placeholder, invitedBy: texts.placeholder, owners: [{ name: texts.placeholder }, { name: texts.placeholder }] };
    const shown = state.card || loading;
    card.toggleAttribute("data-done", done);
    part("accept-team").textContent = state.card ? teamName() : texts.placeholder;
    pathLine(done && state.answer && Array.isArray(state.answer.path) ? state.answer.path : shown.owners, done);
    facts.replaceChildren(...rowsOf(shown, texts).flatMap(([label, value]) => {
      const term = doc.createElement("dt");
      const detail = doc.createElement("dd");
      term.textContent = label;
      detail.textContent = value;
      return [term, detail];
    }));
    facts.hidden = done || state.mode === "creator" || facts.childElementCount === 0;
  };
  // Who signed in: the name and the e-mail of the login, or "You join as <User>" when a User already holds it.
  const paintWho = () => {
    const line = part("accept-who-name");
    const mail = part("accept-who-mail");
    part("accept-avatar").textContent = initialsOf(account.name);
    mail.textContent = account.mail;
    mail.hidden = !account.mail;
    if (state.mode === "join" && state.card && state.card.user) {
      const bold = doc.createElement("b");
      bold.textContent = String(state.card.user);
      line.replaceChildren(doc.createTextNode(`${texts.joinAs} `), bold);
    } else {
      line.textContent = account.name;
    }
  };
  const paint = () => {
    const mode = state.mode;
    const titles = { creator: texts.creatorTitle, refused: texts.refusedTitle, done: texts.done(teamName()) };
    title.textContent = titles[mode] || texts.title;
    say.textContent = texts.creator;
    say.hidden = mode !== "creator";
    card.hidden = mode === "refused" || (mode === "creator" && !state.card);
    paintCard();
    const withAccount = mode === "join" || mode === "creator";
    who.hidden = !withAccount || !(account.name || (mode === "join" && state.card && state.card.user));
    paintWho();
    form.hidden = mode !== "join";
    field.hidden = mode !== "join" || Boolean(state.card && state.card.user);
    part("accept-name-label").textContent = texts.nameLabel;
    field.toggleAttribute("data-invalid", state.bad);
    hint.className = state.bad ? "nk-field-error" : "nk-field-help";
    hint.textContent = state.bad ? texts.nameInvalid : texts.nameHint;
    if (state.bad) {
      name.setAttribute("aria-invalid", "true");
      hint.setAttribute("role", "alert");
    } else {
      name.removeAttribute("aria-invalid");
      hint.removeAttribute("role");
    }
    acceptButton.textContent = state.busy ? texts.accepting : texts.accept;
    acceptButton.disabled = state.busy;
    signinButton.textContent = texts.signin;
    signinButton.hidden = mode !== "signin";
    openButton.textContent = texts.open;
    openButton.hidden = mode !== "done";
    otherButton.textContent = texts.other;
    otherButton.hidden = !(withAccount || (mode === "refused" && state.other));
    refused.textContent = state.refusal ? state.refusal(texts) : "";
    refused.hidden = !state.refusal;
  };
  const show = (mode, changes = {}) => {
    Object.assign(state, { mode, ...changes });
    paint();
  };
  // A screen that is a refusal: no card, no form; another account offered only when the refusal is about the account.
  const refuse = (words, other = false) => show("refused", { refusal: words, other, busy: false });
  // The invitation's creator: the card read again from the open preview when the signed-in one refused it.
  const creator = async () => {
    if (!state.card) {
      const asked = previewRequest(token, null);
      try {
        const open = await outcome(await fetcher(asked.url, asked.init), texts);
        state.card = open.ok ? open.body : null;
      } catch {
        state.card = null;
      }
    }
    show("creator", { refusal: null, busy: false });
  };
  // A refusal of the preview or of the acceptance that ends the screen: the creator, the wrong account or any other.
  const refusedBy = (done) => {
    const other = Boolean(accessToken) && wrongAccount(done);
    if (creatorRefusal(done) || other || gone(done)) {
      dropLink();
    }
    if (creatorRefusal(done)) {
      return creator();
    }
    return refuse(wording(done), other);
  };
  const view = {
    redraw(next) {
      texts = textOf(next);
      paint();
    },
  };
  section.hidden = false;
  paint();
  if (ready) {
    ready(view);
  }
  signinButton.addEventListener("click", () => signin(token, false));
  otherButton.addEventListener("click", () => signin(token, true));
  openButton.addEventListener("click", () => {
    const target = openOf(state.answer);
    go(target.where, target.org, target.project);
  });
  if (!token) {
    refuse((t) => t.noLink);
    return view;
  }

  // The card at its final size at once, its words a placeholder until the preview answers (the kit's data-loading).
  card.setAttribute("data-loading", "");
  const asked = previewRequest(token, accessToken);
  let found;
  try {
    found = await outcome(await fetcher(asked.url, asked.init), texts);
  } catch {
    found = { ok: false, message: null };
  }
  if (!found.ok) {
    // The creator's card is read again from the open preview: its skeleton stays until that answers.
    await refusedBy(found);
    card.removeAttribute("data-loading");
    return view;
  }
  card.removeAttribute("data-loading");
  state.card = found.body;
  if (!accessToken) {
    show("signin");
    return view;
  }
  name.value = found.body.proposedName || "";
  show("join");
  name.addEventListener("input", () => {
    if (state.bad && nameRule.test(name.value.trim())) {
      show("join", { bad: false });
    }
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const wanted = found.body.user ? null : name.value.trim();
    if (wanted !== null && !nameRule.test(wanted)) {
      show("join", { bad: true, refusal: null });
      name.focus();
      return;
    }
    show("join", { bad: false, refusal: null, busy: true });
    const sent = acceptRequest(token, wanted, user.access_token);
    let done;
    try {
      done = await outcome(await fetcher(sent.url, sent.init), texts);
    } catch {
      done = { ok: false, message: null };
    }
    if (done.ok) {
      dropLink();
      show("done", { answer: done.body, busy: false });
      openButton.focus();
      return;
    }
    // The link gone, the creator or the wrong account end the screen; a name taken or a retry keep the form.
    if (creatorRefusal(done) || wrongAccount(done) || gone(done)) {
      await refusedBy(done);
      return;
    }
    show("join", { refusal: wording(done), busy: false });
  });
  return view;
}
