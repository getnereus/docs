# 0019. Ways to sign in: a person links and unlinks Microsoft or Google on their profile

**Status:** Accepted (2026-12-22), on #3797 (link and unlink Microsoft or Google on the portal's account screen). The mockup is `docs/specs/portal-pattern/sign-ins.html`.

## Intent

A person signed in one way adds the other, sees which accounts sign them in, and takes one away, without meeting a page, an address or a word of the login tool.

## Approaches

- **A. The login theme confirms by itself.** A script sends the tool's confirmation page. Rejected: on an error it can send itself again and loop.
- **B. The login Nereid links on its own,** with a redirect of its own to the provider. Rejected: it would rebuild what the tool already does and proves.
- **C. The tool's confirmation page stays, in Nereus's look and words.** Chosen by the owner: texts and CSS only, no template of our own.

## What a person sees

- **The card "Ways to sign in"**, after "You" on the profile: each way with its account's e-mail and "In use" on the one of this session. The only way in has no Unlink.
- **Link** opens the confirmation page; Continue goes to the provider; the way back is the same screen, with its message.
- **A passkey** is one more way, created and removed on this card ([spec 0021](0021-passkeys.md)).
- **Unlink** asks first, and signs the person out everywhere else, the CLI included (#3806). The session that asked goes on, even when the way in use is the one unlinked. When some session could not be ended, the card says so, with "Try again".
- **An account of another Nereus user** stops on the login's error page, "Could not continue", whose button is "Back to Nereus".
- **A login with nothing to manage** (the local user, a Nereid without these routes) shows no card.

## After an invitation

Once an invitation is accepted, its screen offers the way not linked yet, once: "Add another way to sign in", with "Add Google" or "Add Microsoft" and "Skip" (#3893, [spec 0017](0017-user-onboarding.md)).

- **When it comes:** `GET /v1/me/sign-ins` answers one way linked and one not. With no route, an error, both linked, or no answer within 3 seconds, there is no card.
- **Where:** below "Open the team", which never waits for it and does not move when it comes.
- **Add** is the profile's Link, with the same parameters, and ends on the profile's card. When the person left or the provider failed, the message there adds "You are in the team already."
- **An account of another Nereus user** stops on the same error page as the profile's link. "Back to Nereus" opens the portal, with the team's Project active.
- **Skip** opens the team, as "Open the team" does. While Add leaves for the link, both wait; when the sign-in cannot start, the screen says so and all three work again.
- **Browser Back** from the provider opens the profile: the spent invitation leaves the history.
- **A recent sign-in** is not asked for by the portal, here or on the profile. The login tool decides, and a sign-in too old for it goes through the way the person already has.

## The routes

The Nereus API, for the signed-in person alone; unlinking is refused through an MCP tool:

```text
GET    /v1/me/sign-ins             200 {"items": [...]}; 404 NoSignIns
DELETE /v1/me/sign-ins/{provider}  200 {"name", "result": "deleted", "sessions": "ended" | "left"}; 404 NotLinked; 409 LastSignIn
```

```json
{"items": [
  {"provider": "google", "name": "Google", "linked": true, "account": "ana@example.com", "inUse": true},
  {"provider": "microsoft", "name": "Microsoft", "linked": false, "inUse": false,
   "link": {"parameters": {"kc_action": "idp_link:microsoft", "kc_idp_hint": "google"},
            "answer": {"parameter": "kc_action_status", "done": "success", "left": "cancelled"}}}
]}
```

The portal adds `link.parameters` to its own sign-in redirect and reads `link.answer` on the way back, so it knows no tool's parameter. The API checks both before it passes them on: a Nereid's answer is untrusted, and a parameter of the sign-in itself (`redirect_uri`, `client_id`, `state`) is refused.

The login Nereid, to the API's pods alone (ADR 0006):

```text
POST   /sign-ins             {"issuer", "sub"}
DELETE /sign-ins/{provider}  {"issuer", "sub", "session"}
```

The person travels in the body, so no request line logs them.

## The other sessions end

Somebody who took over the account unlinked may still have a session open, so an unlink ends every session of the person but the one that asked (#3806). The Nereus API sends that one as `session`, the `sid` of the validated token; with none, all end.

- **The unlink comes first:** the account taken away opens no new session while the others end. The Nereid looks again after ending them, for one opened meanwhile.
- **A sign-in begun with the account before the unlink and finished after it** opens a session the unlink could not see: the next pass ends it, by the realm's events ([spec 0021](0021-passkeys.md)).
- **Offline sessions end too:** they are the ones of `nereus login`, so each machine signs in again. One approved in the browser that asks has that browser's session id, so the id alone never spares it.
- **`"sessions": "left"`:** the unlink stands and some session may be open. The same `DELETE` again ends what is left, then answers `404 NotLinked`.
- **Kept with the browser's session:** a login approved in the browser that asks and made without `offline_access` belongs to that same session, and ends with it. `nereus login` always asks for `offline_access`.
- **Asked with the CLI's token:** no command does it. A CLI signed in through a browser still open would end its own session, and keep the browser's.
- **An access token already issued** is good until it expires: the API checks its signature, never the session.

## Signing out everywhere

`nereus logout --all` ends every session of the person, the one that asks too (#4376). `--dry-run` counts them, a browser's session and its offline one (the CLI's) each as one:

```text
DELETE /v1/me/sessions[?dryRun=true]  200 {"result": "deleted", "sessions": 4}; 403 Forbidden; 404 NoSignOut; 503 SessionsLeft
```

- **Whose:** the person of the verified token. The request names nobody, and an MCP tool or a machine's token gets `403`.
- **A failure is told as one:** unless a last look found no session, the answer is `SessionsLeft`, and the CLI keeps this machine's login to ask again.
- **What goes on for a while:** an access token already issued, about 5 minutes for the API and up to 10 hours for an agent's messaging session, whose token lasts that long. No session renews one.
- **What it does not end:** a Machine and its credential, which are not sessions of a person; `nereus machine delete` ends one. Nor the session at Google or another provider, nor the password: a lost device still signed in there opens a new session here with one click, so the person signs it out in that account too. The CLI says so.

## An unlinked Google stays out

Google's first login finds the user by e-mail, so an unlinked Google account would link itself again at its next sign-in (proven on Keycloak 26.8.1). The Nereid marks the user (`nereus-unlinked`) before it unlinks, and both of Google's first-login flows deny a marked user, with a page that says to link it in the profile. Linking by the card does not pass through that flow, so it works with the mark on; the next list takes the mark away.

Microsoft needs no mark: an account nobody linked is refused, unless it signs up with an invitation (#3859, [spec 0017](0017-user-onboarding.md)), which makes a new user and links to no other.

## Security

- **Broken access control (OWASP A01):** the person comes from the verified token, never from the request; the provider is the only thing named in a path. Only accounts the Nereid made are answered for, so never the local user or a machine's.
- **A session taken over (OWASP A07):** the other sessions end with the unlink, and the one kept comes from the token, never from the request.
- **Lockout:** the last way in is refused by the Nereid, under one lock, so two unlinks at once leave one.
- **Audit:** the unlink is an audited write of the API; the link is an event of the login tool.

## Plan

Test first in every step: the new test is seen failing before the code.

1. **The login Nereid** (`controllers/keycloak/sign_ins.py`, `server.py`, `keycloak.py`): the two routes, the mark, the denying step of both flows. Tests: `test_sign_ins.py`, `test_server.py`, `test_keycloak.py`.
2. **The API** (`api/sign_ins.py`, `server.py`): the two routes and the checks of the Nereid's answer. Test: `api/test_sign_ins.py`.
3. **The theme and the clients** (`controllers/keycloak/theme`, `keycloak.py`): the confirmation and error pages, the portal client's `baseUrl`, Microsoft's choice of account.
4. **The portal** (`static/sign-ins.js`, `profile.js`, `app.js`): the card, the question, the way back. Tests: `test_sign_ins.mjs` and `test_portal_sign_ins_browser.py`. The offer after an invitation (`accept.js`): `test_accept_add.mjs` and `test_accept_add_browser.py`.
5. **The CLI's line and the docs:** `nereus login`'s next step names the portal's profile; ADR 0006, the Nereid's README, the authentication Reef's page.

## The e-mail stays

Google's name and e-mail were copied to the user at every login, so linking a different Google account gave the user an e-mail no list or User names, and the next pass disabled the user, Microsoft included. Now the name is still copied at every login and the e-mail only when the user is made. The price, accepted by the owner: an e-mail changed at Google no longer takes the person off the lists; a list changes only when somebody changes it.
