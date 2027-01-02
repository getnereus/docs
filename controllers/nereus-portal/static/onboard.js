// The home with no Organization and the create-an-Organization flow (#2891, spec 0017 "No Organization yet" and "The
// PWA, phone and desktop"). GET /v1/me answers organizations: [] for a User in no team: the home is then an empty state
// with the next step the person's bindings allow, asked as the CLI asks it (nereus login's no_organization): POST
// /v1/authorization/can-i create tenancy/organizations at the instance. Allowed: "Create an Organization". Not allowed,
// or no answer (fail closed): ask for an invitation, the User name to pass on (never the e-mail). organizations missing
// (the API could not read the tree) is not "none": the home stays as it is.
//
// The flow: the Organization's name, the first Project's name (its team takes the same name), both in one call (POST
// /v1/tenancy/organizations with firstProject, as `nereus org create <name> --project <p>` sends it); then invitations
// into the Project's team (POST /v1/authentication/invitations, as `nereus invitation create` sends it, the CLI's
// defaults), each link /invitations/accept#<token>, the token in the fragment only (#2890's accept screen): shared with
// the Web Share API on a phone (copied when there is none), copied with its QR code on a desktop. On a phone each part
// is a step; from 1280 px (.nk-desk) the three parts stand side by side in one form.
//
// The pure part runs in node (test_onboard.mjs); onboardScreen draws the section. Every text through textContent.

export const CAN_I = "/v1/authorization/can-i";
export const ORGANIZATIONS = "/v1/tenancy/organizations";
export const INVITATIONS = "/v1/authentication/invitations";
// The portal's accept screen (accept.js PATH): the link's token goes after "#", never in a query.
export const ACCEPT_PAGE = "/invitations/accept";
// A node's NAME, as the CLI checks it before the call (tenancy_service NAME).
export const nameRule = /^[a-z][a-z0-9-]{0,62}$/;
const TOKEN = /^[A-Za-z0-9_-]{43}$/;
// How long the home waits for can-i before it says the right could not be checked.
export const CHECK_FOR = 10_000;
// How long the create and an invitation wait for the API before they say to try again (a hung fetch frees the form).
export const ACT_FOR = 20_000;

