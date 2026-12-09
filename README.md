# Incident Timeline Merger

An offline SOC utility that puts authentication, endpoint, and analyst events on one UTC timeline. It deduplicates equivalent records across exports and rejects conflicting copies instead of quietly hiding potentially important evidence.

## Run

Python 3.11 or later, with no third-party packages.

```sh
python cli.py example.json
python cli.py example.json example-followup.json
python -m unittest -v
```

The first example returns three sorted events and one duplicate removed. The second adds a distinct analyst event. Each local input is a JSON object with one or more source arrays:

| Source | Required fields |
|---|---|
| auth | id, observed_at, account, action |
| endpoint | id, logged_at, principal, event |
| case | id, timestamp, actor, summary |

Timestamps must contain an explicit UTC offset or `Z`. Record identity is the pair (source, id); a matching timestamp expressed with two different offsets is still identical. Ties sort by source and then ID, so changing input order does not change the resulting timeline. Success exits 0 with JSON on stdout; unreadable or invalid inputs exit 2 with a diagnostic on stderr and no timeline.

## Limits

Input records are loaded in memory; clock skew is not estimated; normalized events retain only the documented fields. Keep original evidence separately. The fixture is synthetic and there is no live ingestion. This is an AI-assisted portfolio reference, not a production deployment.

## Live operator-fed session

Run in the foreground, paste one JSON object from `live-demo.jsonl` per line,
and watch the JSON result arrive before entering the next line. For a
reproducible run with the included synthetic evidence:

```sh
python live.py < live-demo.jsonl
python -m unittest -v
```

Send a source and one event object; metadata must be case-neutral opaque identifiers and event codes. Each update reports the UTC-sorted timeline and the original session arrival positions. Matching duplicate IDs retain both observations; conflicts are rejected and previous evidence is preserved.

On a typical POSIX terminal Ctrl+D sends EOF; Ctrl+C interrupts a run.
Sessions are bounded and in-memory. Incomplete records are held until their
newline arrives; an incomplete record at EOF or validation failure is reported
without committing proposed state. Exit 2 means an input was rejected; exit 0
means the input was accepted and does not imply no findings.

**Interview tradeoff:** this is an operator-owned, bounded local replay, not
a SIEM connector or autonomous responder. It favors deterministic evidence
and explicit correction over high-throughput parsing. Source IDs and
timestamps are not authenticated; digests identify content but do not prove
custody. Only use synthetic or explicitly authorized, minimized records.
AI-assisted live workflow; exercised locally with subprocess tests, not deployed.
