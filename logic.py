from datetime import datetime, timezone

FIELDS = {
    "auth": ("observed_at", "account", "action"),
    "endpoint": ("logged_at", "principal", "event"),
    "case": ("timestamp", "actor", "summary"),
}


def merge_inputs(payloads):
    """Collect validated source arrays across files without dropping evidence."""
    aggregated = {}
    for label, payload in payloads:
        if not isinstance(payload, dict) or set(payload) - FIELDS.keys():
            raise ValueError(f"{label}: expected an object keyed by auth, endpoint, or case")
        for source, events in payload.items():
            if not isinstance(events, list):
                raise ValueError(f"{label}: {source} events must be an array")
            aggregated.setdefault(source, []).extend(events)
    return analyze(aggregated)


def analyze(payload):
    """Canonicalize source records, deduplicate IDs and reject inconsistent copies."""
    if not isinstance(payload, dict) or set(payload) - FIELDS.keys():
        raise ValueError("expected an object keyed by auth, endpoint, or case")
    found = {}
    dropped = 0
    for source, fields in FIELDS.items():
        if source not in payload:
            continue
        raw = payload[source]
        if not isinstance(raw, list):
            raise ValueError("source events must be arrays")
        for index, item in enumerate(raw):
            required = ("id", *fields)
            if not isinstance(item, dict) or any(field not in item for field in required):
                raise ValueError(f"{source}[{index}]: expected object fields {', '.join(required)}")
            identifier, stamp, actor, event = (item[k] for k in required)
            if not all(isinstance(x, str) and x.strip() for x in (identifier, stamp, actor, event)):
                raise ValueError("timeline fields must be nonempty text")
            try:
                when = datetime.fromisoformat(stamp)
            except ValueError as exc:
                raise ValueError(f"{source}[{index}]: invalid ISO 8601 timestamp") from exc
            if when.tzinfo is None:
                raise ValueError("timestamp needs an explicit offset")
            when = when.astimezone(timezone.utc)
            key = source, identifier
            obj = {"source": source, "id": identifier, "timestamp": when.isoformat(),
                   "actor": actor, "event": event}
            if key in found:
                if found[key][1] != obj:
                    raise ValueError(f"conflicting duplicate ID: {source}/{identifier}")
                dropped += 1
            else:
                found[key] = (when, obj)
    ordered = sorted(found.values(), key=lambda x: (x[0], x[1]["source"], x[1]["id"]))
    return {"duplicate_count": dropped, "timeline": [obj for _, obj in ordered]}