const TEXTS = {
  en: {
    emptyTitle: "No Organization yet",
    createLead: "Create one with its first Project, then invite your teammates.",
    create: "Create an Organization",
    askLead: "Pass your User name to an administrator, who adds you to a team.",
    unchecked: "Whether you may create an Organization could not be checked.",
    retry: "Try again",
    checking: "Checking…",
    userLabel: "Your User name",
    copy: "Copy",
    copied: "Copied",
    share: "Share",
    account: "Your account",
    name: "Name",
    user: "User",
    signout: "Sign out",
    steps: { organization: "Organization", project: "First Project", invite: "Invite teammates" },
    organizationLabel: "Organization name",
    projectLabel: "Project name",
    nameHint: "Lowercase letters, digits and '-', starting with a letter.",
    teamHint: "Its team takes the same name, and you join it as its lead.",
    nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.",
    inviteLead: (team) => `Each link lets one person join team ${team}, once, until it expires.`,
    inviteFirst: "Create the Organization first.",
    invite: "Create an invitation link",
    inviteHeld: "Waiting for approval: the link lets no one in until its request is approved. Keep it, it is shown only now.",
    inviteStuck: "The invitation waits for an approval, and its request was not written, so nobody can approve it: revoke it in Teams and invite again.",
    inviteUnknown: "It is not known whether its approval was asked for: the link may let no one in. Ask an administrator to look for the request; with none, revoke it in Teams and invite again.",
    inviteMaybe: (why) => `${why} The invitation may have been created: press again, and it is looked for first.`,
    inviteUnread: "The invitations could not be read, so no other was made: try again in a moment.",
    inviteLost: "The invitation was created, but its link was lost: revoke it in Teams. Press again for another.",
    inviteSeveral: "The invitation may have been created: resend it in Teams to get its link. Press again for another.",
    createMaybe: (why, name) => `${why} ${name} may have been created, so its names stay: press Create again, and what was made is kept. If this goes on, try later or ask an administrator.`.trim(),
    createTheirs: (name) => `${name} may be yours already, from the try before: ask an administrator before you choose another name.`,
    inviting: "Creating…",
    qr: "QR code of the invitation link",
    ready: (organization, project) => `${organization} and its Project ${project} are ready.`,
    next: "Next",
    back: "Back",
    cancel: "Cancel",
    submit: "Create",
    creating: "Creating…",
    done: "Done",
    skip: "Skip",
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
  },
  "pt-BR": {
    emptyTitle: "Nenhuma Organização ainda",
    createLead: "Crie uma com o seu primeiro Projeto e depois convide o seu time.",
    create: "Criar uma Organização",
    askLead: "Passe o seu nome de User a um administrador, que adiciona você a um time.",
    unchecked: "Não foi possível verificar se você pode criar uma Organização.",
    retry: "Tentar de novo",
    checking: "Verificando…",
    userLabel: "Seu nome de User",
    copy: "Copiar",
    copied: "Copiado",
    share: "Compartilhar",
    account: "Sua conta",
    name: "Nome",
    user: "User",
    signout: "Sair",
    steps: { organization: "Organização", project: "Primeiro Projeto", invite: "Convidar o time" },
    organizationLabel: "Nome da Organização",
    projectLabel: "Nome do Projeto",
    nameHint: "Letras minúsculas, dígitos e '-', começando por uma letra.",
    teamHint: "O time dele leva o mesmo nome, e você entra nele como líder.",
    nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começando por uma letra, até 63.",
    inviteLead: (team) => `Cada link deixa uma pessoa entrar no time ${team}, uma vez, até expirar.`,
    inviteFirst: "Crie a Organização primeiro.",
    invite: "Criar um link de convite",
    inviteHeld: "Esperando aprovação: o link não deixa ninguém entrar até o pedido ser aprovado. Guarde-o, ele aparece só agora.",
    inviteStuck: "O convite espera uma aprovação, e o pedido não foi gravado, então ninguém pode aprová-lo: revogue-o em Times e convide de novo.",
    inviteUnknown: "Não se sabe se a aprovação foi pedida: o link pode não deixar ninguém entrar. Peça a quem administra que procure o pedido; se não houver, revogue-o em Times e convide de novo.",
    inviteMaybe: (why) => `${why} O convite pode ter sido criado: aperte de novo, e ele é procurado antes.`,
    inviteUnread: "Não foi possível ler os convites, então nenhum outro foi criado: tente de novo daqui a pouco.",
    inviteLost: "O convite foi criado, mas o link se perdeu: revogue-o em Times. Aperte de novo para criar outro.",
    inviteSeveral: "O convite pode ter sido criado: reenvie-o em Times para ter o link. Aperte de novo para criar outro.",
    createMaybe: (why, name) => `${why} ${name} pode ter sido criada, então os nomes ficam: aperte Criar de novo, e o que já foi feito é mantido. Se continuar, tente mais tarde ou fale com quem administra.`.trim(),
    createTheirs: (name) => `${name} pode já ser sua, da tentativa anterior: fale com quem administra antes de escolher outro nome.`,
    inviting: "Criando…",
    qr: "QR code do link de convite",
    ready: (organization, project) => `${organization} e o seu Projeto ${project} estão prontos.`,
    next: "Avançar",
    back: "Voltar",
    cancel: "Cancelar",
    submit: "Criar",
    creating: "Criando…",
    done: "Concluir",
    skip: "Pular",
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
  },
};

export function textOf(lang) {
  return TEXTS[lang] || TEXTS.en;
}

// Whether the home is the empty state: /v1/me listed the person's Organizations and there are none. A missing field (the
// API could not read the tree, or the token has no User) is not "none".
export function noOrganization(me) {
  return Boolean(me) && Array.isArray(me.organizations) && me.organizations.length === 0;
}

function request(url, body, accessToken) {
  const headers = { "Content-Type": "application/json", ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) };
  return { url, init: { method: "POST", headers, body: JSON.stringify(body), cache: "no-store" } };
}

// can-i's question, the CLI's: create tenancy/organizations, at the instance (no owner).
export function canIRequest(accessToken) {
  return request(CAN_I, { verb: "create", reef: "tenancy", kinds: "organizations" }, accessToken);
}

// The next step from can-i's outcome: "create" only on allowed: true; "ask" on allowed: false; "unchecked" for a
// refusal, a failure or an answer with no allowed (fail closed: the same ask, saying the right was not checked).
export function nextStep(found) {
  if (!found || !found.ok || typeof found.body.allowed !== "boolean") {
    return "unchecked";
  }
  return found.body.allowed ? "create" : "ask";
}

// The Organization with its first Project, in one call: the body `nereus org create <name> --project <p>` sends.
export function createRequest(organization, project, accessToken) {
  return request(ORGANIZATIONS, { name: organization, spec: {}, firstProject: { name: project, spec: {} } }, accessToken);
}

