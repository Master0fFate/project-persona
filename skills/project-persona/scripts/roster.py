#!/usr/bin/env python3
"""Find, validate and brief Project Persona participants. Requires only Python 3."""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PERSON = "id name area role view experience tech knows limit context instinct blind_spot probe pass work".split()
TEAM = "id name mission members decision".split()
CODE = set("""accessibility analytics backend backtest build cli components concurrency
contracts database evaluation frontend game localization mobile motion numeric
performance reliability systems tests""".split())
DOMAIN = set("""assurance bookkeeping budget career catalog chart-design content continuity
crypto-analysis data-mapping documentation fact-check financial-copy interaction-design
mediation navigation operations paper-trading platform-strategy print privacy
procurement product property relocation research risk sales scheduling statistics
support teaching training valuation visual-design""".split())
VIEWS = {"user": set(), "specialist": DOMAIN, "engineer": CODE}
KINDS = ("personas", "teams")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def clean(text):
    return isinstance(text, str) and bool(text.strip()) and text.isprintable()


def slug(text):
    return isinstance(text, str) and len(text) <= 64 and SLUG.fullmatch(text)


def fold(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("ł", "l"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", text))


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def decode(raw):
    item = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(item, dict), "expected a JSON object")
    return item


def validate(item, kind):
    team = kind == "teams"
    fields = TEAM if team else PERSON
    extras = set() if team else {"basis", "sources"}
    missing = set(fields) - set(item)
    unknown = set(item) - set(fields) - extras
    require(not missing and not unknown,
            f"missing {sorted(missing)}, unexpected {sorted(unknown)}")
    for key in fields:
        if key not in ("members", "work"):
            require(clean(item[key]), f"expected nonempty text in {key}")
    require(slug(item["id"]) and fold(item["name"]), "invalid id or name")
    if team:
        group = item["members"]
        require(isinstance(group, dict) and len(group) >= 2, "need two distinct members")
        require(all(slug(k) and clean(v) for k, v in group.items()), "bad member ID or task")
        require(len(set(map(fold, group.values()))) == len(group), "repeated assignment")
        return
    view, jobs = item["view"], item["work"]
    require(view in VIEWS and isinstance(jobs, dict), "bad view or work map")
    require((view == "user") == (not jobs), "user must have empty work, others need a scope")
    for lane, task in jobs.items():
        require(lane in VIEWS[view] and clean(task), f"{lane!r} is not valid work for {view}")
    if "sources" in item or "basis" in item:
        urls = item.get("sources")
        require(clean(item.get("basis")) and isinstance(urls, list) and urls,
                "a public profile requires basis and sources")
        for url in urls:
            require(clean(url) and url.startswith("https://") and urlparse(url).hostname,
                    "invalid public source URL")


class Catalog:
    def __init__(self):
        self.items = {k: {} for k in KINDS}
        self.lookup = {}
        self.origin = {}
        self.probes = {}

    def add(self, item, kind, origin):
        validate(item, kind)
        key = item["id"]
        aliases = {fold(key), fold(item["name"])}
        for alias in aliases:
            require(alias not in self.lookup, f"ID or name already used by {self.lookup.get(alias)}")
        if kind == "teams":
            unknown = set(item["members"]) - set(self.items["personas"])
            require(not unknown, f"unknown persona IDs {sorted(unknown)}")
        else:
            probe = fold(item["probe"])
            require(probe not in self.probes, f"probe already used by {self.probes.get(probe)}")
            self.probes[probe] = key
        self.items[kind][key] = item
        self.origin[key] = origin
        for alias in aliases:
            self.lookup[alias] = (kind, key)

    def load(self, root, origin):
        require(not root.is_symlink(), f"refusing linked catalog {root}")
        for kind in KINDS:
            directory = root / kind
            require(not directory.is_symlink(), f"refusing linked directory {directory}")
            if not directory.exists():
                continue
            require(directory.is_dir(), f"not a directory {directory}")
            for path in sorted(directory.glob("*.json")):
                try:
                    require(path.is_file() and not path.is_symlink(), "expected regular file")
                    item = decode(path.read_text(encoding="utf-8"))
                    require(item.get("id") == path.stem, "id must match filename")
                    self.add(item, kind, origin)
                except (ValueError, OSError) as exc:
                    raise ValueError(f"{path}: {exc}") from exc

    def get(self, name, kind=None):
        match = self.lookup.get(fold(name))
        require(match and (not kind or match[0] == kind), f"no exact match for {name!r}. Try list.")
        return self.items[match[0]][match[1]]

    def check(self):
        people, teams = (self.items[k] for k in KINDS)
        require(people and teams, "incomplete built-in catalog")
        views = Counter(p["view"] for p in people.values())
        print(f"{len(people)} personas, {len(teams)} teams. All references valid.")
        print(", ".join(f"{key}={views[key]}" for key in VIEWS))

    def listing(self, kind, query="", lane=None):
        tokens = fold(query).split()
        lines = []
        for key, item in self.items[kind].items():
            if lane and lane not in item["work"]:
                continue
            if kind == "personas":
                group = ", ".join(item["work"]) or "QA only"
                detail = f"{item['role']} / {group}"
                extra = f"{item['area']} {item['knows']} {item['tech']}"
            else:
                detail = f"{len(item['members'])} / {item['mission']}"
                extra = " ".join(item["members"])
            line = f"{key} | {item['name']} | {detail}"
            if all(word in fold(line + " " + extra) for word in tokens):
                lines.append(line + (" [project]" if self.origin[key] == "project" else ""))
        require(lines, "no matching entries")
        print("\n".join(sorted(lines)))


def identity(person):
    """Offer a human label and an ASCII fallback for restricted task names."""
    label = f"{person['name']} – {person['role']}"
    def token(value, fallback):
        parts = re.findall(r"[a-z0-9]+", fold(value))
        return "_".join(parts) or fallback
    name = token(person["name"], person["id"].replace("-", "_"))
    role = token(person["role"], "participant")
    task = name + "_" + role
    if len(task) > 64:
        import hashlib
        suffix = hashlib.sha256(person["id"].encode()).hexdigest()[:8]
        task = f"{name[:26]}_{role[:28]}_{suffix}"
    return {"display_name": label, "task_name": task}


def brief(person, lane):
    # The first attempt must not contain the test answer or anyone else's theory.
    view = person["view"]
    keys = "id name role view experience tech knows limit context instinct".split()
    if view != "user" and not lane:
        keys.append("probe")
    result = {k: person[k] for k in keys}
    result["agent"] = identity(person)
    if "basis" in person:
        result["simulation"] = "Professional simulation only. No impersonation or attributed opinions."
    if lane:
        require(lane in person["work"], f"{person['id']} cannot work on {lane}. Try workers {lane}.")
        result["assignment"] = {lane: person["work"][lane]}
        result["mode"] = "Work only in this scope and the coordinator's authorized files. Report checks and limits."
    elif view == "user":
        result["mode"] = ("Simulated user test only. Use visible or ordinarily audible information. "
                          "No source, logs, hidden controls, code, diagnosis, design or edits. "
                          "Report the action, expected result, visible result, then next action or stop. "
                          "Separate predicted choices from things actually observed.")
    else:
        result["mode"] = ("Read-only review within the stated expertise. Cite evidence and limits. "
                          "A proposed test is not a result.")
    return result


def create(catalog, root, kind, spec, origin):
    raw = sys.stdin.read() if spec == "-" else Path(spec).read_text(encoding="utf-8")
    item = decode(raw)
    catalog.add(item, kind, origin)
    directory = root / kind
    directory.mkdir(parents=True, exist_ok=True)
    require(not root.is_symlink() and not directory.is_symlink(), "refusing linked destination")
    path = directory / (item["id"] + ".json")
    with path.open("x", encoding="utf-8") as out:
        out.write(json.dumps(item, ensure_ascii=False, indent=2) + "\n")
    print(path)


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="existing project root containing skills/")
    cmds = parser.add_subparsers(dest="command", required=True)
    cmds.add_parser("check")
    cmds.add_parser("scopes")
    listing = cmds.add_parser("list")
    listing.add_argument("kind", choices=KINDS)
    listing.add_argument("query", nargs="*", help="name, job, topic or ID")
    cmds.add_parser("show").add_argument("name")
    cmds.add_parser("workers").add_argument("lane")
    cmds.add_parser("identity").add_argument("name")
    one = cmds.add_parser("brief")
    one.add_argument("name")
    one.add_argument("--work", metavar="LANE")
    add = cmds.add_parser("add")
    add.add_argument("kind", choices=KINDS)
    add.add_argument("file", help="JSON file or - for stdin")
    add.add_argument("--global", dest="personal", action="store_true")
    args = parser.parse_args()
    catalog = Catalog()
    catalog.load(ROOT, "global")
    target = ROOT
    if args.project:
        require(args.project.is_dir(), "project root must be an existing directory")
        target = args.project.resolve() / "skills"
        require(target.resolve() != ROOT, "project root cannot target the installed skill")
        catalog.load(target, "project")
    cmd = args.command
    if cmd == "check":
        catalog.check()
    elif cmd == "scopes":
        emit({k: sorted(v) for k, v in VIEWS.items()})
    elif cmd == "list":
        catalog.listing(args.kind, " ".join(args.query))
    elif cmd == "show":
        emit(catalog.get(args.name))
    elif cmd == "workers":
        catalog.listing("personas", lane=args.lane)
    elif cmd == "identity":
        emit(identity(catalog.get(args.name, "personas")))
    elif cmd == "brief":
        emit(brief(catalog.get(args.name, "personas"), args.work))
    elif cmd == "add":
        require(bool(args.project) != args.personal, "choose --project ROOT or add ... --global")
        create(catalog, target, args.kind, args.file, "global" if args.personal else "project")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"Roster error: {exc}")
