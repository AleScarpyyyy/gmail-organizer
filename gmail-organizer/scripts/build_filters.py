"""Turn a gmail-rules.json file into Gmail filters.

  python build_filters.py gmail-rules.json gmail-filters.xml   write an import file
  python build_filters.py gmail-rules.json --queries           print the queries as JSON
  python build_filters.py gmail-rules.json --check             only validate the rules

Add --only "Category" (repeatable) to limit the output. Needs Python 3.8+ only.
"""
import argparse
import json
import re
import sys
from xml.sax.saxutils import quoteattr

MAX_QUERY = 1400  # Gmail rejects filter criteria of roughly 1500 characters
SENDER = re.compile(r"^[^\s@(){}\"]+(@[^\s@(){}\"]+)?$")
LISTS = ("from", "subject", "query", "not_from")
FIELDS = {"name", "color", "description", "archive", *LISTS}


class RulesError(Exception):
    pass


def covers(a, b):
    """True if sender rule a also matches everything sender rule b matches."""
    if a == b:
        return True
    if "@" in a:
        return False
    domain = b.split("@")[-1]
    return domain == a or domain.endswith("." + a)


def validate(data):
    """Raise RulesError on invalid rules; return a list of overlap warnings."""
    if not isinstance(data, dict) or not isinstance(data.get("archive"), bool):
        raise RulesError("'archive' must be true or false at the top level")
    categories = data.get("categories")
    if not isinstance(categories, list) or not categories:
        raise RulesError("'categories' must be a non-empty list")
    seen = set()
    for c in categories:
        name = c.get("name") if isinstance(c, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise RulesError("every category needs a name")
        if name.lower() in seen:
            raise RulesError(f"duplicate category: {name}")
        seen.add(name.lower())
        unknown = set(c) - FIELDS
        if unknown:
            raise RulesError(f"{name}: unknown field {sorted(unknown)}")
        if not isinstance(c.get("archive", True), bool):
            raise RulesError(f"{name}: 'archive' must be true or false")
        for field in LISTS:
            values = c.get(field, [])
            if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
                raise RulesError(f"{name}: '{field}' must be a list of non-empty strings")
        for s in c.get("from", []) + c.get("not_from", []):
            if not SENDER.match(s):
                raise RulesError(f"{name}: not an address or domain: {s!r}")
        for s in c.get("subject", []):
            if '"' in s:
                raise RulesError(f"{name}: remove the quotes from subject {s!r}")

    warnings = []
    for i, a in enumerate(categories):
        for b in categories[i + 1:]:
            for x in a.get("from", []):
                for y in b.get("from", []):
                    if x.lower() == y.lower():
                        raise RulesError(f"{x} is in both {a['name']} and {b['name']}")
                    for wide, narrow, owner in ((x, y, a), (y, x, b)):
                        excluded = any(covers(n.lower(), narrow.lower()) for n in owner.get("not_from", []))
                        if covers(wide.lower(), narrow.lower()) and not excluded:
                            warnings.append(f"{narrow} also matches {wide} in {owner['name']}: "
                                            f"add it to that category's not_from")
    return warnings


def build_queries(category):
    """Return the Gmail searches for a category, split to fit Gmail's limit."""
    terms = [f"from:{s}" for s in category.get("from", [])]
    terms += [f'subject:"{s}"' for s in category.get("subject", [])]
    terms += [f"({q})" for q in category.get("query", [])]
    if not terms:
        return []
    excluded = category.get("not_from", [])
    tail = f" -from:({' OR '.join(excluded)})" if excluded else ""

    def render(group):
        return (group[0] if len(group) == 1 else "{" + " ".join(group) + "}") + tail

    queries, group = [], []
    for term in terms:
        if len(render([term])) > MAX_QUERY:
            raise RulesError(f"{category['name']}: a single rule is too long for Gmail")
        if group and len(render(group + [term])) > MAX_QUERY:
            queries.append(render(group))
            group = []
        group.append(term)
    return queries + [render(group)]


def build_filters(data, only=None):
    known = {c["name"] for c in data["categories"]}
    missing = set(only or []) - known
    if missing:
        raise RulesError(f"no such category: {sorted(missing)}")
    return [{"label": c["name"], "archive": c.get("archive", data["archive"]), "query": q}
            for c in data["categories"] if not only or c["name"] in only
            for q in build_queries(c)]


def to_xml(filters):
    lines = ["<?xml version='1.0' encoding='UTF-8'?>",
             "<feed xmlns='http://www.w3.org/2005/Atom' xmlns:apps='http://schemas.google.com/apps/2006'>",
             "  <title>Mail Filters</title>"]
    for f in filters:
        props = {"hasTheWord": f["query"], "label": f["label"]}
        if f["archive"]:
            props["shouldArchive"] = "true"
        lines += ["  <entry>", "    <category term='filter'></category>",
                  "    <title>Mail Filter</title>", "    <content></content>"]
        lines += [f"    <apps:property name={quoteattr(k)} value={quoteattr(v)}/>" for k, v in props.items()]
        lines.append("  </entry>")
    return "\n".join(lines + ["</feed>"]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn gmail-rules.json into Gmail filters.")
    ap.add_argument("rules")
    ap.add_argument("output", nargs="?", help="XML file to write")
    ap.add_argument("--only", action="append", metavar="CATEGORY")
    ap.add_argument("--queries", action="store_true", help="print the queries as JSON")
    ap.add_argument("--check", action="store_true", help="only validate the rules")
    a = ap.parse_args(argv)
    if sum((bool(a.output), a.queries, a.check)) != 1:
        ap.error("choose one of: an output file, --queries, --check")
    try:
        with open(a.rules, encoding="utf-8-sig") as f:
            data = json.load(f)
        for w in validate(data):
            print(f"warning: {w}", file=sys.stderr)
        filters = build_filters(data, a.only)
    except (OSError, ValueError, RulesError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.queries:
        print(json.dumps(filters, indent=2))
    elif a.check:
        print(f"Rules OK: {len(data['categories'])} categories, {len(filters)} filters")
    elif not filters:
        print("error: no senders, subjects or queries yet, nothing to write", file=sys.stderr)
        return 1
    else:
        with open(a.output, "w", encoding="utf-8", newline="\n") as f:
            f.write(to_xml(filters))
        print(f"Wrote {len(filters)} filters to {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