// The id of the first Project's team, from the onboarding's steps: the first team written after the Project's node.
export function teamOf(answer, project) {
  const steps = answer && Array.isArray(answer.steps) ? answer.steps : [];
  const at = steps.findIndex((step) => step && step.what === "node" && step.name === project && step.plural !== "organizations");
  const team = at < 0 ? null : steps.slice(at + 1).find((step) => step && step.what === "team");
  return team && typeof team.id === "string" && team.id ? { id: team.id, name: String(team.name || project) } : null;
}

// An invitation into the team: the body `nereus invitation create --team <t>` sends, no position, the API's default expiry.
export function inviteRequest(team, accessToken) {
  return request(INVITATIONS, { spec: { team } }, accessToken);
}

// The link of an invitation: the portal's accept screen, the token in the fragment only (never in a query, never sent).
// null for a token not in its shape.
export function linkOf(base, token) {
  if (!TOKEN.test(String(token))) {
    return null;
  }
  return `${String(base).replace(/\/+$/, "")}${ACCEPT_PAGE}#${token}`;
}

// Shares a link with the Web Share API, or copies it when there is none or the share fails: "shared", "copied",
// "cancelled" (the person closed the share sheet) or "failed".
export async function shareOrCopy(nav, link, title) {
  if (nav && typeof nav.share === "function") {
    try {
      await nav.share({ title, url: link });
      return "shared";
    } catch (error) {
      if (error && error.name === "AbortError") {
        return "cancelled";
      }
    }
  }
  return copy(nav, link);
}

