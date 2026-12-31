// What changes between two texts, line by line (#4755, the comparison of the mockup docs/specs/portal-pattern/item-levels.html). Pure: it draws nothing.
// Past this many pairs of lines the longest common part is not looked for: what differs is said whole, all of it out and then all of it in.
const PAIRS_MOST = 250_000;

// [{ is: "same" | "out" | "in", text }], in the order they are read: a line that changed is out, then in.
export function linesOf(before, after) {
  const [a, b] = [before, after].map((text) => (text ? text.split("\n") : []));
  const as = (is) => (text) => ({ is, text });
  let [start, end] = [0, 0];
  while (start < a.length && start < b.length && a[start] === b[start]) {
    start += 1;
  }
  while (end < a.length - start && end < b.length - start && a[a.length - 1 - end] === b[b.length - 1 - end]) {
    end += 1;
  }
  const [old, now] = [a.slice(start, a.length - end), b.slice(start, b.length - end)];
  return [...a.slice(0, start).map(as("same")), ...between(old, now, as), ...a.slice(a.length - end).map(as("same"))];
}

function between(old, now, as) {
  if (!old.length || !now.length || old.length * now.length > PAIRS_MOST) {
    return [...old.map(as("out")), ...now.map(as("in"))];
  }
  // common[x][y]: how many lines old from x and now from y share, in order.
  const common = Array.from({ length: old.length + 1 }, () => new Uint32Array(now.length + 1));
  for (let x = old.length - 1; x >= 0; x -= 1) {
    for (let y = now.length - 1; y >= 0; y -= 1) {
      common[x][y] = old[x] === now[y] ? common[x + 1][y + 1] + 1 : Math.max(common[x + 1][y], common[x][y + 1]);
    }
  }
  const lines = [];
  let [x, y] = [0, 0];
  while (x < old.length || y < now.length) {
    if (x < old.length && y < now.length && old[x] === now[y]) {
      lines.push(as("same")(old[x]));
      [x, y] = [x + 1, y + 1];
    } else if (x < old.length && (y === now.length || common[x + 1][y] >= common[x][y + 1])) {
      lines.push(as("out")(old[x]));
      x += 1;
    } else {
      lines.push(as("in")(now[y]));
      y += 1;
    }
  }
  return lines;
}
