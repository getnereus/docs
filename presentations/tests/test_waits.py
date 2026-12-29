"""A browser test waits with a function, never with a bare expression (#4129): the portal's CSP refuses the eval that polls a
string, so `wait_for_function("window.done")` passes when the condition holds at the first look and fails on a slower
machine, while `wait_for_function("() => window.done")` polls. Read with no browser. A check is read when it is a string, or a
name one is assigned to; a parameter, and what a call or a choice makes, are not told here."""
import ast
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
FUNCTION = re.compile(r"\s*(async\b\s*)?(function\b|\([^)]*\)\s*=>|[\w$]+\s*=>)")


def start(node):
  """The text a string of the source starts with, or None when it is no string."""
  if isinstance(node, ast.Constant) and isinstance(node.value, str):
    return node.value
  if isinstance(node, ast.JoinedStr):
    return "".join(part.value if isinstance(part, ast.Constant) else "x" for part in node.values)
  if isinstance(node, ast.BinOp):
    return start(node.left)
  return None


def assigned(body):
  """The strings a body assigns, by name: the last one written wins."""
  return {target.id: start(line.value) for line in body if isinstance(line, ast.Assign) for target in line.targets if isinstance(target, ast.Name)}


def origins(tree):
  """What a module takes from others: (module, name) of each imported name, and the module of each alias, `load("x", HERE / "x.py")` too."""
  names = {each.asname or each.name: (line.module, each.name) for line in ast.walk(tree) if isinstance(line, ast.ImportFrom) for each in line.names}
  modules = {each.asname or each.name: each.name for line in ast.walk(tree) if isinstance(line, ast.Import) for each in line.names}
  for line in tree.body:
    if isinstance(line, ast.Assign) and isinstance(line.value, ast.Call) and isinstance(line.targets[0], ast.Name):
      files = [each.value for each in ast.walk(line.value) if isinstance(each, ast.Constant) and str(each.value).endswith(".py")]
      if files:
        modules[line.targets[0].id] = pathlib.PurePath(files[0]).stem
  return names, modules


def refused(sources):
  """The waits whose check is a bare expression, as file:line, of {module: source}; a name is read where it is assigned: in the
  test, in its module, or in the module it comes from."""
  trees = {name: ast.parse(source) for name, source in sources.items()}
  known = {name: assigned(tree.body) for name, tree in trees.items()}
  found = set()
  for name, tree in trees.items():
    names, modules = origins(tree)

    def text(check, local):
      if isinstance(check, ast.Name):
        module, origin = names.get(check.id, (name, check.id))
        return local[check.id] if check.id in local else known.get(module, {}).get(origin)
      if isinstance(check, ast.Attribute) and isinstance(check.value, ast.Name):
        return known.get(modules.get(check.value.id), {}).get(check.attr)
      return start(check)

    def visit(node, local):
      if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        given = {each.arg: None for each in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)}
        local = {**local, **given, **assigned(ast.walk(node))}
      if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "wait_for_function":
        check = node.args[0] if node.args else next(each.value for each in node.keywords if each.arg == "expression")
        said = text(check, local)
        if said is not None and not FUNCTION.match(said):
          found.add(f"{name}.py:{node.lineno}")
      for child in ast.iter_child_nodes(node):
        visit(child, local)

    visit(tree, {})
  return sorted(found)


def test_every_wait_of_a_browser_test_is_a_function():
  found = refused({path.stem: path.read_text() for path in HERE.glob("*.py")})
  assert not found, f"write the check as a function, \"() => ...\": the portal's CSP refuses to poll a string: {', '.join(found)}"


def test_a_bare_expression_is_told_wherever_it_is_written():
  shared = 'DONE = "window.done"\nWELL = "() => window.done"\n'
  waits = ["'window.done'", "f'window.{key}'", "expression='window.done'", "DONE", "shared.DONE",
           "'() => window.done'", "'(at) => at'", "'([a, b]) => a'", "'at => at'", "'async () => 1'", "'function () {}'", "WELL", "shared.WELL", "given"]
  source = "import shared\nfrom shared import DONE, WELL\n" + "".join(f"page.wait_for_function({wait})\n" for wait in waits)
  assert refused({"shared": shared, "test_a": source}) == [f"test_a.py:{line}" for line in range(3, 8)]


def test_a_bare_expression_is_told_from_a_test_s_own_name_and_from_a_module_it_loads():
  shared = 'DONE = "window.done"\nWELL = "() => window.done"\n'
  source = """users = load("users_browser", HERE / "shared.py")
def test_own(page):
  done = "window.done"
  page.wait_for_function(done)
  page.wait_for_function(users.DONE)
  page.wait_for_function(users.WELL)
DONE = "window.done"
def waits(page, DONE):
  page.wait_for_function(DONE)
"""
  assert refused({"shared": shared, "test_a": source}) == ["test_a.py:4", "test_a.py:5"]