export async function copy(nav, text) {
  try {
    if (!nav || !nav.clipboard || typeof nav.clipboard.writeText !== "function") {
      return "failed";
    }
    await nav.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}

// An answer of the API: { ok, body } or { ok: false, status, code, message }, the message the API's own (ADR 0012), else
// null (the screen says the API could not be reached).
export async function outcome(response) {
  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  if (response.ok && body && typeof body === "object") {
    return { ok: true, body };
  }
  const error = (body && body.error) || {};
  return {
    ok: false, status: response.status, code: error.code || "", message: typeof error.message === "string" && error.message ? error.message : null,
    // What an object that cannot be deleted still holds (409 InUse, #3722).
    ...(Array.isArray(error.holds) ? { holds: error.holds } : {}),
    // What a failure says of what was written, "Nothing was changed." when nothing was (ADR 0012, sure below).
    ...(typeof error.changed === "string" ? { changed: error.changed } : {}),
    // What the platform keeps whatever it holds: an Organization's administrators (#3697).
    ...(typeof error.keeps === "string" ? { keeps: error.keeps } : {}),
    // Why the last administrator stays (409 Refused, api/last_administrator.py): only, endsSooner or neverSignedIn.
    ...(typeof error.lastAdministrator === "string" ? { lastAdministrator: error.lastAdministrator } : {}),
    // What still uses it, of what the person may see, and how many others (409 InUse, #3773).
    ...(Array.isArray(error.usedBy) ? { usedBy: error.usedBy, usedByHidden: error.usedByHidden } : {}),
  };
}

// The words of a refusal: the API's own (409 AlreadyExists, 403, 400 and the rest), else that it did not answer in time,
// else that it could not be reached.
export function messageOf(done, texts) {
  if (done && done.message) {
    return done.message;
  }
  return done && done.late ? texts.late : texts.unreachable;
}

// Why a call did not work, in one short sentence for a message that offers its next step apart (#3516, NDS M2): messageOf's
// texts end in "try again", for a place with no button.
const WHY = {
  en: {
    ended: "Your sign-in ended", late: "The API did not answer in time.", unreachable: "The API could not be reached: check the connection.",
    failed: "The API failed.", broke: "The API failed before it said whether it was done.", forbidden: "You are not allowed to do this.", refused: "The API refused it.",
  },
  pt: {
    ended: "Seu login acabou", late: "A API não respondeu a tempo.", unreachable: "Não foi possível falar com a API: confira a conexão.",
    failed: "A API falhou.", broke: "A API falhou antes de dizer se foi feito.", forbidden: "Você não pode fazer isto.", refused: "A API recusou.",
  },
};

const LAST = {
  en: {
    only: "This is the last administrator who has signed in: give the role to somebody else first.",
    endsSooner: "The access of the other administrators ends sooner: give one of them lasting access first.",
    neverSignedIn: "The other administrators never signed in: one of them has to sign in first.",
  },
  pt: {
    only: "É a última pessoa que administra e já entrou: dê o papel a outra antes.",
    endsSooner: "O acesso das outras pessoas que administram acaba antes: dê a uma delas um acesso sem prazo.",
    neverSignedIn: "As outras pessoas que administram nunca entraram: uma delas precisa entrar antes.",
  },
};

// Why the last administrator stays, in the portal's language; null for any other answer.
export function lastAdministratorOf(done, lang) {
  const words = LAST[String(lang || "").slice(0, 2)] || LAST.en;
  const why = done && done.lastAdministrator;
  return why && Object.hasOwn(words, why) ? words[why] : null;
}

// done: outcome's or asked's answer; lang: the portal's language. The API's own words when it gave some, but for a 401,
// whose "invalid token" says nothing to a person, and for the last administrator, said in the portal's language.
export function whyOf(done, lang) {
  const words = WHY[String(lang || "").slice(0, 2)] || WHY.en;
  const status = (done && done.status) || 0;
  if (status === 401) {
    return words.ended;
  }
  const last = lastAdministratorOf(done, lang);
  if (last) {
    return last;
  }
  const silent = status === 403 ? words.forbidden : status >= 400 && status < 500 ? words.refused : words.failed;
  return messageOf(status && !done.message ? { message: silent } : done, words);
}

// ---- What became of a write (#4546): the one rule of every screen.
// The API's word for a failure that wrote nothing (api/authorization.py and the services). Any other text in changed says what was.
export const NOTHING_CHANGED = "Nothing was changed.";
// Whether the API says that nothing was changed: in changed, which wins, else at the end of its message, where many refusals say it
// alone (one's own User disabled, a team with members). The API takes it off where it is no longer true (halfway,
// cli/src/nereus/onboarding_service.py), and never says it of a write whose answer was lost. The message goes from here once every
// such refusal of the API has the field.
const unchanged = (done) => (done.changed ? done.changed === NOTHING_CHANGED
  : done.code !== "WriteUnknown" && String(done.message || "").trimEnd().endsWith(NOTHING_CHANGED));
// The 5xx whose code alone says that nothing was written: the audit takes the event first (api/server.py, unaudited), and on each
// route the portal writes to the check comes before the write (api/environment_routes.py; in api/invitation_routes.py it is the
// list that answers it so, never a write). A new code goes here only once each of its routes was read.
const BEFORE = new Set(["AuditUnavailable", "AuthorizationDown"]);
// A Refused with no mark of a check of the API's own (the last administrator, what the platform keeps, nothing changed): the
// cluster's. An API older than #4553 answers it for a write whose connection was lost too, so it settles nothing. This
// goes, and a 409 Refused is a refusal as any other, once no portal is served beside such an API.
const unmarked = (done) => done.status === 409 && done.code === "Refused" && !done.lastAdministrator && !done.keeps && !unchanged(done);

// Whether an answer (outcome's or asked's) says for sure what became of a write: done, or not written at all. Anything else (WriteUnknown,
// every other 5xx, a gateway's page, a timeout, no answer) may have been written: the screen says so, and reads before it sends again.
export const sure = (done) => Boolean(done.ok) || unchanged(done)
  || (!done.changed && (BEFORE.has(done.code) || (done.status >= 400 && done.status < 500 && done.status !== 408 && !unmarked(done))));

// Why nobody knows, for an answer that is not sure: the cluster's own words, that the API failed, or silent, the screen's words for no
// answer at all. WriteUnknown's own message is written for the CLI.
export function whyUnsure(done, lang, silent) {
  if (unmarked(done) && done.message) {
    return done.message;
  }
  return done.status ? (WHY[String(lang || "").slice(0, 2)] || WHY.en).broke : silent;
}

// Whether nobody knows if the approval a hold waits for was asked for: written is null (ApprovalUnknown, api/holds.py).
export const heldUnknown = (hold) => Boolean(hold) && hold.written === null;

const HELD_UNKNOWN = {
  en: {
    what: (name) => `It is not known whether ${name} waits for approval`, why: "It was saved, but the API could not tell whether its approval was asked for.",
    next: (undo) => `Ask an administrator to look for the request. With none, ${undo}.`,
    undo: {
      made: "delete it and create it again", access: "remove the access and give it again",
      member: "remove the person from the team and add them again", invitation: "revoke the invitation and invite again",
    },
  },
  pt: {
    what: (name) => `Não se sabe se ${name} espera aprovação`, why: "Foi salvo, mas a API não soube dizer se a aprovação foi pedida.",
    next: (undo) => `Peça a quem administra que procure o pedido. Se não houver, ${undo}.`,
    undo: {
      made: "exclua e crie de novo", access: "remova o acesso e dê de novo",
      member: "remova a pessoa do time e adicione de novo", invitation: "revogue o convite e convide de novo",
    },
  },
};

// Says that what was made waits for an approval (waits, the screen's words), or that this is not known and what to do. kit: actions.js;
// hold: the answer's held field, or anything for one that was read as held.
// undo: what to undo then: made, the object itself, or the access, the member or the invitation that name was given.
export function sayHeld(kit, anchor, { hold, name, waits, lang, undo = "made" }) {
  if (!heldUnknown(hold)) {
    return kit.snack(anchor, waits);
  }
  const words = HELD_UNKNOWN[String(lang || "").slice(0, 2)] || HELD_UNKNOWN.en;
  return kit.refused(anchor, { what: words.what(name), why: words.why, next: words.next(words.undo[undo]) });
}

// What can help after it (#3516): "signin" (the sign-in ended), "ask" (another person's right), "change" (the same
// request would be refused again) or "again" (no answer, a failure of the API, or too many requests).
export function nextOf(done) {
  const status = (done && done.status) || 0;
  if (status === 401 || status === 403) {
    return status === 401 ? "signin" : "ask";
  }
  return status >= 400 && status < 500 && status !== 408 && status !== 429 ? "change" : "again";
}

// Which parts of the form show: on a phone the step's own; on a desktop all three, side by side.
export function partsOf(step, wide) {
  if (step === "empty") {
    return [];
  }
  return wide ? ["organization", "project", "invite"] : [step];
}

// The form's buttons at a step, in their order: on a phone Cancel and Next, then Back and Create, then Done or Skip; on a
// desktop Cancel and Create, then Done or Skip.
export function buttonsOf(step, wide, invited) {
  if (step === "invite") {
    return [invited > 0 ? "done" : "skip"];
  }
  if (step === "organization" && !wide) {
    return ["cancel", "next"];
  }
  if (step === "project" && !wide) {
    return ["back", "submit"];
  }
  return ["cancel", "submit"];
}

// An outcome of the call, or { ok: false, message: null } when it fails, and { ok: false, message: null, late: true } when
// it does not answer within wait (0: never gives up).
export async function asked(fetcher, sent, wait) {
  let timer = null;
  try {
    const answer = Promise.resolve().then(() => fetcher(sent.url, sent.init)).then((response) => outcome(response));
    const late = new Promise((done) => {
      timer = setTimeout(() => done({ ok: false, message: null, late: true }), wait);
    });
    return await (wait ? Promise.race([answer, late]) : answer);
  } catch {
    return { ok: false, message: null };
  } finally {
    clearTimeout(timer);
  }
}

// The next step the person's bindings allow, asked of can-i: "create", "ask" or "unchecked" (no answer within wait).
export async function mayCreate(fetcher, accessToken, wait = CHECK_FOR) {
  return nextStep(await asked(fetcher, canIRequest(accessToken), wait));
}

// Draws the section and answers { redraw(lang), resize() }. me: GET /v1/me's answer; next: mayCreate's; token(): the
// access token now; recheck(): asks can-i again, answers the next step (the unchecked state's Try again); base: the portal's address, for the links; wide(): whether the window is a desktop's (1280 px);
// nav: navigator (share, clipboard); qr(link): a data: URL of the link's QR code; icon(name): an svg; finish(): the flow
// ended, the home opens; ready(view): the view as soon as it shows.
export function onboardScreen({ doc, section, lang, fetcher, me, next: first, recheck, token, base, wide, nav, qr, icon, finish, ready }) {
  let texts = textOf(lang);
  let spoken = lang;
  const part = (id) => doc.getElementById(id);
  const form = part("onboard-form");
  const organization = part("onboard-organization");
  const project = part("onboard-project");
  const refused = part("onboard-refused");
  const links = part("onboard-links");
  const inviteButton = part("onboard-invite");
  let next = first;
  const state = { step: "empty", busy: false, inviting: false, checking: false, refusal: null, inviteRefusal: null, created: null, invitations: [], copied: null };
  // What a write with no sure answer left to look for before the next is sent (#4546): the names of the Organization sent, which stay, and whether
  // an invitation may be there. known: the invitations this screen made, by name.
  const doubt = { names: null, invitation: false };
  const known = new Set();
  const why = (done) => (sure(done) ? whyOf(done, spoken) : whyUnsure(done, spoken, whyOf(done, spoken)));
  const userName = String(me.user || "");

  const say = (id, text) => {
    part(id).textContent = text;
  };
  // The QR code of a link, made when the link is painted on a desktop and has none (also after a resize to a desktop).
  const makeQr = (item) => {
    item.qrAsked = true;
    Promise.resolve().then(() => qr(item.link)).then((image) => {
      item.qr = image || null;
    }, () => {
      item.qr = null;
    }).then(() => {
      if (item.qr) {
        drawLinks();
      }
    });
  };
  const drawLinks = () => {
    const isWide = wide();
    // A redraw replaces every row (a QR code that arrives late, Copied and back): the focus on a link's button goes to
    // its new one, or the keyboard would lose its place and Tab would start the row again.
    const focused = [...links.children].findIndex((row) => row.contains(doc.activeElement));
    links.replaceChildren(...state.invitations.map((item, index) => {
      const row = doc.createElement("li");
      row.className = "nk-card onboard-link";
      const text = doc.createElement("code");
      text.className = "onboard-link-text";
      text.textContent = item.link;
      const actions = doc.createElement("div");
      actions.className = "onboard-link-actions";
      const shareable = !isWide && nav && typeof nav.share === "function";
      const button = doc.createElement("button");
      button.type = "button";
      button.className = "nk-button";
      button.dataset.role = shareable ? "share" : "copy";
      button.textContent = state.copied === index ? texts.copied : shareable ? texts.share : texts.copy;
      button.addEventListener("click", async () => {
        const result = shareable ? await shareOrCopy(nav, item.link, texts.steps.invite) : await copy(nav, item.link);
        if (result === "copied") {
          state.copied = index;
          drawLinks();
          setTimeout(() => {
            if (state.copied === index) {
              state.copied = null;
              drawLinks();
            }
          }, 2000);
        }
      });
      actions.append(button);
      row.append(text, actions);
      // One a Gate holds (#4405): the person reads why its link lets no one in yet.
      if (item.held) {
        const waits = doc.createElement("p");
        waits.className = "nk-notice";
        waits.dataset.tone = "warning";
        waits.dataset.role = "held";
        waits.textContent = item.held === "unknown" ? texts.inviteUnknown : texts.inviteHeld;
        row.prepend(waits);
      }
      if (isWide && !item.qr && !item.qrAsked && qr) {
        makeQr(item);
      }
      if (isWide && item.qr) {
        const image = doc.createElement("img");
        image.className = "onboard-qr";
        image.src = item.qr;
        image.alt = texts.qr;
        image.width = 160;
        image.height = 160;
        row.append(image);
      }
      return row;
    }));
    const again = focused >= 0 && links.children[focused] ? links.children[focused].querySelector("button") : null;
    if (again) {
      again.focus();
    }
  };
  const paint = () => {
    const isWide = wide();
    section.dataset.step = state.step;
    section.dataset.wide = isWide ? "true" : "false";
    // The empty state: create, or ask with the User name; unchecked asks too and says why.
    const empty = part("onboard-empty");
    empty.hidden = state.step !== "empty";
    empty.dataset.next = next;
    say("onboard-empty-title", texts.emptyTitle);
    say("onboard-empty-lead", next === "create" ? texts.createLead : texts.askLead);
    say("onboard-start", texts.create);
    part("onboard-start").hidden = next !== "create";
    part("onboard-ask").hidden = next === "create";
    say("onboard-user-label", texts.userLabel);
    say("onboard-user", userName);
    const copyUser = part("onboard-user-copy");
    copyUser.textContent = state.copied === "user" ? texts.copied : texts.copy;
    say("onboard-unchecked", texts.unchecked);
    part("onboard-unchecked").hidden = next !== "unchecked";
    const retry = part("onboard-retry");
    retry.hidden = next !== "unchecked" || !recheck;
    retry.disabled = state.checking;
    retry.textContent = state.checking ? texts.checking : texts.retry;
    part("onboard-empty-icon").replaceChildren(icon(next === "create" ? "apartment" : "groups"));
    // The account beside it on a desktop, under it on a phone; out of the way while the form shows on a desktop.
    say("onboard-account-title", texts.account);
    say("onboard-account-name-label", texts.name);
    say("onboard-account-name", String(me.name || me.user || "-"));
    say("onboard-account-user-label", texts.user);
    say("onboard-account-user", userName || "-");
    say("onboard-signout", texts.signout);
    part("onboard-account").hidden = state.step !== "empty";
    // The form: the parts the step shows, their words, the buttons it offers.
    form.hidden = state.step === "empty";
    const shown = partsOf(state.step, isWide);
    for (const piece of form.querySelectorAll("[data-part]")) {
      piece.hidden = !shown.includes(piece.dataset.part);
      piece.toggleAttribute("aria-current", piece.dataset.part === state.step);
    }
    for (const [id, step] of Object.entries({ "onboard-step-organization": "organization", "onboard-step-project": "project", "onboard-step-invite": "invite" })) {
      say(id, texts.steps[step]);
    }
    say("onboard-organization-label", texts.organizationLabel);
    say("onboard-project-label", texts.projectLabel);
    say("onboard-organization-hint", texts.nameHint);
    say("onboard-project-hint", texts.teamHint);
    const created = Boolean(state.created);
    organization.disabled = project.disabled = created || state.busy || Boolean(doubt.names);
    say("onboard-invite-lead", created ? texts.inviteLead(state.created.team.name) : texts.inviteFirst);
    say("onboard-ready", created ? texts.ready(state.created.organization, state.created.project) : "");
    part("onboard-ready").hidden = !created;
    inviteButton.hidden = !created;
    inviteButton.disabled = state.inviting;
    inviteButton.textContent = state.inviting ? texts.inviting : texts.invite;
    say("onboard-invite-refused", state.inviteRefusal ? state.inviteRefusal(texts) : "");
    part("onboard-invite-refused").hidden = !state.inviteRefusal;
    const offered = buttonsOf(state.step, isWide, state.invitations.length);
    for (const button of form.querySelectorAll("[data-step-action]")) {
      const id = button.dataset.stepAction;
      button.hidden = !offered.includes(id);
      // Done and Skip leave the screen: not while a request is in flight (an invitation's token is answered once).
      button.disabled = state.busy || state.inviting;
      button.textContent = id === "submit" && state.busy ? texts.creating : texts[id];
    }
    refused.textContent = state.refusal ? state.refusal(texts) : "";
    refused.hidden = !state.refusal;
    drawLinks();
  };
  const go = (step) => {
    state.step = step;
    const kept = doubt.names;
    state.refusal = kept && !state.created ? (t) => t.createMaybe("", kept.organization) : null;
    paint();
    const field = { organization, project }[step] || (step === "invite" ? inviteButton : null);
    if (field && !field.disabled) {
      field.focus();
    }
  };
  const valid = (field) => {
    if (nameRule.test(field.value.trim())) {
      return true;
    }
    state.refusal = (t) => t.nameInvalid;
    paint();
    field.focus();
    return false;
  };
  const create = async () => {
    if (!valid(organization) || !valid(project)) {
      return;
    }
    const names = { organization: organization.value.trim(), project: project.value.trim() };
    state.refusal = null;
    state.busy = true;
    paint();
    const done = await asked(fetcher, createRequest(names.organization, names.project, token()), ACT_FOR);
    state.busy = false;
    const team = done.ok ? teamOf(done.body, names.project) : null;
    if (!team) {
      // A failure midway leaves objects a retry of the same names completes (the API converges): the form stays.
      // Its Organization is written first, then its team and the person's Member, so these two may be answered with it made, whatever they
      // say of nothing changed. /v1/me lists it only after the Member: no read settles it, only a retry of the same names, which the API
      // completes, answered for good.
      const unknown = !sure(done) || ["IdTaken", "Conflict"].includes(done.code);
      // Taken after an unknown end: the try before may have made it, up to the person's Member, or still be running. A Project's name
      // taken is the API's own words.
      const theirs = Boolean(doubt.names) && done.code === "AlreadyExists" && !String(done.message).includes("tenancy/projects/");
      if (unknown) {
        doubt.names = names;
      } else if (["change", "ask"].includes(nextOf(done))) {
        doubt.names = null;
      }
      const stay = Boolean(doubt.names);
      const said = () => (unknown ? whyUnsure(done, spoken, whyOf(done, spoken)) : whyOf(done, spoken));
      state.refusal = (t) => (stay ? t.createMaybe(said().replace(/[^.!?]$/, "$&."), names.organization) : theirs ? t.createTheirs(names.organization) : said());
      paint();
      return;
    }
    state.created = { ...names, team };
    go("invite");
  };
  // The invitation a try with no sure answer made: this person's, into this team, that this screen did not know of.
  // Answers the names of those that may be it, null when the list was not read.
  const lostInvitation = async () => {
    const list = await asked(fetcher, { url: INVITATIONS, init: { headers: { Authorization: `Bearer ${token()}` }, cache: "no-store" } }, CHECK_FOR);
    if (!list.ok || !Array.isArray(list.body.items)) {
      return null;
    }
    return list.body.items.filter((each) => each.spec.team === state.created.team.id && each.spec.createdBy === userName && !known.has(each.metadata.name))
      .map((each) => each.metadata.name);
  };
  const invite = async () => {
    state.inviting = true;
    state.inviteRefusal = null;
    paint();
    const refuse = (told) => {
      state.inviting = false;
      state.inviteRefusal = told;
      paint();
    };
    const found = doubt.invitation ? await lostInvitation() : [];
    if (!found) {
      refuse((t) => t.inviteUnread);
      return;
    }
    // Which one is the lost one cannot be told: a new link would end the one of another.
    if (found.length > 1) {
      found.forEach((name) => known.add(name));
      doubt.invitation = false;
      refuse((t) => t.inviteSeveral);
      return;
    }
    const [there = ""] = found;
    // Its link was answered to nobody, and the API keeps none: it gets a new one, never a second invitation.
    // The kit that does not load is a send that never left.
    const kit = there ? await import("./actions.js").catch(() => null) : null;
    const sent = kit ? kit.replacement(`${INVITATIONS}/${encodeURIComponent(there)}`, { spec: {} }, token()) : inviteRequest(state.created.team.id, token());
    const done = there && !kit ? { ok: false, message: null } : await asked(fetcher, sent, ACT_FOR);
    if (!done.ok) {
      const unknown = !sure(done);
      // Refused for good (it waits for an approval, or the person may give no new link): the next press makes another.
      const lost = Boolean(there) && !unknown && ["change", "ask"].includes(nextOf(done));
      if (lost) {
        known.add(there);
      }
      doubt.invitation = unknown || (Boolean(there) && !lost);
      refuse((t) => (unknown ? t.inviteMaybe(why(done)) : lost ? t.inviteLost : why(done)));
      return;
    }
    doubt.invitation = false;
    known.add(there || ((done.body.object || {}).metadata || {}).name);
    state.inviting = false;
    const hold = done.body.held;
    const stuck = Boolean(hold) && hold.written === false;
    const link = stuck ? null : linkOf(base, done.body.token);
    if (!link) {
      refuse((t) => (stuck ? t.inviteStuck : t.inviteLost));
      return;
    }
    state.invitations.push({ link, held: heldUnknown(hold) ? "unknown" : Boolean(hold), qr: null, qrAsked: false });
    paint();
  };

  part("onboard-retry").addEventListener("click", async () => {
    if (state.checking || !recheck) {
      return;
    }
    state.checking = true;
    paint();
    next = await recheck();
    state.checking = false;
    paint();
  });
  part("onboard-start").addEventListener("click", () => go("organization"));
  part("onboard-user-copy").addEventListener("click", async () => {
    if (await copy(nav, userName) === "copied") {
      state.copied = "user";
      paint();
      setTimeout(() => {
        if (state.copied === "user") {
          state.copied = null;
          paint();
        }
      }, 2000);
    }
  });
  // A name typed again takes its refusal away.
  for (const field of [organization, project]) {
    field.addEventListener("input", () => {
      if (state.refusal) {
        state.refusal = null;
        paint();
      }
    });
  }
  inviteButton.addEventListener("click", () => {
    if (!state.inviting && !state.busy) {
      invite();
    }
  });
  form.addEventListener("click", (event) => {
    const button = event.target.closest("[data-step-action]");
    if (!button || button.type === "submit") {
      return;
    }
    const id = button.dataset.stepAction;
    if (id === "cancel") {
      go("empty");
    } else if (id === "back") {
      go("organization");
    } else if ((id === "done" || id === "skip") && !state.busy && !state.inviting) {
      finish();
    }
  });
  // Enter and the submit buttons: Next on a phone's first step, else Create.
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (state.busy || state.created) {
      return;
    }
    if (state.step === "organization" && !wide()) {
      if (valid(organization)) {
        go("project");
      }
      return;
    }
    create();
  });

  const view = {
    redraw(nextLang) {
      texts = textOf(nextLang);
      spoken = nextLang;
      paint();
    },
    resize() {
      paint();
    },
  };
  section.hidden = false;
  paint();
  if (ready) {
    ready(view);
  }
  return view;
}
