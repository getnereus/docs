"""A data table's filter (#4887, static/table-filter.js), as a person uses it: the one field in the table's strip, and the icon of a column's header,
which writes the column in it. table is the table's own locator, so a screen's test says which one."""
import re


def field(table):
  return table.locator(".nk-data-table-find").get_by_role("textbox")


def icon(table, column):
  """The button of a column's filter: its name says the column, and whether a filter is on."""
  return table.get_by_role("button", name=re.compile(rf"^(Filter by|Filtrar por) {re.escape(column)}(,|$)"))


def typed(table, column, text):
  """Types the one filter, on a column alone and in place of what was there; no text for no filter."""
  field(table).fill("")
  if text:
    icon(table, column).click()
    table.page.keyboard.type(text)


def kept(table, expect, column, said):
  """The one filter is a column's, with what is said, or is none (None)."""
  by = f"Filter by {column}"
  expect(icon(table, column)).to_have_accessible_name(f"{by}, a filter is on" if said else by)
  expect(field(table)).to_have_value(f"{column.lower()}:{said}" if said else "")
