"""Copies the portal mockup v2 and draws #3300's deploy state on the Environment's Serves card."""
import pathlib
import sys

source, target = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
page = source.read_text()


def swap(old: str, new: str) -> None:
  global page
  if page.count(old) != 1:
    sys.exit(f"not exactly once: {old[:80]}")
  page = page.replace(old, new)


swap("<title>Portal mockup v2</title>", "<title>Environment deployers</title>")
swap('screen: "teams", tabOf', 'screen: "envs", tabOf')
swap("psel: null, sel: null,", "psel: null, sel: \"web-staging\",")
swap("open: false, pstack", "open: true, pstack")
swap('proj: "reefs", recent', 'proj: "website", recent')
swap('owner: ["cli", "website"], phase: "Ready", expires: "7d", mandate: "vcluster" }',
     'owner: ["cli", "website"], phase: "Ready", expires: "7d", mandate: "vcluster", deploy: { cli: "missing" } }')
swap('owner: ["nereus", "website", "project-1"], phase: "Ready", expires: "Never", mandate: "k3d" }',
     'owner: ["nereus", "website", "project-1"], phase: "Ready", expires: "Never", mandate: "k3d", deploy: { "project-1": "removed" } }')
swap(".tag.quiet {", ".tag.ok { background: transparent; border: 1px solid var(--ok); color: var(--ok); font-weight: 500; }\n"
     ".dr.sv .ends { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px; }\n"
     ".dr.sv .ends .tag { margin-left: 0; }\n"
     ".warn-box .text-btn { display: block; margin-top: 8px; }\n.tag.quiet {")
# Each served row ends with whether the Project's team may deploy here.
swap("""${x === S.proj ? '<span class="tag">active</span>' : "<span></span>"}</div>`).join("")}</div>`;""",
     """<span class="ends">${x === S.proj ? '<span class="tag">active</span>' : ""}${deployTag(e, x)}</span></div>`).join("")}</div>`;""")
swap("""return `<section class="card"><div class="card-h"><h3 class="card-t">Serves · ${plural(n, "Project")}</h3><button class="text-btn" data-act="openEdit" data-id="${e.name}">Edit</button></div>${rows}${more}<p class="d-rule">Only the Projects it names: a sub-project is served only when it is named too.</p></section>`;""",
     """const missing = e.owner.filter((x) => (e.deploy || {})[x] === "missing");
  const warn = missing.length ? `<div class="warn-box"><b>${plural(missing.length, "Project")} served cannot deploy here yet:</b> the team ${missing.join(", ")} does not exist. Once it does, Bind again gives it the right to deploy.<button class="text-btn" data-act="bindAgain" data-id="${e.name}">Bind again</button></div>` : "";
  return `<section class="card"><div class="card-h"><h3 class="card-t">Serves · ${plural(n, "Project")}</h3><button class="text-btn" data-act="openEdit" data-id="${e.name}">Edit</button></div>${warn}${rows}${more}<p class="d-rule">Only the Projects it names: a sub-project is served only when it is named too. <b>Deploys</b>: the Project's team may deploy here, and nothing else (the role environment-deployer, a binding on this Environment).</p></section>`;""")
swap("function servesCard(e) {", """const DEPLOY = {
  bound: ['ok', 'Deploys', "its team may deploy here"],
  missing: ['warn', "Can't deploy", "served, not bound: the team does not exist yet"],
  removed: ['quiet', 'Removed', "the right to deploy was removed by hand; not given again while it stays served"]
};
const deployTag = (e, x) => { const [tone, label, why] = DEPLOY[(e.deploy || {})[x] || "bound"];
  return `<span class="tag ${tone}" title="${why}">${label}</span>`; };
function servesCard(e) {""")
swap("""    case "servesAll": """, """    case "bindAgain": { const e = ENVS.find((x) => x.name === id); delete e.deploy.cli; snack("Bound: cli's team may deploy into " + id); break; }
    case "servesAll": """)
target.write_text(page)
print(target)
