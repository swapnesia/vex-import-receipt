import argparse
import json
import sys

from . import __version__
from .core import Invalid, adapt, compare, load_json, snapshot


def render(doc):
    counts = " | ".join(f"{k}: {v}" for k, v in doc["summary"].items())
    gaps = " | ".join(f"{k}: {v}" for k, v in doc["evidence_gaps"].items())
    lines = [f"VEX import receipt | {doc['project']} | {doc['batch']}", counts]
    if any(doc["evidence_gaps"].values()):
        lines.append(f"Evidence gaps (rows; may overlap): {gaps}")
    for side in ("before", "after"):
        if not doc["coverage"][side]:
            lines.append(f"NOTE: {side} coverage incomplete; missing rows on this side are unknown.")
    for row in doc["findings"]:
        p = row["presence"]
        lines.append(f"\n[{row['status']}] {row['component']} / {row['source']} / {row['id']}")
        lines.append(f"  presence:   {p['before']} -> {p['after']}")
        for k in ("state", "suppressed"):
            def show(value):
                return "?" if value is None else str(value).lower() if isinstance(value, bool) else value
            f = row[k]
            lines.append(f"  {k+':':12}{show(f['before'])} -> {show(f['after'])} ({f['comparison']})")
    return "\n".join(lines)


def print_text_report(report):
    text = render(report)
    try:
        print(text)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding
        print(text.encode(encoding, errors="backslashreplace").decode(encoding))


def read_snapshot(path, side):
    try:
        return snapshot(load_json(path))
    except (Invalid, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Invalid(f"{side} input: {exc}") from exc


def main(argv=None):
    p = argparse.ArgumentParser(prog="vex-receipt", description="Compare local audit observations around a VEX import.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("adapt", help="normalize a local Dependency-Track CycloneDX JSON export")
    a.add_argument("json_file")
    a.add_argument("--batch", required=True, help="same comparison label on both snapshots")
    c = sub.add_parser("compare", help="compare normalized local snapshots; does not modify either")
    c.add_argument("before")
    c.add_argument("after")
    c.add_argument("--format", choices=["text", "json"], default="text")
    c.add_argument("--fail-on-change", action="store_true", help="exit 1 on observed changes/additions/removals")
    c.add_argument("--fail-on-state-change", action="store_true", help="exit 1 on an observed analysis state change")
    c.add_argument("--fail-on-suppression-change", action="store_true", help="exit 1 on an observed suppression flag change")
    c.add_argument("--require-known", action="store_true", help="exit 3 for incomplete coverage or unknown facts on observed rows")
    args = p.parse_args(argv)
    try:
        if args.cmd == "adapt":
            print(json.dumps(adapt(load_json(args.json_file), args.batch), indent=2))
            return 0
        report = compare(read_snapshot(args.before, "before"), read_snapshot(args.after, "after"))
        if args.format == "text":
            print_text_report(report)
        else:
            print(json.dumps(report, indent=2))
        if args.require_known and (not all(report["coverage"].values()) or any(report["evidence_gaps"].values())):
            return 3
        if args.fail_on_change and any(report["summary"][k] for k in ("changed", "added", "removed")):
            return 1
        for enabled, field in ((args.fail_on_state_change, "state"),
                               (args.fail_on_suppression_change, "suppressed")):
            if enabled and any(row[field]["comparison"] == "changed" for row in report["findings"]):
                return 1
    except (Invalid, OSError, UnicodeError, json.JSONDecodeError) as e:
        print(f"vex-receipt: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
