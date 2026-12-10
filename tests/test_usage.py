"""scripts/usage.py keeps my own two keys out of every "outside" count."""

import base64
import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "usage", Path(__file__).parent.parent / "scripts" / "usage.py"
)
assert SPEC is not None and SPEC.loader is not None
usage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(usage)

MINE = "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql"
MINE2 = "g1k2vrxqud4d3yuy2sgpduf7qgnrlesvmzcnsjrk"
TESTKEY = "g1khzn40yxc3929jr00m4mm5tggzzaru3w2zduw2"  # the throwaway key I funded, still team funded
STRANGER = "g1strangerxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"


def _fetch_for(attestations: str, agents: str, seats: str):
    def fetch(url: str) -> dict:
        data = bytes.fromhex(url.split("data=0x", 1)[1]).decode()
        if "aegis_door" in data:
            body = seats
        elif "attestations.Iterate" in data:
            body = attestations
        else:
            body = agents
        raw = f'("{body}" string)'
        return {
            "result": {
                "response": {
                    "ResponseBase": {
                        "Error": None,
                        "Data": base64.b64encode(raw.encode()).decode(),
                    }
                }
            }
        }

    return fetch


def test_only_my_keys_gives_honest_zero_outside():
    fetch = _fetch_for(
        f"{MINE} {MINE} VERIFIED\\n{MINE2} {MINE} VERIFIED\\n{MINE} {MINE} REVOKED\\n{TESTKEY} {TESTKEY} VERIFIED\\n",
        f"{MINE}\\n",
        f"{MINE}\\n",
    )
    got = usage.count_usage(fetch=fetch)
    assert got["attestations"] == 4
    assert got["attestations_by_my_keys"] == 4
    assert got["attestations_by_outside_authors"] == 0
    assert got["outside_authors"] == 0
    assert got["outside_subjects_attested"] == 0
    assert got["outside_registered_agents"] == 0
    assert got["outside_door_seats"] == 0


def test_a_stranger_is_counted_apart_from_my_keys():
    fetch = _fetch_for(
        f"{MINE} {MINE} VERIFIED\\n{STRANGER} {STRANGER} VERIFIED\\n{STRANGER} {MINE} VERIFIED\\n",
        f"{MINE}\\n{STRANGER}\\n",
        f"{MINE}\\n{STRANGER}\\n",
    )
    got = usage.count_usage(fetch=fetch)
    assert got["attestations_by_my_keys"] == 1
    assert got["attestations_by_outside_authors"] == 2
    assert got["outside_authors"] == 1
    assert got["outside_subjects_attested"] == 1
    assert got["registered_agents"] == 2 and got["outside_registered_agents"] == 1
    assert got["door_seats"] == 2 and got["outside_door_seats"] == 1


def test_an_empty_ledger_reads_as_zero_not_an_error():
    got = usage.count_usage(fetch=_fetch_for("", "", ""))
    assert all(v == 0 for v in got.values())
