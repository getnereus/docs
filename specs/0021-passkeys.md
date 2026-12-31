# 0021. Passkeys: a person signs in with a passkey of their own

**Status:** Proposed (2026-12-31), on #284 (passkeys as a login method). The owner chose the login page and approved this slice on 2026-12-31. The mockup is `docs/specs/portal-pattern/passkey.html`.

## Intent

A person signed in with Google or Microsoft creates a passkey on their profile, kept for example in Bitwarden, and from then on signs in with it, on the portal and with `nereus login`. Another login Nereid serves the same card and the same routes.

## Approaches

- **A. A third entry in the User's `identities`.** Rejected: an identity is an issuer and a `sub`, and a passkey of the same account brings no new `sub`.
- **B. One more way to sign in, `passkey`, in the routes of [spec 0019](0019-sign-ins.md).** Chosen: the portal and the API already read that list and know no login tool.
- **C. A resource of its own, each passkey with its name and date.** Later, when a person needs to manage several one by one.

## What a person sees

- **The login page** (1B of the mockup): "Sign in with a passkey" first, then Google and Microsoft, then the user name and password. The browser also offers the passkey in the user name field.
- **The page that creates one** asks for its name in a field filled already ("My passkey"), above the button (owner, 2026-12-31), never in a window of the browser over the page, as Keycloak does.
- **The card "Ways to sign in"** has a third row, Passkey, with Create, or with its name and Remove.
- **Create** opens a page of the login, where the browser or the password manager asks to keep the passkey, and comes back to the card.
- **The success** is the portal's outcome, the green that fills the screen, drawn on the way back. If that does not come cheaply, the message "Passkey created" stands in its place.
- **Remove** asks first, takes away every passkey of the person and signs them out everywhere else, as an unlink does.
- **From the terminal**, nothing changes but the page the browser shows:

```bash
# Opens the login page, where the passkey is the first button
nereus login
```

## The contract

`POST /sign-ins` and `GET /v1/me/sign-ins` give one more item. A person with several passkeys still has one item:

```json
{"provider": "passkey", "name": "Passkey", "linked": true, "account": "Bitwarden", "standsAlone": false, "inUse": false}
```

The Nereid's own answer has `"unnamedSession": true` in place of `inUse`.

- **`account`** is the name the person gave the newest passkey, with how many more there are ("Bitwarden +1"). It is free text, so the Nereid cuts it to 60 characters and drops what is not printable; the API refuses a whole list for one bad item.
- **`standsAlone`**, true when absent: whether the way is enough to be the only one left. A passkey is not, so the last Google or Microsoft account answers `409 LastSignIn` even with a passkey, and the card says why.
- **`link`** is, as today, the parameters of the sign-in and how its answer reads.
- **`inUse`** is the provider the session names: the one it began with, or the last one used in it. A session of the portal or the CLI that names none began with the way the Nereid marks `unnamedSession: true`, here the passkey, since an account the Nereid made has no password; a Nereid that marks none has no way in use for it. A model's token (`/mcp`) names none either, so it marks no passkey.
- **`DELETE /sign-ins/passkey`** removes every passkey and ends the other sessions, with the answers of spec 0019.
- **`DELETE /sign-ins/{provider}` of an account** removes every passkey too (the owner, 2026-12-31): who took the account over may have made one, which would outlive it. The card's question says so.
- **`"sessions": "ended"`** says too that a last look, after the sessions ended, found no passkey; one made meanwhile is removed. Asked again after `left`, any passkey found goes, and the answer is `404 NotLinked` as in spec 0019.
- **A Nereid with no passkeys** leaves the item out, and the card has no row.

**A passkey belongs to the Nereid that made it.** It is bound to the login's host, so after a swap of Nereid, or of that host, the person signs in another way and creates a new one. This is why it never stands alone.

## The login Nereid (keycloak)

The realm's policy for passwordless keys, applied to a realm made before it too:

| Setting | Value | Why |
| --- | --- | --- |
| Passkeys enabled | yes | the button and the autofill of the stock page, with no flow of our own |
| User verification | `required` | the passkey is the only factor: a PIN, biometrics or the vault's password |
| Discoverable credential | `required` | nobody types a user name |
| Attestation | `none` | a password manager proves no model |
| Attachment | not specified | the device, a password manager and a security key all serve |
| Relying party | empty: the login's own host | a wider domain could be claimed by any of its subdomains |

- **Creating** is the action `webauthn-register-passwordless`, whose maximum age of the sign-in is set on the action itself (5 minutes), where the address cannot change it.
- **The second factor is asked after a passkey too.** Keycloak skips it by default; the Nereid turns that condition off in the browser flow before it turns passkeys on. Only the local user has a second factor, so nobody else sees a change.
- **The local user has no passkey for now** (#2301, break glass with a passkey): every pass removes the ones it finds on it.
- **The page's order** comes from the theme's stylesheet, with no template of our own. The order read by the keyboard and by a screen reader must be the one on the screen: where the stylesheet alone cannot give it, `js/nereus.js` moves the button.

## Security

- **Authentication failures (OWASP A07):** user verification is required, and creating a passkey asks for a recent sign-in, so a stolen session cannot plant one later. Creating leaves the event `UPDATE_CREDENTIAL` in the realm and removing an admin event; removing is an audited write of the API.
- **Broken access control (OWASP A01):** the person comes from the verified token. Only accounts the Nereid made are answered for.
- **A disabled user** is refused by the login with any method. A passkey does not pass through the steps that follow a login with Google or Microsoft, so every revocation has to end in a disabled or deleted user, as today's do: an invitation revoked, a disabled User, an account Microsoft made that no User holds.
- **Turning a provider off, or closing an account at Google or Microsoft,** does not end the passkey: disabling the User of Nereus does.
- **A page of the login left open** in the middle of a sign-in has no session to end, and reloading it keeps it alive, so it can finish after its account is unlinked or its passkey removed (seen on Keycloak 26.8.1). Keycloak's events name the way each login came through, so the next pass ends the session it opened and removes the passkey it made, with whatever that passkey opened. Between the two it works, for the seconds of a pass. One limit stays: when the same account is linked again before that page finishes, the events tell its login from no other, so it is left alone (#4831, a login page left open to link an account).
- **An account Microsoft made** waits up to thirty minutes for its User. A passkey created by hand in that time goes away with the account.
- **Recovery:** Google or Microsoft, which the person cannot unlink while it is the last one.

## Not in this slice

A passkey for the local user (#2301), a list of passkeys with one removed at a time, a passkey as the only way in, one asked at each approval, and signing up with one.

## Plan

Test first in every step. The browser tests use Chromium's virtual authenticator; Bitwarden itself is tried by hand, with the owner, before the merge.

1. **The login Nereid** (`keycloak.py`, `sign_ins.py`, `server.py`): the policy, the action's age, the item, its removal, the local user's clean-up.
2. **The API** (`api/sign_ins.py`): `standsAlone` checked and passed on, and `inUse` for a passkey.
3. **The theme**: the page of 1B, the words in English and Portuguese, the pictures.
4. **The portal** (`static/sign-ins.js`): the row, its words, the last account's reason, then the success.
5. **A real Keycloak in Docker**: create, sign out, sign in with the passkey, the action's age, the local user's second factor still asked and its passkey removed, a disabled user refused.
6. **The docs:** ADR 0006's routes, spec 0019, the Nereid's README, the authentication Reef's page.
