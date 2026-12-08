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
