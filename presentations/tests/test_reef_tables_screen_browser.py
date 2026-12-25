"""The tables Reef's Tables in the real portal (#3738), drawn by static/reef-screen.js from the declaration this repository ships
(reefs/tables/screen.yaml), on the stand-in of test_reef_data_screen_browser.py: the list with its states, an opened Table with its
columns, where it lives, what it points at and why it is not Ready, and Delete, which the API refuses for one that holds rows; who may
not delete sees none of it; a read that fails and a delete that is refused say why. Its rows wait for #4051. At 390 x 844, 412 x 640
and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of
each step. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


data = load("reef_data_screen_browser", HERE / "test_reef_data_screen_browser.py")
deletes, baseline, lists, lists_page = data.deletes, data.baseline, data.lists, data.lists_page
PHONE, SHORT, DESKTOP, SIZES, SCREEN_AT, CORE = data.PHONE, data.SHORT, data.DESKTOP, data.SIZES, data.SCREEN_AT, data.CORE
AT = "tables/tables"
NAMES = [each["metadata"]["name"] for each in data.TABLES]
STATES = ["Ready", "Failed", "Ready", "Pending", "Deleting", "Provisioning"]
# The API's own words (cli/src/nereus/tables_service.py, not_empty), with the lines that name the command.
HAS_ROWS = "tables/tables/check-runs holds 1204 rows at this moment, and a delete loses them and any that land before it."
UNCOUNTED = "tables/tables/check-runs holds rows, how many its Nereid could not say, and a delete loses them all."


def not_empty(said, rows):
  fix = "\n  To delete it with its rows, give its name:\n  nereus tables table delete check-runs --confirm check-runs\n  Nothing was changed."
  return 409, {"error": {"code": "TableNotEmpty", "message": said + fix, "rows": rows}}


@pytest.mark.parametrize("size", SIZES)
def test_the_tables_are_listed_with_their_states_their_product_and_their_database(lists_page, size):
  opened, expect = lists_page
  page, _ = data.opened_at(opened, size, AT)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(STATES)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["nereus-checks · checks", "nereus-checks", "nereus-checks · checks", "lake-runs", "lake-trial · checks", "shop-orders"])
  # What is still being made has the tone of what is on its way, never a failure's.
  ready, failed, _, pending, _, making = [data.colour(chip) for chip in chips.all()]
  assert len({failed, pending, ready}) == 3 and making == pending
  deletes.shot(page, "tables", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_table_says_its_columns_where_it_lives_and_what_it_is_of(lists_page, size):
  opened, expect = lists_page
  page, _ = data.opened_at(opened, size, AT, "check-runs")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Product", "Lives in", "Table"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["nereus-checks", "checks", "check_runs"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Product", "Table", "Contract version", "Engine", "Lives in", "Owner", "Mandate", "Created", "State"])
  expect(screen.locator(".nk-about dd")).to_have_text(
    ["check-runs", "nereus-checks", "check_runs", "2.0.0", "postgres", "checks", f"project/{CORE['id']}", "panope", re.compile("Dec 1, 2026"), "Provisioned"])
  columns = screen.locator(".nk-card", has_text=re.compile("^Columns"))
  expect(columns.locator(".nk-card-title")).to_have_text("Columns3")
  expect(columns.locator("li")).to_have_text(["run_idstring · internal · The run's own id.", "actorstring · personal · actor", "duration_secondsnumber · internal"])
  points = screen.locator(".nk-card", has_text="Points at").locator(".nk-row")
  expect(points).to_have_text(["product/nereus-checksIts contract gives the columns", re.compile("checksWhere its rows live$"), "panopeThe Nereid that looks after it"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  data.no_namespace(page, expect)
  deletes.shot(page, "table", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "table-end", size)
  points.first.click()
  expect(page).to_have_url(re.compile("#/data/products/nereus-checks$"))


@pytest.mark.parametrize("name, tone, words, lives", [
  ("check-runs-2", "error", f"ProvisioningFailed. {data.TAKEN}", "Nowhere yet"),
  ("orders", "neutral", f"Provisioning. {data.MAKING}", "Nowhere yet"),
  ("old-runs", "neutral", f"TableNotEmpty. {data.HOLDS}", "checks"),
])
@pytest.mark.parametrize("size", SIZES)
def test_a_table_that_is_not_ready_says_why(lists_page, size, name, tone, words, lives):
  opened, expect = lists_page
  page, _ = data.opened_at(opened, size, AT, name)
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text(STATES[NAMES.index(name)])
  expect(screen.locator(".nk-facts dd").nth(1)).to_have_text(lives)
  if name == "old-runs":
    expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  data.no_namespace(page, expect)
  deletes.shot(page, f"table-{name}", size)


def test_a_changed_table_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, DESKTOP, AT, "check-runs")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = stand.one(AT, "check-runs")
  changed["spec"]["schema"].append({"name": "budget", "logicalType": "number", "classification": "internal"})
  changed["metadata"]["generation"] = 2
  data.read_again(page)
  expect(chip).to_have_text("Pending")
  changed["status"]["observedGeneration"] = 2
  data.read_again(page)
  expect(chip).to_have_text("Ready")


@pytest.mark.parametrize("size", SIZES)
def test_delete_says_that_only_a_table_with_no_rows_goes(lists_page, size):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, size, AT, "check-steps")
  assert stand.asked[-1] == {"verb": "delete", "reef": "tables", "kinds": "tables", "owner": CORE}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete check-steps?")
  expect(box.locator(".project-delete-text")).to_have_text("Only a table with no rows is deleted here. This cannot be undone.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-table", size)
  deletes.confirm(page, "check-steps")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text("check-steps deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES if each != "check-steps"])
  # The name typed is the portal's own question: the API is never told that the rows may go.
  assert stand.sent == ["tables/tables/check-steps"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  (not_empty(HAS_ROWS, 1204), HAS_ROWS),
  (not_empty(UNCOUNTED, None), UNCOUNTED),
  (data.FORBIDDEN, "You may not delete check-runs: ask an administrator."),
  ((503, {"error": {"code": "NereidUnavailable", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The API could not be reached: check the connection and try again."),
], ids=["rows", "uncounted", "forbidden", "failed", "unreachable"])
def test_a_delete_that_is_refused_says_why_and_the_table_stays(lists_page, request, size, held, words):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, size, AT, "check-runs", held=held)
  deletes.press(page)
  deletes.confirm(page, "check-runs")
  box = page.locator(deletes.DIALOG)
  expect(box).to_contain_text(words)
  expect(box).not_to_contain_text("raw words")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"refused-{request.node.callspec.id.split('-')[0]}", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("check-runs")
  assert len(stand.items[AT]) == len(NAMES)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, size, AT, "check-runs", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["nereus-checks", "checks", "check_runs"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = data.opened_at(opened, DESKTOP, AT, "check-runs", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, size, AT, reads={AT: (503, {"error": {"code": "ReefMissing", "message": "no"}})})
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The tables could not be read")
  deletes.shot(page, "failed-tables", size)
  stand.reads[AT] = data.FORBIDDEN
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Tables here.")
  stand.reads[AT] = (200, {"items": []})
  data.read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("A table is where the records of one table of a data product live.")
  deletes.shot(page, "empty-tables", size)
  del stand.reads[AT]
  data.read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = data.opened_at(opened, size, AT, "check-runs")
  data.in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Produto", "Fica em", "Tabela"])
  expect(screen.get_by_placeholder("Filtrar Tabelas", exact=True)).to_have_count(1)
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Produto", "Tabela", "Versão do contrato", "Engine", "Fica em", "Dono", "Mandate", "Criação", "Estado"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Falhou", "Pronto", "Pendente", "Apagando", "Em preparo"])
  expect(screen.locator(".nk-card", has_text=re.compile("^Colunas")).locator(".nk-card-title")).to_have_text("Colunas3")
  points = screen.locator(".nk-subjects-side .nk-row")
  expect(points.nth(0)).to_have_text("produto/nereus-checksO contrato dele dá as colunas")
  expect(points.nth(1)).to_have_text(re.compile("checksOnde ficam as linhas dela$"))
  deletes.shot(page, "table-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Só uma tabela sem linhas é apagada aqui. Isso não pode ser desfeito.")
  deletes.fits(page, expect, box)
  box.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/tables/tables/orders'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["shop-orders", "Ainda em lugar nenhum", "orders"])
  stand.reads[AT] = (200, {"items": []})
  data.read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Uma tabela guarda os registros de uma tabela de um produto de dados.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "check-runs"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  opened, _ = lists_page
  page, _ = data.opened_at(opened, size, AT, name, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-tables-item" if name else "reef-tables", size, scheme))
