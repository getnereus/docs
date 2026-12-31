"""The NDS's data table (#4688, nds/components/data-table) on the site the docs build publishes: the entry's page draws the states of
its ticked rows, one, several and one that is gone, on a phone's width and a desktop's, in both themes. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


opened = load("nds_live_pieces", HERE / "test_nds_live_pieces_browser.py").opened
STATES = {
  "ready": ("60 roles · Tick rows to act on them", 0, ["New role"]),
  "more": ("60 roles · Tick rows to act on them", 0, ["More", "New role"]),
  "one-selected": ("1 selected", 1, ["Clear selection", "Delete"]),
  "many-selected": ("3 selected · 2 of 3 can be deleted", 3, ["Clear selection", "Delete 2 roles"]),
  "gone-selected": ("2 selected · 1 no longer exists", 1, ["Clear selection", "Delete"]),
  "filtered": ("5 of 60 roles · Tick rows to act on them", 0, ["Clear filters", "New role"]),
  "filter-open": ("20 of 60 roles · Tick rows to act on them", 0, ["Clear filters", "New role"]),
}


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [390, 1100])
def test_each_state_of_the_ticked_rows_is_on_the_entry_s_page(opened, width, theme):
  from playwright.sync_api import expect
  page = opened("data-table", width=width, theme=theme)
  for state, (said, ticked, buttons) in STATES.items():
    part = page.locator(f'[data-nds-state="{state}"]')
    expect(part.locator(".nk-data-table-strip [role=status]")).to_have_text(said)
    expect(part.locator("tbody input:checked")).to_have_count(ticked)
    expect(part.locator("tr[data-ticked]")).to_have_count(ticked)
    expect(part.locator(".nk-data-table-strip button:visible")).to_have_text(buttons)
  # The strip stays inside its card, whatever its width.
  page.wait_for_function("() => [...document.querySelectorAll('.nk-data-table-strip')].every((each) => each.clientWidth > 0 && each.scrollWidth <= each.clientWidth)")
  box = page.get_by_role("dialog", name="Filter by From")
  expect(box.locator("label")).to_have_text(["Created here", "The platform"])
  expect(box.locator("input:checked")).to_have_count(1)


def test_a_row_s_checkbox_is_named_by_its_first_column_not_by_its_id(opened):
  from playwright.sync_api import expect
  page = opened("data-table", width=1100)
  page.evaluate("""async () => {
    const { dataTable } = await import("/controllers/nereus-portal/static/data-table.js");
    const table = dataTable(document, {
      kind: "room", lang: () => "en", idOf: (each) => each.uid, hrefOf: () => "#", act: () => {},
      columns: [{ id: "name", label: () => "Name", value: (each) => each.name }], things: (n) => `${n} rooms`, select: { acts: () => ({}) },
    });
    document.querySelector(".nds-demo").replaceChildren(table.node);
    table.draw({ items: [{ uid: "0b1c-77", name: "payments" }], label: "Rooms", empty: "" });
  }""")
  expect(page.get_by_role("checkbox", name="Select payments", exact=True)).to_be_visible()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_entry_shows_the_fixed_rows_loaded_loading_with_zebra_rows_and_with_ticked_ones(opened, theme):
  """The tones of #4754, told apart in each state; test_data_table_fixed_rows_browser.py has what the owner chose, in the portal."""
  from playwright.sync_api import expect
  page = opened("data-table", width=1100, theme=theme)
  grounds = {}
  for state in ("ready", "loading", "zebra", "many-selected"):
    part = page.locator(f'[data-nds-state="{state}"]')
    expect(part.locator(".nk-data-table-foot")).to_be_visible()
    grounds[state] = part.evaluate("""(part) => {
      const of = (at) => getComputedStyle(part.querySelector(at)).backgroundColor;
      return { strip: of(".nk-data-table-strip"), foot: of(".nk-data-table-foot"), head: of("thead th"), row: part.querySelector("tbody tr:nth-child(4)") && of("tbody tr:nth-child(4)"), plain: part.querySelector("tbody tr:nth-child(3)") && of("tbody tr:nth-child(3)") };
    }""")
  assert grounds["ready"] == grounds["loading"] | {each: grounds["ready"][each] for each in ("row", "plain")}
  for state in ("ready", "loading"):
    assert grounds[state]["strip"] == grounds[state]["foot"] != grounds[state]["head"], grounds
  for state in ("zebra", "many-selected"):
    assert grounds[state]["foot"] == grounds["ready"]["foot"] != grounds[state]["strip"], grounds
  assert len({grounds["zebra"]["row"], grounds["zebra"]["foot"], grounds["zebra"]["head"], grounds["zebra"]["plain"]}) == 4, grounds
