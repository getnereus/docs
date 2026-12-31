"""A data table's filters, one per column (#4767, static/column-filter.js), as a person uses them: the icon beside a header's sort, the box it opens and
what is typed or ticked in it. table is the table's own locator, so a screen's test says which one."""
import re

BOX = ".nk-data-table-box"


def icon(table, column):
  """The button of a column's filter: its name says the column, and what it filters by now."""
  return table.get_by_role("button", name=re.compile(rf"^(Filter by|Filtrar por) {re.escape(column)}(,|$)"))


def box(table):
  return table.page.locator(BOX)


def typed(table, column, text):
  """Types a column's filter, no text for none, and closes its box."""
  icon(table, column).click()
  box(table).get_by_role("textbox").fill(text)
  box(table).get_by_role("textbox").press("Enter")


def ticked(table, column, *values):
  """Ticks values of a column's filter, or unticks the ones that were, and closes its box."""
  icon(table, column).click()
  for value in values:
    box(table).get_by_role("checkbox", name=value, exact=True).click()
  box(table).press("Escape")


def kept(table, expect, column, said):
  """A column filters by what is said, or by nothing (None)."""
  by = f"Filter by {column}"
  expect(icon(table, column)).to_have_accessible_name(f"{by}, now {said}" if said else by)
