# The door receipt is the record of the deploy. The docs must quote it exactly and must not call the door undeployed.
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = json.loads((ROOT / "docs" / "door_receipt.json").read_text())
DOCS = ["README.md", "BUIDL_SUBMISSION.md", "DEPLOY.md"]


@pytest.mark.parametrize("doc", DOCS)
@pytest.mark.parametrize("call", RECEIPT["calls"], ids=lambda c: c["func"])
def test_doc_quotes_each_receipt_tx_hash_and_height(doc: str, call: dict) -> None:
    text = (ROOT / doc).read_text()
    assert call["tx_hash"] in text
    assert str(call["height"]) in text


@pytest.mark.parametrize("doc", DOCS)
def test_doc_does_not_call_the_door_undeployed(doc: str) -> None:
    text = (ROOT / doc).read_text().lower()
    assert "written, not deployed" not in text
    assert "door (written" not in text


def test_receipt_records_a_live_package_and_a_seat() -> None:
    funcs = [c["func"] for c in RECEIPT["calls"]]
    assert funcs == ["AddPackage", "Admit"]
    assert RECEIPT["calls"][0]["package_status"] == "live"
    assert RECEIPT["checked_2026_12_10"]["HasSeat"] == "(true bool)"
    assert RECEIPT["calls"][1]["height"] > RECEIPT["calls"][0]["height"]
