"""Merge local, authorized incident timeline observations as they arrive."""
import argparse
from hashlib import sha256
import json
import re

from logic import FIELDS, analyze
from stream_io import events

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit",type=int,default=1000)
    a=p.parse_args()
    if not 1<=a.limit<=3000:
        p.error("record limit out of bounds")
    data={k:[] for k in FIELDS}
    appearances={}
    sequence=0

    def update(message):
        nonlocal data,sequence
        if set(message)!={"source","event"} or message["source"] not in FIELDS or sequence>=a.limit:
            raise ValueError("invalid source or record limit")
        source,row=message["source"],message["event"]
        if not isinstance(row,dict) or set(row)!={"id",*FIELDS[source]}:
            raise ValueError("unexpected evidence fields")
        _,actor,activity=FIELDS[source]
        if any(not isinstance(row[k],str) or not ID.fullmatch(row[k]) for k in ("id",actor,activity)):
            raise ValueError("use opaque IDs and event codes, not free text")
        next_data={**data,source:data[source]+[row]}
        report=analyze(next_data)
        k=source,row["id"]
        duplicate=k in appearances
        data=next_data
        sequence+=1
        appearances.setdefault(k,[]).append(sequence)
        items=report["timeline"]
        timeline=[{**o,"arrival_sequences":appearances[(o["source"],o["id"])]} for o in items]
        digest=sha256(json.dumps(timeline,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        return {"accepted_sequence":sequence,"duplicate":duplicate,"duplicates":report["duplicate_count"],
                "timeline":timeline,"timeline_sha256":digest}

    return events(update)


if __name__=="__main__":
    raise SystemExit(main())
