"""Remove one check at a time and show which tests catch it.

Each row copies the repo to a scratch dir, deletes or neutralizes one guard, runs the suite that
owns it, and records the failing tests. A row whose removal no test catches is reported as such.
Needs gno v1.5.0 on PATH and GNOROOT set (see scripts/gno_test.sh). Writes docs/ablation.json.
Usage: uv run python scripts/ablate.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv" / "bin" / "python3")

# (check, cost when removed, file, exact text, replacement, suite)
ROWS = [
    (
        "Admit needs a direct user call",
        "a contract could take seats for others",
        "door/door.gno",
        "if !cur.Previous().IsUserCall() {",
        "if false {",
        "door",
    ),
    (
        "Admit needs an active attestation",
        "anyone takes a seat with no evidence",
        "door/door.gno",
        "if !aegis_attest.VerifyEvidenceHash(caller, task, hash) {",
        "if false {",
        "door",
    ),
    (
        "Admit needs a score of 7000 bps",
        "low scoring agents get seats",
        "door/door.gno",
        "if score < MinScoreBps {",
        "if false {",
        "door",
    ),
    (
        "A seat re-reads the attestation",
        "a revoked agent keeps its seat",
        "door/door.gno",
        "return aegis_attest.VerifyEvidenceHash(s.Agent, s.Task, s.Hash) &&",
        "return true &&",
        "door",
    ),
    (
        "A seat re-reads the score",
        "an agent whose score fell keeps its seat",
        "door/door.gno",
        "aegis_attest.GetAgentScoreBps(s.Agent) >= MinScoreBps\n}",
        "true\n}",
        "door",
    ),
    (
        "Verify checks the hash first",
        "a malformed hash panics like v1",
        "door/door.gno",
        "\tif !isSHA256(hash) {\n\t\treturn false\n\t}\n\treturn aegis_attest.VerifyEvidenceHash(agent, task, hash)",
        "\treturn aegis_attest.VerifyEvidenceHash(agent, task, hash)",
        "door",
    ),
    (
        "Ledger refuses a duplicate",
        "one file is attested twice and counted twice in the score",
        "realm/aegis_attest.gno",
        "if dedupIndex.Has(dedupKey) {",
        "if false {",
        "realm",
    ),
    (
        "Ledger refuses a second revoke",
        "a revoked entry is revoked again and counted twice",
        "realm/aegis_attest.gno",
        "if att.Status == StatusRevoked {",
        "if false {",
        "realm",
    ),
    (
        "Ledger checks the score range",
        "a score above 10000 bps is stored",
        "realm/aegis_attest.gno",
        "if scoreBps < 0 || scoreBps > MaxScoreBps {",
        "if false {",
        "realm",
    ),
    (
        "Page checks the hash before asking",
        "a bad hash reaches the chain and the RPC errors",
        "docs/verify.js",
        'if (!/^[0-9a-f]{64}$/.test(digest)) throw new Error("The hash must be 64 hex characters.");',
        "",
        "py",
    ),
    (
        "Page cleans the task like the ledger",
        "the page asks a different question than the CLI",
        "docs/verify.js",
        '.replace(/\\|/g, "/")',
        "",
        "py",
    ),
    (
        "Share link lowercases the hash",
        "a pasted uppercase hash says NOT FOUND",
        "docs/verify.js",
        "digest.trim().toLowerCase()",
        "digest.trim()",
        "py",
    ),
]


def run_suite(copy: Path, suite: str) -> tuple[int, list[str]]:
    if suite == "py":
        cmd = [
            PY,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            str(copy / "tests" / "test_verify_page.py"),
        ]
        p = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=300)
        failed = sorted(set(re.findall(r"FAILED \S+::(\w+)", p.stdout)))
    else:
        p = subprocess.run(
            ["gno", "test", "-v", "."],
            cwd=copy / suite,
            capture_output=True,
            text=True,
            timeout=600,
        )
        out = p.stdout + p.stderr
        failed = sorted(set(re.findall(r"--- FAIL: (\w+)", out)))
        panic = re.search(r"^panic: (.+)$", out, re.MULTILINE)
        running = re.findall(r"=== RUN\s+(\w+)", out)
        if p.returncode != 0 and not failed and panic and running:
            # The test that was running when the realm panicked is the one that caught it.
            failed = [f"{running[-1]} (panic: {panic.group(1).strip()})"]
        elif p.returncode != 0 and not failed:
            failed = ["(suite did not build or run)"]
    return p.returncode, failed


def main() -> int:
    if not os.environ.get("GNOROOT"):
        print(
            "set GNOROOT to a gno v1.5.0 source tree (see scripts/gno_test.sh)",
            file=sys.stderr,
        )
        return 2
    rows, ok = [], True
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "repo"
        # Tracked files only, so local secrets and caches are never copied.
        tracked = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split("\0")
        for rel in filter(None, tracked):
            if rel.endswith(".mp4"):
                continue
            dest = base / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dest)
        for suite in ("door", "realm", "py"):
            rc, failed = run_suite(base, suite)
            if rc != 0:
                print(f"baseline {suite} suite is not green: {failed}", file=sys.stderr)
                return 1
        for check, cost, rel, old, new, suite in ROWS:
            target = base / rel
            original = target.read_text()
            if original.count(old) != 1:
                print(f"{check}: text not found exactly once in {rel}", file=sys.stderr)
                return 1
            target.write_text(original.replace(old, new))
            rc, failed = run_suite(base, suite)
            target.write_text(original)
            # A suite that fails to build proves nothing about the check, so it is not a catch.
            caught = rc != 0 and failed != ["(suite did not build or run)"]
            ok &= caught
            rows.append(
                {
                    "check": check,
                    "cost_when_removed": cost,
                    "file": rel,
                    "suite": suite,
                    "caught": caught,
                    "failing_tests": failed,
                }
            )
            print(
                f"{'CAUGHT' if caught else 'MISSED'}  {check}: {', '.join(failed) or '-'}"
            )
    out = {"measured_at": datetime.now(UTC).isoformat(timespec="seconds"), "rows": rows}
    (ROOT / "docs" / "ablation.json").write_text(json.dumps(out, indent=1) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
