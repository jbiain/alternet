"""Who runs this gate: the optional <home>/site.json. Without it a gateway is a plain Alternet gate that names no
company, offers no hardware page, no contact address and no legal text. Whoever runs a gate describes only themselves.

Every key is optional. A missing, mistyped or oversized value falls back to its default; a file that is unreadable,
too big or not a JSON object is ignored as a whole. Control characters are removed from every string (the terminal
draws them), and callers must still escape the text for HTML.

  name                  shown as the title and heading
  tagline               one line under the name
  splash                first-arrival splash text (default: name; "" for none)
  intro                 one sentence shown to browsers without JavaScript
  about                 list of paragraphs for the about page
  about_blurb           menu description of "about"
  about_link            link text for the about page for browsers without JavaScript
  about_description     meta description of /about
  contact               email address ("" for none)
  legal                 list of lines (company name, number, registered office, ...)
  legal_name            the registered company name
  company_number        its registration number
  founder               name of the person behind this gate
  founder_link          an https:// page about them
  related               list of lines about related organisations
  own_site              name of a signed site on Alternet that tells this gate's own story ("" for none)
  how                   list of paragraphs for the "how it works" page (a default is built in)
  hardware              list of paragraphs; empty means there is no hardware page or menu entry
  hardware_blurb        menu description of "hardware"
  hardware_description  meta description of /hardware
  software_blurb        menu description of "software"
  software_text         introduction on /software
  software_description  meta description of /software
"""
import json, os, re, unicodedata

MAX_FILE = 1 << 16
EMAIL = re.compile(r"[A-Za-z0-9._+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.){1,8}[A-Za-z]{2,24}\Z")
_BIDI = set("‪‫‬‭‮⁦⁧⁨⁩")

TEXT = {"name": 60, "tagline": 160, "splash": 40, "intro": 300, "about_blurb": 160, "about_link": 40,
        "about_description": 300, "hardware_blurb": 160, "hardware_description": 300, "software_blurb": 160,
        "software_text": 1000, "software_description": 300, "legal_name": 120, "company_number": 20,
        "founder": 80, "own_site": 60}
LISTS = {"about": (20, 1000), "legal": (10, 300), "hardware": (20, 1000), "related": (5, 300), "how": (12, 1000)}          # (max items, max length each)

DEFAULTS = {
    "name": "Alternet",
    "tagline": "A terminal-first, decentralised network.",
    "intro": "This is a gate to Alternet.",
    "about": ["Alternet is an open-source, terminal-first network of signed, content-addressed text sites and apps, "
              "replicated between ordinary computers.",
              "This gate lets a browser read and try it. Source: https://github.com/jbiain/alternet"],
    "about_blurb": "about this gate",
    "about_link": "about",
    "contact": "",
    "legal": [],
    "legal_name": "",
    "company_number": "",
    "founder": "",
    "founder_link": "",
    "own_site": "",
    "how": [
        "This page is a terminal. Alternet is a network of signed text sites and small terminal apps that are copied "
        "between ordinary computers. Anyone can run a gate like this one, so a plain web browser can read and try it. "
        "You are using this gate now; it is run by whoever is named on the about page.",
        "Signed sites: every site is signed by its owner and every page is checked against its hash before you see it, "
        "so you can tell a copy has not been altered. If another node holds a copy, a site can stay readable while its "
        "owner's computer is off.",
        "Why a Linux kernel: the apps people want to try (a shell, a chat, a file manager) are ordinary Linux programs. "
        "To let you try them with nothing to install, the browser lab runs a real Linux kernel, compiled to WebAssembly "
        "(the unkernel project), inside this page. It is a whole computer in your browser tab, separate from your own "
        "files and gone when you close the tab. It needs a desktop browser and a download of about 40 MB.",
        "Some apps run on this gate's server instead, in an operating-system sandbox, and are streamed to this page.",
        "To join in, install Alternet from the menu: a node can publish sites, hold copies for friends, or run a gate "
        "of its own. Source and licences are public.",
    ],
    "related": [],
    "hardware": [],
    "hardware_blurb": "",
    "software_blurb": "the open-source terminal-first network",
    "software_text": "Alternet is an open-source, terminal-first network: signed sites and apps that can be copied "
                     "between ordinary computers.",
    "software_description": "Alternet, the open-source terminal-first network.",
}


def _clean(value, limit):
    """The string without control characters, or None if it is not a string or is too long."""
    if not isinstance(value, str) or len(value) > limit:
        return None
    value = re.sub(r"[\t\r\n  ]+", " ", value)
    return "".join(c for c in value if unicodedata.category(c) not in ("Cc", "Cs") and c not in _BIDI).strip()


def _read(home):
    try:
        path = os.path.join(home.path, "site.json")
        if not os.path.isfile(path):            # also keeps a pipe or device from blocking the request
            return {}
        with open(path, "rb") as f:
            raw = f.read(MAX_FILE + 1)
        data = json.loads(raw.decode("utf-8-sig")) if len(raw) <= MAX_FILE else {}
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def load(home):
    """The gate's configuration: every key listed above, always present and of the right type. Never raises for a
    bad file. Read on each call, so an edit shows up without restarting the gateway."""
    data = _read(home)
    conf = {k: list(v) if isinstance(v, list) else v for k, v in DEFAULTS.items()}
    for key, limit in TEXT.items():
        value = _clean(data.get(key), limit)
        if value is not None and (value or key != "name"):
            conf[key] = value
    for key, (count, limit) in LISTS.items():
        items = data.get(key)
        if isinstance(items, list) and len(items) <= count:
            cleaned = [_clean(x, limit) for x in items]
            if None not in cleaned:
                conf[key] = [x for x in cleaned if x]
    contact = data.get("contact")
    if isinstance(contact, str) and EMAIL.match(contact):
        conf["contact"] = contact
    link = data.get("founder_link")
    if isinstance(link, str) and re.match(r"https://[A-Za-z0-9.-]{1,253}(/[A-Za-z0-9._~%/?=&+-]{0,200})?\Z", link):
        conf["founder_link"] = link
    conf.setdefault("splash", conf["name"])
    conf.setdefault("about_description", "%s: %s" % (conf["name"], conf["tagline"]) if conf["tagline"] else conf["name"])
    conf.setdefault("hardware_description", conf["hardware_blurb"] or "%s hardware." % conf["name"])
    return conf
