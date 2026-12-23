"""Validate local snapshot envelopes, adapt DT VEX JSON, compare independent facts."""
import codecs
from dataclasses import dataclass
import json


class Invalid(ValueError):
    """Input cannot be interpreted without guessing."""


def object_(obj, loc):
    if not isinstance(obj, dict):
        raise Invalid(f"{loc}: expected an object")
    return obj


def array(obj, loc):
    if not isinstance(obj, list):
        raise Invalid(f"{loc}: expected an array")
    return obj


def name(x, loc):
    if not isinstance(x, str) or not x.strip() or not x.isprintable():
        raise Invalid(f"{loc}: expected a nonempty printable string")
    return x


def no_duplicates(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise Invalid(f"duplicate JSON field {k!r}")
        result[k] = v
    return result


def load_json(path):
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        raise Invalid("expected UTF-8 or BOM-marked UTF-16 JSON")
    encoding = "utf-16" if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8-sig"
    return json.loads(raw.decode(encoding), object_pairs_hook=no_duplicates)


def keys(o, allowed, loc):
    extra = sorted(set(o) - set(allowed))
    if extra:
        raise Invalid(f"{loc}: unknown field(s): {', '.join(extra)}")


@dataclass
class Snapshot:
    project: str
    batch: str
    complete: bool
    rows: dict


IDENTITY = ("component", "source", "id")
TOP = ("schema", "project", "batch", "complete", "findings")
ROW = (*IDENTITY, "state", "suppressed")


def snapshot(doc):
    o = object_(doc, "snapshot")
    keys(o, TOP, "snapshot")
    if o.get("schema") != "vex-receipt/1":
        raise Invalid("expected schema vex-receipt/1; use 'adapt' for a local DT VEX export")
    project, batch = (name(o.get(k), k) for k in ("project", "batch"))
    if type(o.get("complete")) is not bool:
        raise Invalid("complete: expected true or false")
    rows = {}
    for i, raw in enumerate(array(o.get("findings"), "findings")):
        loc = f"findings[{i}]"
        row = object_(raw, loc)
        keys(row, ROW, loc)
        key = tuple(name(row.get(k), f"{loc}.{k}") for k in IDENTITY)
        if key in rows:
            raise Invalid(f"{loc}: duplicate identity {key}")
        if row.get("state") is not None:
            name(row["state"], f"{loc}.state")
        if row.get("suppressed") is not None and type(row["suppressed"]) is not bool:
            raise Invalid(f"{loc}.suppressed: expected a boolean or null")
        rows[key] = {"state": row.get("state"), "suppressed": row.get("suppressed")}
    return Snapshot(project, batch, o["complete"], rows)


def fact(before, after):
    transition = ("unknown" if before is None or after is None else
                  "unchanged" if before == after else "changed")
    return {"before": before, "after": after, "comparison": transition}


def presence(row, complete):
    if row is not None:
        return "observed"
    return "absent" if complete else "unknown"


def compare(before, after):
    if (before.project, before.batch) != (after.project, after.batch):
        raise Invalid("snapshots must identify the same project and batch")
    rows = []
    counts = dict.fromkeys(("changed", "unchanged", "added", "removed", "unknown"), 0)
    gaps = dict.fromkeys(("presence", "state", "suppressed"), 0)
    for key in sorted(before.rows.keys() | after.rows.keys()):
        a, b = before.rows.get(key), after.rows.get(key)
        p, q = presence(a, before.complete), presence(b, after.complete)
        state, suppression = (fact((a or {}).get(k), (b or {}).get(k)) for k in ("state", "suppressed"))
        if "unknown" in (p, q):
            gaps["presence"] += 1
        for field in ("state", "suppressed"):
            if any(row is not None and row[field] is None for row in (a, b)):
                gaps[field] += 1
        transitions = [state["comparison"], suppression["comparison"]]
        if p == "absent":
            status = "added"
        elif q == "absent":
            status = "removed"
        elif p == "unknown" or q == "unknown":
            status = "unknown"
        elif "changed" in transitions:
            status = "changed"
        elif "unknown" in transitions:
            status = "unknown"
        else:
            status = "unchanged"
        rows.append({**dict(zip(IDENTITY, key)), "status": status, "presence": {"before": p, "after": q},
                     "state": state, "suppressed": suppression})
        counts[status] += 1
    return {"schema": "vex-receipt-report/1", "project": before.project, "batch": before.batch,
            "coverage": {"before": before.complete, "after": after.complete}, "summary": counts,
            "evidence_gaps": gaps, "findings": rows}


def adapt(doc, batch):
    """Documented Dependency-Track CycloneDX project export subset, not an arbitrary SBOM."""
    o = object_(doc, "document")
    if o.get("bomFormat") != "CycloneDX":
        raise Invalid("adapt expects a Dependency-Track CycloneDX JSON project export")
    project = name(object_(object_(o.get("metadata"), "metadata").get("component"), "metadata.component")
                   .get("bom-ref"), "metadata.component.bom-ref")
    found = []
    refs = set()
    for i, c in enumerate(array(o.get("components", []), "components")):
        ref = name(object_(c, f"components[{i}]").get("bom-ref"), f"components[{i}].bom-ref")
        if ref in refs:
            raise Invalid(f"components[{i}]: duplicate bom-ref")
        refs.add(ref)
    for i, v in enumerate(array(o.get("vulnerabilities"), "vulnerabilities")):
        loc = f"vulnerabilities[{i}]"
        v = object_(v, loc)
        vid = name(v.get("id"), f"{loc}.id")
        source = name(object_(v.get("source"), f"{loc}.source").get("name"), f"{loc}.source.name")
        state = object_(v.get("analysis", {}), f"{loc}.analysis").get("state")
        affected = array(v.get("affects"), f"{loc}.affects")
        if not affected:
            raise Invalid(f"{loc}.affects is empty")
        for j, a in enumerate(affected):
            at = f"{loc}.affects[{j}]"
            a = object_(a, at)
            if array(a.get("versions", []), f"{at}.versions"):
                raise Invalid(f"{at}.versions: version-scoped affects cannot be represented in vex-receipt/1")
            ref = name(a.get("ref"), f"{at}.ref")
            if ref not in refs:
                raise Invalid(f"{loc}: affected component {ref!r} not in components")
            found.append({"component": ref, "source": source, "id": vid,
                          "state": state, "suppressed": None})
    result = {"schema":"vex-receipt/1", "project": project, "batch": name(batch, "batch"),
              "complete": False, "findings": found}
    snapshot(result)
    return result
