# The measured numbers in the README and BUIDL text must be the ones the scripts wrote.
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TAMPER = json.loads((ROOT / "docs" / "tamper_measure.json").read_text())
ABLATION = json.loads((ROOT / "docs" / "ablation.json").read_text())["rows"]


@pytest.mark.parametrize("doc", ["README.md", "BUIDL_SUBMISSION.md"])
def test_tagline_numbers_match_the_tamper_sweep(doc: str) -> None:
    text = (ROOT / doc).read_text()
    t = TAMPER
    assert f"answered true {t['original_answered_true']} of {t['original_reads']} times" in text
    assert f"{t['changed_answered_true']} of {t['changed_answered_false']} answered one byte changes" in text
    assert f"median keyless read of {t['read_ms_median']} ms" in text
    assert f"{t['failed_reads']} of {t['original_reads'] + t['changed_reads']} reads failed with no answer" in text


def test_tamper_sweep_found_no_false_answer() -> None:
    assert TAMPER["original_answered_false"] == 0
    assert TAMPER["changed_answered_true"] == 0
    assert TAMPER["changes_equal_to_original"] == 0
    assert TAMPER["distinct_hashes_among_changes"] == TAMPER["one_byte_changes_hashed"] == TAMPER["file_bytes"]


def test_readme_ablation_table_lists_every_caught_row() -> None:
    text = (ROOT / "README.md").read_text()
    assert all(r["caught"] for r in ABLATION)
    assert f"All {len(ABLATION)} removals are caught" in text
    for r in ABLATION:
        assert f"| {r['check']} | {r['cost_when_removed']} |" in text
