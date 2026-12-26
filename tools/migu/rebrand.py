#!/usr/bin/env python3
"""Apply (or check) MiguStudio's name in files that come from upstream rustudio.

    python3 tools/migu/rebrand.py            rewrite, then report leftovers
    python3 tools/migu/rebrand.py --check    change nothing; exit 1 if work is left

Run it after every upstream merge. When a merge conflicts only on the name,
take upstream's side and run this again. It is NOT a find-and-replace over the
repository: in Rust it only looks inside string literals, and only at

  1. folder names          .join("rustudio")          -> .join(brand::DIR)
  2. the user agent        concat!("rustudio/", ...)  -> brand::USER_AGENT
  3. words people read     "Close rustudio first"     -> "Close MiguStudio first"
  4. commands people type  "rustudio --demo"          -> "migustudio --demo"
  5. web storage keys      "rustudio_layout_v1"       -> "migustudio_layout_v1"
  6. phone apps            names and folders in the Java, Swift and manifest

Identifiers, crate names, log targets, addon ids (`rustudio.studio-dark`), Lua
chunk names (`=rustudio.prelude`), `rbxtemp://rustudio/`, `RUSTUDIO_*`, comments
and temp-file names never match. See docs/MIGUSTUDIO.md for why they stay.
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORD = r"(?:Rustudio|RusTudio|rustudio)"

# Files whose strings are data, test fixtures or upstream's authorship.
SKIP = (
    "vendor/", "crates/rustudio-physics/", "checks/",
    "crates/rustudio-account/src/brand.rs",  # names upstream on purpose
    "crates/rustudio-addons/src/builtins.rs",  # author = "RusTudio" credits
    "src/migu/",
)

TOKEN = re.compile(
    r"""//[^\n]*|/\*.*?\*/"""
    r"""|(?<![A-Za-z0-9_])(?:b|c)?r(?P<h>\#*)".*?"(?P=h)"""
    r"""|(?<![A-Za-z0-9_])[bc]"(?:\\.|[^"\\])*"|"(?:\\.|[^"\\])*\""""
    r"""|'(?:\\[^\n']*?.|[^\\'\n])'""",
    re.S,
)
KEEP_LINE = re.compile(r'set_name\(|target:\s*"|author: "|#\[ignore|starts_with\("Rustudio"\)|tb:find\(')
# Not `"rustudio."` (Lua chunk prefix), `rustudio|roblox` (a saved value),
# "existing rustudio" (upstream's own app), `rustudio (deleted)` (a path the kernel reports),
# "rustudio synchronization probe" (hashed test data) or `(rustudio) R` (its /proc name).
PROSE = re.compile(rf"(?<!existing )(?:(?<=\\n)|(?<=\\t)|(?<![\w./:\-=@#%~+\\|])){WORD}(?![\w/\-=|]|::|\.\w| \(deleted|\) R | synchronization probe)")
# A bare tool name in front of an option or subcommand is the command.
COMMAND = re.compile(rf"(?:(?<=\\n)|(?<![\w./:\-=@#%~+\\]))rustudio(?= (?:--|mcp\b|PLACE|FILE|<|\[|\{{url|http))")
WEB_KEY = re.compile(r"\brustudio_(?=[a-z_]+_v\d+\b)")

DIR_WHOLE = re.compile(r'\.(join|push)\("rustudio"\)')
DIR_SUB = re.compile(r'\.join\("rustudio/([^"]+)"\)')
AGENT = re.compile(r'concat!\("rustudio/", env!\("CARGO_PKG_VERSION"\)\)')
# Folders that are not ours: a test's scratch file named like the program.
KEEP_DIR = {"src/update.rs": ("dir.join(",)}

ADDRESS = re.compile(r"(?:[\w-]+\.)*rustudio\.org|rustudio-org/rustudio|rippelz/rustudio(?!/)|io\.github\.rippelz\.rustudio")
# Where upstream's address may appear, and why.
ADDRESS_OK = {
    "crates/rustudio-account/src/brand.rs": "names the origin",
    ".github/workflows/ci.yml": "upstream's packaging runs upstream only",
    "crates/rustudio-core/src/android_ffi.rs": "Java package, not the app id",
    "scripts/sync-upstream.sh": "fetches upstream",
    "src/migu/": "About and --version name the origin",
    "tools/migu/": "this tool",
    "tools/android/java/": "Java package, not the app id",
    "tools/android/AndroidManifest.xml": "Java class names",
    "vendor/": "third-party notes",
}
HOSTS = (("web.rustudio.org", "web.migustudio.example"), ("rustudio.org", "migustudio.example"))
HOST_FILES = ("proxy/", "scripts/", "tools/web/", "src/mcp/")


def brand_path(path):
    crate = path.split("/")[1] if path.startswith("crates/") else ""
    return "crate::brand" if crate in ("rustudio-core", "rustudio-account") else "rustudio_core::brand"


