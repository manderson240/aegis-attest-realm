"""Tamper sweep against the live realm. Free reads only, no key.

Flip one bit in each byte of the sample file and hash every copy locally. Then ask the live realm
about the original several times and about an evenly spaced subset of the changed copies, timing
each read. A read that times out or errors is counted as failed, never as an answer.
Writes docs/tamper_measure.json.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from aegis_attest.client import DEFAULT_REALM_PATH, DEFAULT_RPC, qeval

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "docs" / "review_onyx_1552732.md"
SUBJECT = "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql"
TASK = "review:aegis-attest-onyx-1"
ORIGINAL_READS = 5
CHANGED_READS = 64


FAILURE_CAUSES: list[str] = []


def ask(digest: str) -> tuple[bool | None, float]:
    """True or False from the chain, or None when the read failed."""
    start = time.perf_counter()
    try:
        raw = qeval(
            f'VerifyEvidenceHash("{SUBJECT}","{TASK}","{digest}")',
            DEFAULT_REALM_PATH,
            DEFAULT_RPC,
        )
    except Exception as exc:  # noqa: BLE001 - a failed read is counted, not hidden
        FAILURE_CAUSES.append(type(exc).__name__)
        return None, (time.perf_counter() - start) * 1000
    return raw.startswith("(true "), (time.perf_counter() - start) * 1000


def main() -> int:
    data = SAMPLE.read_bytes()
    original = hashlib.sha256(data).hexdigest()
    changed = []
    for i in range(len(data)):
        copy = bytearray(data)
        copy[i] ^= 1
        changed.append(hashlib.sha256(copy).hexdigest())

    step = len(changed) / CHANGED_READS
    picked = [changed[int(k * step)] for k in range(CHANGED_READS)]
    original_answers, changed_answers, ms = [], [], []
    for d in [original] * ORIGINAL_READS:
        ok, t = ask(d)
        original_answers.append(ok)
        ms.append(t)
    for d in picked:
        ok, t = ask(d)
        changed_answers.append(ok)
        ms.append(t)

    answered_ms = [
        t for t, a in zip(ms, original_answers + changed_answers) if a is not None
    ]
    out = {
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "rpc": DEFAULT_RPC,
        "realm": DEFAULT_REALM_PATH,
        "file": SAMPLE.name,
        "file_bytes": len(data),
        "original_sha256": original,
        "one_byte_changes_hashed": len(changed),
        "distinct_hashes_among_changes": len(set(changed)),
        "changes_equal_to_original": sum(d == original for d in changed),
        "original_reads": ORIGINAL_READS,
        "original_answered_true": sum(a is True for a in original_answers),
        "original_answered_false": sum(a is False for a in original_answers),
        "changed_reads": CHANGED_READS,
        "changed_answered_true": sum(a is True for a in changed_answers),
        "changed_answered_false": sum(a is False for a in changed_answers),
        "failed_reads": sum(a is None for a in original_answers + changed_answers),
        "read_ms_median": round(statistics.median(answered_ms))
        if answered_ms
        else None,
        "read_ms_worst_answered": round(max(answered_ms)) if answered_ms else None,
        "read_ms_worst_including_failed": round(max(ms)),
        "failed_read_causes": {
            c: FAILURE_CAUSES.count(c) for c in sorted(set(FAILURE_CAUSES))
        },
    }
    (ROOT / "docs" / "tamper_measure.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    good = (
        out["original_answered_false"] == 0
        and out["changed_answered_true"] == 0
        and out["changes_equal_to_original"] == 0
    )
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
