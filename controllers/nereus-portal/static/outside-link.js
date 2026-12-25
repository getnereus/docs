// The NDS's outside link (#1730, nds/components/outside-link; the mockup docs/specs/portal-pattern/status-names.html): a link
// to a page that is not the portal's shows the site's host, and says it opens outside the portal. The address may come from a
// Nereid's image, untrusted: checked again here, as name_origin.py's LINK and the Nereid's CRD do. Every text through textContent.

import { icon } from "./icons.js";

const LIMIT = 256;
// One https address in ASCII: a host with no user before it, a port, and the characters a URL has.
const LINK = /^https:\/\/[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?(:[0-9]{1,5})?([/?#][A-Za-z0-9._~:/?#@!$&'()*+,;=%-]*)?$/;

const WORDS = { en: "opens outside the portal", pt: "abre fora do portal" };

// The host of an address the link may open (www.theoi.com), or null.
export function siteOf(address) {
  if (typeof address !== "string" || address.length > LIMIT || !LINK.test(address)) {
    return null;
  }
  try {
    return new URL(address).host;
  } catch (error) {
    return null; // A port past 65535.
  }
}

// The link, label (Source:) before the host; null when the address is not one https address.
export function outsideLink(doc, address, label) {
  const site = siteOf(address);
  if (!site) {
    return null;
  }
  const link = doc.createElement("a");
  link.className = "nk-outside";
  link.href = address;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  const host = doc.createElement("span");
  host.className = "nk-outside-host";
  host.textContent = site;
  const words = WORDS[String(doc.documentElement.lang || "").slice(0, 2)] || WORDS.en;
  link.append(`${label} `, host, " ", icon(doc, "open-in-new"), ` ${words}`);
  return link;
}
