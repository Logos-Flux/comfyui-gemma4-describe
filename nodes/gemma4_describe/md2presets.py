#!/usr/bin/env python3
"""Load Markdown prompt files into presets.json.

Long prompts are painful to write as one-line JSON strings, so write them as .md
files under prompts/ and run this script. The path says where each one goes:

  prompts/_system.md            shared system prompt for image presets
  prompts/_system_text.md       shared system prompt for text presets
  prompts/<Group>/_system.md    that group's system prompt (both modes)
  prompts/<Group>/_system_text.md  optional: that group's text-mode system prompt
  prompts/<Group>/<name>.md     preset "<Group> / <name>"
  prompts/<Group>/README.md     notes for people, never compiled
  prompts/old/, prompts/_*/     parked drafts, never compiled

Optional front matter overrides the path, e.g. to keep a file somewhere else:

  ---
  group: LTX2-5
  name: i2v prompt
  role: preset        # or: system
  min_tokens: 3000    # optional, presets only: floor for the node's max_tokens
  input: text         # optional, presets only: image (default), video, text, any, or both
  ---
  prompt text...

The file body is used verbatim (Markdown included; the model reads it fine),
minus leading/trailing blank lines. prompts/ is the source of truth: a preset in
presets.json with no .md file is reported, and removed only with --prune (so
deleting prompts/<Group>/<name>.md and running --prune deletes that preset).

Usage:
  python3 md2presets.py                 # every .md under prompts/
  python3 md2presets.py some/file.md    # just these files
  python3 md2presets.py --dry-run       # show what would change, write nothing
  python3 md2presets.py --prune         # also remove presets that have no .md file

Text changes apply on the node's next run; new names appear after a browser
refresh. No ComfyUI restart needed.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS_FILE = os.path.join(HERE, "presets.json")
PROMPTS_DIR = os.path.join(HERE, "prompts")
SYSTEM_STEMS = {"_system": "system", "_system_text": "system_text"}
SKIP_DIR = "old"


def parse(path):
    """Return (meta, body) for a Markdown file with optional --- front matter."""
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                line = line.split("#", 1)[0].strip()
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip("\"'")
            text = text[end + 4:].split("\n", 1)[1] if "\n" in text[end + 4:] else ""
    return meta, text.strip("\n").rstrip()


def target(path, meta):
    """Return (group or None, name or None, role) for a file."""
    stem = os.path.splitext(os.path.basename(path))[0]
    rel = os.path.relpath(os.path.abspath(path), PROMPTS_DIR)
    parts = rel.split(os.sep)
    in_tree = not rel.startswith("..")
    group = meta.get("group") or (parts[0] if in_tree and len(parts) == 2 else None)
    role = meta.get("role") or SYSTEM_STEMS.get(stem, "preset")
    if role not in ("preset", "system", "system_text"):
        sys.exit(f"{path}: role must be preset, system or system_text, not {role!r}")
    if role == "preset":
        name = meta.get("name") or stem
        if not group:
            sys.exit(f"{path}: no group. Put it in prompts/<Group>/ or add 'group:' front matter.")
        if " / " in name or " / " in group:
            sys.exit(f"{path}: ' / ' is the group separator and can't appear in a name")
        return group, name, role
    return group, None, role  # system: group None means the shared prompt


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="*", help="Markdown files (default: all under prompts/)")
    ap.add_argument("--dry-run", action="store_true", help="show changes, write nothing")
    ap.add_argument("--prune", action="store_true",
                    help="remove presets/system prompts with no .md file (full prompts/ run only)")
    args = ap.parse_args()

    files = args.files
    full_run = not files
    if args.prune and not full_run:
        sys.exit("--prune needs a full run over prompts/ (don't pass file names)")
    if not files:
        if not os.path.isdir(PROMPTS_DIR):
            sys.exit(f"no files given and {PROMPTS_DIR} does not exist")
        files = []
        for d, dirs, fs in os.walk(PROMPTS_DIR):
            # Not presets: README.md (per-group notes) and anything under a
            # folder named old or starting with "_" or "." (parked drafts).
            dirs[:] = [x for x in dirs if x != SKIP_DIR and not x.startswith(("_", "."))]
            files += [os.path.join(d, f) for f in fs
                      if f.endswith(".md") and f.lower() != "readme.md"]
        files.sort()

    with open(PRESETS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    groups = data.setdefault("groups", {})
    changes = []
    seen = set()  # (role, group|None) for systems, ("preset", group, name) for presets

    for path in files:
        meta, body = parse(path)
        if not body:
            print(f"skip (empty): {path}")
            continue
        group, name, role = target(path, meta)
        seen.add(("preset", group, name) if role == "preset" else (role, group))
        if role != "preset" and group is None:
            label, old = f"{role} (shared)", data.get(role)
            data[role] = body
        elif role != "preset":
            g = groups.setdefault(group, {"presets": {}})
            label, old = f"{role} ({group})", g.get(role)
            g[role] = body
        else:
            g = groups.setdefault(group, {"presets": {}})
            presets = g.setdefault("presets", {})
            label, old = f"{group} / {name}", presets.get(name)
            extra = {}
            if meta.get("min_tokens"):
                extra["min_tokens"] = int(meta["min_tokens"])
            if meta.get("input"):
                if meta["input"] not in ("image", "video", "text", "any", "both"):
                    sys.exit(f"{path}: input must be image, video, text, any or both")
                if meta["input"] != "image":
                    extra["input"] = meta["input"]
            presets[name] = {"text": body, **extra} if extra else body
        new = presets[name] if role == "preset" else body
        words = lambda v: len((v["text"] if isinstance(v, dict) else v).split())
        if old is None:
            changes.append(f"  added    {label}  ({words(new)} words)")
        elif old != new:
            changes.append(f"  updated  {label}  ({words(old)} -> {words(new)} words)")

    if full_run:
        orphans = [("preset", g, n) for g, b in groups.items() for n in b.get("presets", {})
                   if ("preset", g, n) not in seen]
        orphans += [(r, g) for g, b in groups.items() for r in ("system", "system_text")
                    if b.get(r) and (r, g) not in seen]
        for o in orphans:
            label = f"{o[1]} / {o[2]}" if o[0] == "preset" else f"{o[0]} ({o[1]})"
            if args.prune:
                if o[0] == "preset":
                    del groups[o[1]]["presets"][o[2]]
                else:
                    del groups[o[1]][o[0]]
                changes.append(f"  removed  {label}  (no .md file)")
            else:
                print(f"note: {label} is only in presets.json (no .md file); --prune removes it")
        if args.prune:
            for g in [g for g, b in groups.items()
                      if not b.get("presets") and not b.get("system") and not b.get("system_text")]:
                del groups[g]
                changes.append(f"  removed  group {g}  (empty)")

    for g, body in groups.items():
        if not body.get("presets"):
            print(f"warning: group {g!r} has no presets, so it won't show in the dropdown")

    if not changes:
        print("presets.json already up to date")
        return
    print("\n".join(changes))
    if args.dry_run:
        print("(dry run: nothing written)")
        return
    tmp = PRESETS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, PRESETS_FILE)
    print(f"wrote {PRESETS_FILE} — refresh the browser for new names")


if __name__ == "__main__":
    main()
