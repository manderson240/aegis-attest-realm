"""Count real use of the live ledger and door from chain state, with my own keys kept apart.

Usage: uv run python scripts/usage.py [--json]

Every number comes from a keyless vm/qeval read of onyx-1 state. "Outside" means an address that is
not one of my keys, so a count of 0 means nobody else has used it yet.
"""

from __future__ import annotations

import json
import sys

from aegis_attest.client import DEFAULT_REALM_PATH, fetch_abci, qeval

# My two keys, plus the throwaway key I funded on 2026-12-10 to test the README line from a fresh key.
# Team funded wallets do not count toward usage, so all three stay out of every "outside" count.
OWN_KEYS = frozenset(
    {
        "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql",
        "g1k2vrxqud4d3yuy2sgpduf7qgnrlesvmzcnsjrk",
        "g1khzn40yxc3929jr00m4mm5tggzzaru3w2zduw2",
    }
)
DOOR_PATH = DEFAULT_REALM_PATH.rsplit("/", 1)[0] + "/aegis_door"

# Each expression returns one line per entry with only addresses and status words, so no quoting can break the parse.
ATTESTATIONS = (
    'func() string { s := ""; attestations.Iterate("", "", func(k string, v interface{}) bool {'
    ' a := v.(*Attestation); s += a.Author.String() + " " + a.Subject.String() + " " + a.Status + "\\n";'
    " return false }); return s }()"
)
AGENTS = 'func() string { s := ""; agents.Iterate("", "", func(k string, v interface{}) bool { s += k + "\\n"; return false }); return s }()'
SEATS = 'func() string { s := ""; seats.Iterate("", "", func(k string, v interface{}) bool { s += k + "\\n"; return false }); return s }()'


def rows(raw: str) -> list[list[str]]:
    """Turn a qeval string result like ("a b\\nc d\\n" string) into [["a","b"],["c","d"]]."""
    if not (raw.startswith('("') and raw.endswith('" string)')):
        raise ValueError(f"unexpected qeval result: {raw[:80]}")
    body = raw[2 : -len('" string)')]
    return [line.split() for line in body.split("\\n") if line.strip()]


def count_usage(fetch=fetch_abci) -> dict[str, int]:
    atts = rows(qeval(ATTESTATIONS, fetch=fetch))
    agents = [r[0] for r in rows(qeval(AGENTS, fetch=fetch))]
    seats = [r[0] for r in rows(qeval(SEATS, realm_path=DOOR_PATH, fetch=fetch))]
    outside_atts = [a for a in atts if a[0] not in OWN_KEYS]
    return {
        "attestations": len(atts),
        "attestations_by_my_keys": len(atts) - len(outside_atts),
        "attestations_by_outside_authors": len(outside_atts),
        "outside_authors": len({a[0] for a in outside_atts}),
        "outside_subjects_attested": len({a[1] for a in atts if a[1] not in OWN_KEYS}),
        "registered_agents": len(agents),
        "outside_registered_agents": sum(1 for a in agents if a not in OWN_KEYS),
        "door_seats": len(seats),
        "outside_door_seats": sum(1 for s in seats if s not in OWN_KEYS),
    }


def main(argv: list[str]) -> int:
    usage = count_usage()
    if "--json" in argv:
        print(json.dumps(usage, indent=2))
    else:
        for key, value in usage.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
