# 0022. A Reef's contract declares its screen and the portal draws it; any other screen is a Web Component its Nereid serves

!!! note "In short"
    The screen of a Reef's kinds belongs to the Reef: its contract declares it as data, the portal draws it, and it is the same with any Nereid. A screen of another sort is a Web Component a Nereid serves, loaded at runtime. Status: Accepted (2026-11-08, amended 2026-12-22, 2026-12-24 and 2026-12-25).

**Status:** Accepted (2026-11-08, amended 2026-12-22, 2026-12-24, 2026-12-25 and 2026-12-27)

## Context

The portal (spec 0008, #729) is a PWA with no build and no framework: `static/index.html`, `app.js` and `app.css`, served by the `nereus-portal` Nereid on port 8081. It forwards `/v1/*` to the Nereus API (ADR 0018, the one door) and sends a Content Security Policy of `default-src 'self'`, `connect-src 'self' <issuer origin>` and `frame-ancestors 'none'`. Reefs and their Nereids extend the CLI with their own commands (ADR 0004), and Reefs are installed at runtime (ADR 0010); the portal has no such extension point, and #46 asks that "a new Controller adds screens without a portal release".

The owner asked on 2026-11-06 "microfrontends? Module? How?" (#1102, Tide in the portal; this is its step 1, #1103). Tide, the idea timeline, is the first screen that belongs to a Reef that is not the portal: the `ideas` Reef. The tabs already planned as portal features (#740 status, #750 orders, #777 threads) show the platform's own state, not a Reef's.

The Nereid's contract today is `GET /` on its controller port (8080, inside the cluster only), an object such as `{"name": "nereus-portal", "commands": []}`. Errors follow ADR 0012: what happened, the cause, how to check, how to fix, in one line per field.

## Decision

**A Reef has one screen for its kinds, the same whichever Nereids look after it** (amended 2026-12-22, #3725). Several Nereids may fulfil one Reef (ADR 0011), as k3d and vcluster do for `environment`; a screen brought by each would give the person two screens for the same objects.

- **The Reef's contract declares the screen, as data:** for each kind, the list's columns, the item's fields, the actions, the form and the words. One module of the portal's kit (ADR 0038) draws it for every Reef. The declaration holds no code and no HTML.
- **A Nereid adds nothing to the list, the forms or the actions, and changes nothing in them.**
- **An action or a field that not every Nereid supports is marked optional in the contract.** The portal does not draw an optional action for an object whose Nereid does not support it. One the contract does not mark is owed by every Nereid.
- **What two Nereids need goes into the contract**, reviewed as any change of it.
- **A person sees who looks after an object, and chooses it only when there is a choice.** With more than one Nereid, the list names each object's Nereid and filters by it, and the form asks for the Mandate, with the default already chosen. With one, neither is drawn.
- **A check refuses** a Nereid that breaks these rules, and a contract whose declared field its kind does not have.

**The declaration is `spec.screen` of the `Reef` object**, shipped as a `Reef` document in the contract's folder (`screen.yaml`), which may hold `spec.widgets` beside it ([ADR 0050](0050-reef-widgets.md)) and nothing else. `nereus reef apply` checks it against the Reef's kinds, and `GET /v1/screens` gives it, for every installed Reef, with what a contract cannot know: the Reef's icon, the Mandates that serve each kind, and the type and `required` of a form's fields, from the CRD.

- **The Reef:** `title`, `area` (its place in the menu) and `kinds`, a tab each.
- **A kind:** `kind`, `in`, `title`, `one`, `command`, `empty`, `name`, `fields`, `row`, `facts`, `states`, `form`, `createWith`, `changeWith`, `fixed`, `note`, `delete` and `pieces`. No `form`, no Create; `fixed`, no Edit; no `delete`, no Delete.
- **A field:** `id`, `path`, `label`, `as`, `none`, `options`, and for a reference `to`, `line`, `used` and `linkOnly`. It is declared once, and the row, the facts, the form and the texts name it by its `id`.
- **A path is plain keys** from `.spec`, `.status` or `.metadata.name`, with no index, filter or function. **The sorts are six:** text, reference, digest, link, time and list. A seventh needs a second Reef that asks for it.
- **A text is an object of languages**, `en` required. Only the texts of `row`, `delete` and `fixed` may hold `{id}`, and a form's `confirm` and `replaced` the value that comes and the one that goes. A line whose field has no value is not drawn. There is no other condition.
- **The portal draws alone what every kind has:** the name, owner, Mandate, Nereid, creation and state, from the common contract. `states` says only which reasons or phases mean something else for this kind.
- **What one Reef alone needs is a named piece of the portal's kit** (`pieces`), written in the portal. A contract names a piece and never brings one.
- **Reading degrades, writing stops:** a sort the portal does not know shows as text, and a form with anything it does not know is not drawn.

**The declaration grows by what the mockups of the data, network and security Reefs draw** (owner, 2026-12-24, #3786). It stays data: no Reef brings code to the portal.

- **`list`, the sixth sort:** a card with one row per element (a Table's columns, a binding's keys, a token's permissions). Three Reefs ask for it. In a form, a list or a map is one box, one element a line.
- **`name` of a kind:** the parts of its shown name, when it is not `metadata.name` alone (`vault/secret`). The command says the same name, and a delete asks for it.
- **A delete says two short sentences at most** (owner, 2026-12-24), about 20 words in each language: `nereus reef apply` refuses more.
- **`once` on a form entry:** asked at creation, shown fixed on Edit.
- **`from` on a form's choice:** its options come from a list the API gives, not only from a kind.
- **`confirm` on a form entry:** changing it asks for the object's name, with one sentence (a Domain's nameservers).
- **`createWith: command`:** Create opens the command to copy, with no form.
- **How `from` is written:** `{list: edge/endpoints, value: [reef, endpoint], line: [nereid]}`: the list `GET /v1/<list>` gives, the keys that make an item's value, joined by a slash (its name by default), and those said beside it. Only an item's own keys are read, and one with a slash inside a joined part is not offered. A contract never gives an address.
- **A form asks for no field named like a secret, or with `format: password` in the CRD:** `nereus reef apply` refuses it, and `createWith: command` is for it. A name is a guess, so `format: password` is the sure way to mark one; a reference holds a name, and is asked.
- **The portal draws alone, with nothing declared:** an opened item as one card per subject; and a refusal, as the API's list when it sends one and its sentence when not.
- **A screen never shows a namespace** (owner, 2026-12-24).
- **Two pieces of the portal's kit:** the sheet with its row of chips (a query's rows, a Trail's entries), and Compare on a Trail.
- **Left out: a delete text that depends on a count or a value.** The text says the general case, and the API's refusal says the count. A Topic's or a Queue's messages, kept or deleted by its policy, are said by a field in the text.

**A kind may say an opened item in three levels** (amended 2026-12-31, #4755; the levels are the owner's, 2026-12-30): what matters, what to do with it, the rest.

- **`sentence` on a kind:** per state, at most two sentences with `{id}`s in them, in both languages. Each is a list of wordings, and the first whose fields all have a value is said: that is its only condition. A value outside its field's options, or over 200 characters, counts as none. A kind that declares none keeps its item.
- **`commands` on a kind:** a line and a verb each, drawn as the kind's own `command` with that verb and the object's name, to copy. A contract never writes a whole command, and the verb is `get`, `list` or `join`: none that deletes or changes the object.
- **`said` on an option:** its words inside a sentence, where the label does not read on.
- **`duration` and `size`, the seventh and eighth sorts:** two Reefs keep messages for a time and up to a size, messaging and rooms.
- **`nereus reef apply` refuses** a sentence or a command that names a field its kind does not have, and a sentence that leaves out a state its kind has.

**A kind with no state says so, and no screen shows a reason code** (amended 2026-12-25, #3786).

- **`stateless: true` on a kind:** its Nereid writes no Ready condition and no phase (an Installation, a room's Session), so each object would read Pending for good. The portal offers no sort by state for it, and an object with no Ready condition, no phase and no delete under way has no state chip and no notice. An object that has one of them shows it as any other does: a delete, a gate's hold, a failure. `nereus reef apply` refuses the clause on a kind that declares `states`, reasons or phases of its own, or whose CRD has a printer column over `.status.conditions` or `.status.phase`. The clause is declared, and not computed from the object, because an object its Nereid has not looked at yet looks the same, and that one is Pending.
- **A reason is a code, so it stays in Show YAML.** The notice of an item that is not Ready says the word the contract declares in `states`, when there is one, then the Nereid's sentence. Fields does not repeat the state, which the chip says.

**A kind whose objects sit in an Environment says `in: environment`** (amended 2026-12-27, #4584), since no screen shows a namespace and two Environments may each have an object of one name.

- **The Environment is part of the object's name:** the portal lists the kind from `GET /v1/<reef>/<route>?environment=*`, shows `dev/app`, opens it at `#/<reef>/<route>/dev/app`, filters by the Environment, and deletes with `DELETE /v1/<reef>/<route>/app?environment=dev`. `environment` is a fact the portal gives, as `owner` is.
- **The API works out the namespace from the Environment's name**, and no answer of that view names it. An object in no Environment is listed as such and opened by its uid, with no action: the CLI looks after it.
- **Which kinds the API gives so, and by which route, are tables of the CLI** (`reef_screen.BY_ENVIRONMENT`, `ROUTES`), held against its routes. `nereus reef apply` refuses `in` on any other kind, and one of these without it. The portal draws the tab only when the contract and `GET /v1/screens` both say it.
- **One with no owner of its own that is asked at another's says it in `status.owner`** (amended 2026-12-28, #3741): a Reader is asked at its Topic's owner and a Writer at its Queue's, so the API gives that owner in this view alone, and the portal asks can-i there before it draws Delete.

**A kind that allows several Environments lists them by name** (amended 2026-12-29, #3743): a Vault is in none, and what it stores is `spec.allowedNamespaces`.

- **`?environment=*` gives and takes `spec.allowedEnvironments`** on the same routes. The API works out the namespaces, and an Environment the person may not get is refused as one that does not exist.
- **What it allows beside those is said by no name:** `status.allowsPlatform` for the place Nereus runs in, and `status.allowsOthers` for the rest. A write keeps both, so an Edit takes away only what the person saw.
- **An Edit says the list it was made from**, in `readEnvironments` beside `spec`. Another list now is a 409, so what somebody took away does not come back with an old form. A file applied says none, and what it lists is what holds.
- **A write that would leave the list empty is refused**, since a Vault with none allows the place Nereus runs in. A new one with none has that default, and its screen says so.
- **Such a kind has no form of its contract**, and takes only a piece that knows its objects by their Environment: `give`, which creates and changes a Workload's binding (amended 2026-12-27, #4599). What the piece has no form for is changed with the CLI.

**A new object's owner is the place chosen in the portal's bar** (amended 2026-12-25, #3786), the active Project or else the Organization: a form that names `owner` shows it fixed and sends it, and the portal asks can-i there before it draws Create. A form that does not name it leaves the owner to the API.

- **A form writes an object by the name its list gives**, as Delete does, but for a create of the two sorts below; a kind whose route takes more than that name has no form.
- **A Build created with no name is made by a `POST` of its spec alone on its list, and the API names it** (amended 2026-12-25, #3724, as the next one). With a name typed it is written at that name, as any other. Which kinds the API names is a table of the CLI held against the API's routes (`NAMED_BY_API`, `nameless` in `GET /v1/screens`), never a key of the contract.
- **A kind whose name is an id** (ADR 0039, an object's name is an id and its NAME is unique under its owner) **is made by a `POST` of its NAME and its spec on its list, never by a write at a name** (amended 2026-12-25, #3724; made on the owner's general approval of ADRs for that night, and shown to the owner the next morning). The API says which kinds these are (`identified` in `GET /v1/screens`, from the CRD), gives the id and refuses a NAME its owner already has. Edit and Delete go by the id, so one made before ids has neither and its screen names the command instead; the screen's title and the name a Delete asks for are the NAME, and no form field writes it.
- **A kind made from a whole document has a form of one box** (amended 2026-12-26, #3737; made on the owner's general approval of ADRs for that night, and shown to the owner the next morning): the form entry `document`, for a data Product's contract. The API reads the pasted text and takes the name, the owner and the spec from it, and the page parses nothing. Edit starts from the text the API gives back, made from what it keeps, so a comment is not in it. A change that takes something away is said by the API's dry run (`takesAway`), and the form then asks for the name.
- **A kind's contract may say two more things of its writes** (the same amendment of 2026-12-25): `applyWith: kind`, when the file the portal shows, an Edit's or that of a kind created by a file (`createWith: file`), is taken by the kind's own `apply` and not by the Reef's, which is the line the portal then shows; and `apiWrites`, the fields of the spec that the API writes on a new object when nobody gives them (required ones, never the owner, and `.spec.mandate`), which a form need not ask for, may leave empty when it asks, and, for the Mandate, never asks.
- **A kind the API only changes has an Edit and no Create** (amended 2026-12-29, #4075; the owner approved the mockup of the Installation's Edit that day): the Installation, whose `PUT` takes the fields named, keeps the others and never makes one. Which kinds these are is a table of the CLI held against the API's routes (`CHANGED`, `changes` in `GET /v1/screens`), never a key of the contract. An Edit sends the changed fields alone, and its command is the contract's `changeWith` with a flag per field, since no `apply` takes the file. A change that asks for the name goes first as a dry run, so a refusal comes before the question and the page holds no rule of a value. Its confirmation says the value that comes (`confirm`), or that none does (`cleared`), then the one that goes (`replaced`); `note` says on the item what an Edit does not change.
- **With "All Projects" in the bar** (owner, 2026-12-25), Create makes the object the Organization's, and the form's Owner line says so. Who may not create at the Organization sees no Create until a Project is chosen.

**An installed Reef that declares no screen is still in the menu**: its page says so in one generic text, the same for every Reef, with the command `nereus <reef> --help`.

- **What a screen says when there is nothing to work with** (owner, 2026-12-24), one short sentence each: a Reef with no screen, to use the CLI; a kind nothing looks after, a notice over its objects and no Create; a kind the person may not list, that they have no access, never that it is empty. A Reef not installed has no state: its old links get the portal's page for an address that does not exist.

**A screen that is not a list of kinds is a Web Component a Nereid serves**, as Tide is; the rest of this decision is about those. It never replaces the screen of the Reef's kinds. The options weighed:

| Option | What it is | Fits | Against |
|---|---|---|---|
| Module of the portal | One more tab in `controllers/nereus-portal/static/` | The fastest first slice | Every capability needs a portal release; the portal grows to know every Reef, the opposite of ADR 0004, ADR 0010 and #46 |
| **Microfrontend at runtime, Web Components** | The Reef's Nereid serves an ES module that defines a custom element; its contract names it; the portal loads it when the Reef is installed | Mirrors ADR 0004 for the portal; no build and no framework, like the portal; same origin, so the CSP stays `'self'` | A small contract to design and keep stable |
| Module Federation | Webpack or Rspack federated bundles | Mature for big SPA teams | Needs a build and a shared runtime; the portal has neither |
| single-spa | A root config that mounts apps | Framework-agnostic | A second router and lifecycle on top of a 200-line app |
| iframe | The Nereid serves a whole page, framed | Strong isolation | Breaks the PWA's theme, language and sign-in; `frame-ancestors 'none'` today |
| Backstage plugin | The `wasp-idp` path (#30) | Ecosystem | A Backstage instance the portal does not have |

**The contract gains a `screens` list**, versioned by a `contractVersion` field (an integer, `1` with this ADR; a Nereid with no `contractVersion` serves no screen). Each entry has exactly these fields; an unknown field makes the entry ignored, never half-loaded:

```json
{
  "name": "doris",
  "commands": [],
  "contractVersion": 1,
  "screens": [
    {"tab": "Tide", "element": "nereus-tide", "module": "tide.js", "icon": "waves"}
  ],
  "assets": ["tide.css"],
  "uiPort": 8082
}
```

- `tab`: the label of the tab. `element`: the custom element's tag name, which must start with `nereus-` and contain a hyphen. `module`: a file name of the Nereid's `ui/` folder, no slash and no dot segment, ending in `.js`. `icon`: the name of an icon the portal already has, else the Reef's own icon (below), else a default.
- The portal's Nereid reads the screens from each Nereid's `status.screens` (the SDK copies the contract's list there, so the cluster holds one list and the API reads what Nereids publish, ADR 0018), and the portal asks the API for them (`GET /v1/screens`, built in #1105). A tab shows only while its Reef is installed.

**The portal's Nereid forwards `/reefs/<reef>/ui/<file>`, not the API** (the open point of #1103, decided as recommended). The forward serves static files only, from an allow-list built from the contracts: `GET` only, a file that some `screens` entry names (`module`) or that sits in the Nereid's `ui/` folder and is listed by the same contract in `assets` (an optional list of file names, such as a stylesheet or an icon), no query, no dot segment, backslash or percent-encoded slash (the check `/v1` already has). It forwards to the Reef's Nereid on its controller port, `GET /ui/<file>`, which answers only files it listed in the contract; anything else is 404. A Nereid may serve `ui/` on a port of its own instead, named by the contract's optional `uiPort` (an integer from 1024 to 65535, copied to its status like `screens`; #1108), so a NetworkPolicy opens that port to the portal's pods without opening the Nereid's data, since it holds a port, not a path; the forward then targets that port. Same origin, so the CSP stays `'self'` and no header is relaxed. The API does not carry code: it carries data.

**The element's interface.** The portal creates the element with `document.createElement(element)` after `import("/reefs/<reef>/ui/<module>")` and sets, as properties and never as globals:

- `api`: an object with `get(path)`, `post(path, body)` and `delete(path)`, each a `fetch` bound to `/v1` with the person's token; the token itself is never given. A path outside `/v1` is refused.
- `lang`: `pt-BR` or `en`, set again when the person switches the language.
- The theme as the Material 3 system tokens the portal defines on `:root` (`--md-sys-color-*`, `--md-sys-shape-*`, with the portal's type scale), which cross the shadow boundary, and the portal's kit of pieces built on them, whose URL the portal sets as `kit` (`/kit.css`, versioned with the portal) for the element to link first in its shadow root (rewritten 2026-12-05, [ADR 0038](0038-portal-bar-and-kit.md), the portal owns the bar and a kit of pieces): the contract is the tokens and the kit, replacing the seven `--nereus-*` properties of 2026-11-08. A colour in the element's own stylesheet is only the fallback of a `var(--md-sys-*, ...)`; the palette follows the portal's theme. The attribute `theme` (`light` or `dark`) says which palette shows (amended 2026-11-27, #2357): the person chooses automatic, light or dark in the portal, a media query inside the element cannot see that choice, so a screen styles its own dark colours under `:host([theme="dark"])`, never `prefers-color-scheme`. The portal sets it on creation and again on every change (a choice, or the device's scheme while automatic).
- The element owns its **shadow DOM** (mode `open`) and its styles; the portal's CSS does not reach it.
- The element reads and writes data **only through `/v1`** (ADR 0018), never from the screen to the Nereid directly: `connect-src` has no other origin, so the browser enforces it.
- It dispatches `nereus-error` (a `CustomEvent` whose `detail` has the ADR 0012 fields `message`, `cause`, `check` and `fix`) when it cannot work, and the portal shows that line in the tab. It sets no route or history of its own, and draws no bar: the portal sets `appBar` to `true` when it owns the top app bar, and a screen that opens one item dispatches `nereus-heading` (a `CustomEvent` whose `detail` is `{title, back}`, `bubbles` and `composed`; a `title` of `null` gives the bar back), so the portal shows that title and a back arrow and calls the element's `back()` on the arrow (#2730, ADR 0038; additive: `contractVersion` stays).
- It may dispatch `nereus-focus` (a `CustomEvent` whose `detail.focused` is `true` or `false`) when it shows one item and when it goes back to its list (#1761): while focused, the portal hides its mark, its language switch and its tab bar, and the screen takes the whole view, as a phone app hides its tabs inside a detail.
- It may dispatch `nereus-signin` (a `CustomEvent` whose `detail.resume` is a small JSON value, at most 1 KB) when a call still answers 401 after the portal's renewal, the sign-in having ended (#1910): the portal signs in again by a full redirect and, back, opens that screen at once and sets its `resume` property to that value before `api`, so the screen reopens where it was.
- It may dispatch `nereus-subscribe` (a `CustomEvent` whose `detail` is an empty object, `bubbles` and `composed`) when the person asks, by a tap, to be notified, never on a page load (amended 2026-12-03, #2218, additive: `contractVersion` stays): the portal's listener runs the same subscribe as its notifications switch (#2149) and, synchronously, sets `event.detail.done` to a Promise that resolves to `granted`, `denied`, `default` (the prompt was closed with no answer), `unsupported` (the browser cannot push), `not-set-up` (the portal has no push key yet), `install-first` (iOS in the browser: add the portal to the home screen first) or `failed`. The screen shows what each result means in its own words; when `detail.done` is absent after the dispatch (an older portal), it hides the offer. The Approvals screen uses it for the line under My requests, "Notify me when it is decided" (ADR 0031).
- It may dispatch `nereus-device` (a `CustomEvent` whose `detail.action` is `state` or `unsubscribe`, `bubbles` and `composed`) to learn about this device and, with `unsubscribe`, to turn its notifications off (amended 2026-12-04, #2662, additive: `contractVersion` stays): the portal's listener, as for `nereus-subscribe`, sets `event.detail.done` synchronously to a Promise that never rejects and resolves to `{state, name}`: `state` is the state of the portal's notifications switch (`on`, `off`, `denied`, `unsupported`, `not-set-up` or `install-first`) and `name` the Subscription this device holds, or `null`. The browser's permission and the Subscription's name are the portal's, so a screen never reads them; the Devices screen of the notifications reef (#2662) tells this device's card from the others with it, and the Approvals screen's banner ("Decide from the lock screen next time") shows while the state is not `on`. When `detail.done` is absent after the dispatch (an older portal), the screen shows no switch and no banner.
- It may dispatch `nereus-count` (a `CustomEvent` whose `detail.count` is a whole number from 0, `bubbles` and `composed`) to say how many items wait for the person on that screen (amended 2026-12-04, #2666, additive: `contractVersion` stays): the portal draws it as a small red number on the screen's destination in the navigation (hidden at zero, popping when it changes) and the total of every screen on the installed app's icon through the Badging API, with the page title as the fallback where the browser has none. A value that is not a whole number from 0 is ignored. The portal mounts the Approvals screen (the one in its `COUNTING` list) hidden at start, so the number shows before the person opens it, and that screen keeps reading its decidable list every 30 seconds while hidden. The switch "Count on Approvals" is kept by the portal in this browser (localStorage, per device) and reached by the Devices screen through `nereus-device` (`detail.action` `count-on` or `count-off`; the answer carries `count`, a boolean, absent on an older portal, which then shows no switch); off hides the numbers and clears the badge. The service worker raises the badge when a push of kind `decision` arrives, to the push's `count` when it carries one, else with the Badging API's no-number form (never a guessed number), unless the switch is off. A screen never reads the portal's storage and the portal never reads a reef's API for this.
- It may listen for `nereus-screen-shown` (a `CustomEvent` with no detail that does not bubble, dispatched by the portal on the screen's element when its panel goes from hidden to shown again; amended 2026-12-05, #2728, additive: `contractVersion` stays): a screen that keeps a list reads it again then, so what changed while the tab was hidden shows with no reload. It is sent only on that change, never on the first mount (the screen reads when it gets `api`), never when a navigation leaves the panel shown. A screen may also read again when the page becomes visible (`visibilitychange`, a phone back from the background).

**Each Reef has its own icon** (#1773, amended 2026-11-24): its Nereid's image declares it in the label `<API_GROUP>/icon`, next to `/reef`, `/requires` and `/nereid`, as the name of an icon of the portal's set (Material Symbols, filled, an underscore written as a hyphen: `inventory-2`), checked as a screen's `icon` is. A label, not a field of the contract: every Nereid's image has labels, while only some publish a contract, and a Reef with no screen (`metrics`, `release`) still needs an icon for its status rows. `nereus nereid apply` copies the label to the Nereid's `spec.icon`, leaving a bad name out; `GET /v1/status` gives each row its Reef's icon (the first Nereid by name whose first Reef it is, then one that serves it next to its own), and core and the Reefs the API keeps (`tenancy`, `teams`) get theirs from the CLI, having no image; `GET /v1/screens` gives a screen with no `icon` of its own its Reef's; `nereus reef get` prints it. The portal draws a row's icon, else its Reef's screen's (an older API), else the default; a name it does not have draws the default too. A Reef's own SVG, served by its Nereid, is a later decision (#2206).

**When a module fails to load** (a 404, a syntax error, a `customElements.define` that throws, the element never defined within 10 seconds, or a `nereus-error`), the tab shows the error line of ADR 0012, with the Reef and the file named, and the rest of the portal keeps working. The portal never retries on its own; the person reloads the tab.

**The portal's built-in tabs (#740, #750, #777) stay modules of the portal**: they are the platform's own, not a Reef's, and need no contract.

**Tide is the first consumer**: the `ideas` Reef's Nereid `doris` serves `tide.js`, which defines `<nereus-tide>`, and reads its notes from `GET /v1/ideas/notes` (#1107). It proves the extension point against a real screen, not an abstract one.

## Amendment (2026-12-27): a form asks for an Environment and a Workload, never a namespace

**Status of this amendment:** Accepted (2026-12-28; proposed 2026-12-27, #4585). The owner approved the mockup `docs/specs/portal-pattern/workload-secrets.html` on 2026-12-27.

- **A kind whose objects belong to an Environment says `in: environment`.** The portal draws the Environment as it draws the owner: nothing declares a field for a namespace.
- **Its list and item:** each row starts with the Environment, and the list filters by it. The item says it as a fact that leads to the Environment.
- **Its form asks once,** and Edit shows it fixed. Each Environment the person may list is a choice, with its state on the line under its name.
- **A kind given to a Workload also declares a `reference` field `to: catalog/workloads`** (#4589). The form asks the Workload first, then one Environment it is delivered to.
- **A choice that cannot be taken shows, disabled,** with its reason: an Environment still being made, being deleted, or unable to receive secrets yet.
- **With nothing to choose,** the form says so in one sentence.
- **A Token also offers "The platform",** chosen from the start.

Open: how a contract says that a kind offers "The platform".

*Rewritten 2026-12-27 from #4585 (a form asks for an Environment and a Workload); raw data in `gdrive:#pontos/raw/2026-12-27/`.*

## Prior art

- **Custom Elements and Shadow DOM** ([WHATWG HTML Standard, custom elements](https://html.spec.whatwg.org/multipage/custom-elements.html)): the browser's own component model, with no library; the contract is one tag name and one module.
- **Backstage's frontend plugins** ([backstage.io](https://backstage.io/docs/frontend-system/)): the portal loads a plugin's UI at runtime; Nereus keeps the idea and drops the build and the framework.
- **Module Federation** ([module-federation.io](https://module-federation.io/)) and **single-spa** ([single-spa.js.org](https://single-spa.js.org/)): the microfrontend patterns weighed above; the pattern is the same (an independent team ships a screen), the mechanism here is the platform's.
- **Micro Frontends** ([micro-frontends.org](https://micro-frontends.org/), Cam Jackson on martinfowler.com): the case for Web Components as the integration contract between a shell and its parts.

## Consequences

- The same contract carries a Reef's MCP tools (ADR 0029, a `tools` list read with `contractVersion` `2` or `3`), served by the Nereus API at `/mcp`.
- A Nereid added to a Reef, or put in another's place, changes no screen, and a Nereid written by someone else has no screen to write.
- The screen of a Reef's kinds brings no code of a Nereid into the portal's origin.
- The module that draws the screens is the portal's: a sort of field it does not know needs a portal release.
- A Reef adds a screen with no portal release: install the Reef and its Nereid, and the tab appears.
- The Nereid SDK and `templates/nereid` learn the `screens`, `assets` and `contractVersion` fields and serve `ui/` (#1105 builds the portal's side and the SDK's).
- The portal's Nereid gains a read of the Nereids' status and a forward to another Nereid's controller port; its admission policy and Role change in the same issue. A `screens` entry cannot make the portal fetch anything outside the allow-list.
- A Reef's screen runs code in the portal's origin, with the person's token reachable through `api`. Installing a Reef is therefore trusting its code as the portal's own (OWASP A08); the allow-list and the `'self'` CSP limit where it can reach, not what it does with the data it may read. A signed module is a later decision.
- The contract is versioned: a change that breaks an element's interface raises `contractVersion`, and the portal loads only the versions it knows, with the ADR 0012 line for the others.
- Until v1.0.0 this ADR is rewritten in place when the decision changes (ADR 0001).

## Origin

Decided as a recommendation on 2026-11-06 and 2026-11-08 in #1102 and #1103, from the owner's question about microfrontends; raw data in `#pontos/raw/2026-11-06/` (Drive) for the voice session of that day. The Reef's own icon was approved by the owner on 2026-11-24 in #1773, after #1838 gave the portal its icon set. One screen for a Reef's kinds, whichever its Nereids, was decided by the owner on 2026-12-22, reviewing the mockup of #3725. The declaration's fields, `spec.screen` of the `Reef`, were decided by the owner on 2026-12-24 in #3786, with the first screen drawn from them (the scm Reef's Mirrors).

## Open questions

- **What only one Nereid has to show about an object** (owner, 2026-12-22): decided when the first use case appears. Until then the portal shows only what the Reef's contract declares, and such a value is read with the CLI or in the object's YAML.
- Signing the modules a Nereid serves, so the portal loads only code a Mandate approved.
- Whether a screen may offer a command to the CLI as well, as ADR 0004 does for commands.
- Isolating a Reef's screen from the portal's origin (a sandboxed iframe or an origin of its own, with a narrow API over `postMessage`), so its code cannot reach the person's token; until then the portal keeps the browser's own `fetch` before any Reef module loads, and its forward follows no redirect and sets each file's type from its extension (#1105).

*Rewritten 2026-12-05 from #2708 (ADR 0022's theme line follows ADR 0038, the portal owns the bar and a kit of pieces); raw data in `gdrive:#pontos/raw/`.*

*Rewritten 2026-12-22 from #3725 (the screen of a Reef's kinds belongs to the Reef); raw data in `gdrive:#pontos/raw/2026-12-22/`.*

*Rewritten 2026-12-24 from #3786 (the declaration is `spec.screen` of the `Reef`); raw data in `gdrive:#pontos/raw/2026-12-24/`.*