def prose(t):
    """The name inside one string literal (which may hold a whole Lua script)."""

    def swap(m):
        around = t[m.start() - 1 : m.end() + 2] if m.start() else ""
        line = t[t.rfind("\n", 0, m.start()) + 1 : m.end()]
        if around.endswith('."') and around[0] == '"' or "tb:find(" in line:
            return m.group(0)
        return "MiguStudio"

    return PROSE.sub(swap, COMMAND.sub("migustudio", t))


LUA_TOKEN = re.compile(r"""--\[\[.*?\]\]|--[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)


def luau(text):
    return LUA_TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith("--") else prose(m.group(0)), text)


def rust(path, text):
    brand = brand_path(path)
    keep = KEEP_DIR.get(path, ())

    def directory(m, tail=""):
        line = text[text.rfind("\n", 0, m.start()) + 1 : m.end()]
        if any(k in line for k in keep):
            return m.group(0)
        return f".{m.group(1) if not tail else 'join'}({brand}::DIR){tail}"

    text = DIR_WHOLE.sub(directory, text)
    text = DIR_SUB.sub(lambda m: directory(m, f'.join("{m.group(1)}")'), text)
    text = AGENT.sub(f"{brand}::USER_AGENT", text)

    def literal(m):
        t = m.group(0)
        if t[0] in "/'" or (t[0] == "b" and not path.endswith("/crash.rs")):
            return t
        start = text.rfind("\n", 0, m.start()) + 1
        if KEEP_LINE.search(text[start : m.start() + 24]):
            return t
        t = WEB_KEY.sub("migustudio_", t)
        if re.fullmatch(rf'"{WORD}"', t):
            return t  # a value, not a sentence: handled by hand
        return prose(t)

    return TOKEN.sub(literal, text)


def web(path, text):
    # Text people read; cache names, wasm file names and crate paths stay.
    return re.sub(r"\bRustudio\b", "MiguStudio", text)


ANDROID_APP = (  # the Java package keeps its name; the app's ID does not
    ('package="io.github.rippelz.rustudio"', 'package="org.migustudio.app"'),
    ('"io.github.rippelz.rustudio.documents"', '"org.migustudio.app.documents"'),
    ("data/rustudio/", "data/migustudio/"),
    ("state/rustudio/", "state/migustudio/"),
    ("Pictures/Rustudio/", "Pictures/MiguStudio/"),
    ('appendingPathComponent("rustudio"', 'appendingPathComponent("migustudio"'),
    ("rustudio-update.apk", "migustudio-update.apk"),
)


def phone(text):
    """Java, Swift and the Android manifest: string values only."""
    for old, new in ANDROID_APP:
        text = text.replace(old, new)
    return re.sub(
        r"//[^\n]*|<!--.*?-->|\"(?:\\.|[^\"\\\n])*\"",
        lambda m: m.group(0) if m.group(0)[0] in "/<" else re.sub(r"(?<![\w.\[])Rustudio(?![\w./])", "MiguStudio", m.group(0)),
        text,
        flags=re.S,
    )


def rewrite(path, text):
    if path.endswith(".rs"):
        text = rust(path, text)
    elif path.startswith(("tools/android/java/", "tools/ios/Sources/")) or path == "tools/android/AndroidManifest.xml":
        text = phone(text)
    elif path.startswith("crates/rustudio-engine/src/") and path.endswith(".luau"):
        text = luau(text)
    elif path in ("web/index.html", "web/mobile.html", "web/manifest.webmanifest"):
        text = web(path, text)
    if path.startswith(HOST_FILES) and path != "scripts/sync-upstream.sh":
        for old, new in HOSTS:
            text = text.replace(old, new)
    return text


def files():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [f for f in out.stdout.splitlines() if (ROOT / f).is_file()]


def main():
    check = "--check" in sys.argv[1:]
    pending, addresses = [], []
    for path in files():
        docs = path.endswith(".md")
        try:
            text = (ROOT / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if not path.startswith(SKIP):
            new = rewrite(path, text)
            if new != text:
                pending.append(path)
                if not check:
                    with open(ROOT / path, "w", encoding="utf-8", newline="") as f:
                        f.write(new)
                    text = new
        if docs or path.startswith(tuple(ADDRESS_OK)):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if ADDRESS.search(line) and "migu: upstream" not in line:
                addresses.append(f"{path}:{n}: {line.strip()[:110]}")
    if pending:
        print(("needs rebranding" if check else "rebranded") + f" ({len(pending)} files):")
        print("\n".join("  " + p for p in pending))
    if addresses:
        print(f"upstream addresses left ({len(addresses)}):")
        print("\n".join("  " + a for a in addresses))
    if addresses or (check and pending):
        return 1
    print("brand: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
