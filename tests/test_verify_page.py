# The browser page (docs/verify.js) must send the same query and give the same answer as the CLI.
# Node runs the page logic with fetch replaced by the saved RPC replies, so no network is used.
import base64
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from aegis_attest.client import clean_task, verify_file

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE = ROOT / "docs" / "review_onyx_1552732.md"
SUBJECT = "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql"
TRUE_REPLY = {
    "result": {
        "response": {
            "ResponseBase": {
                "Error": None,
                "Data": base64.b64encode(b"(true bool)").decode(),
            }
        }
    }
}
FALSE_REPLY = json.loads((FIXTURES / "qeval_verify_false.json").read_text())

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node is not installed"
)

HARNESS = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const seen = [];
globalThis.fetch = async (url) => { seen.push(url); return { ok: true, json: async () => input.reply }; };
require("vm").runInThisContext(fs.readFileSync(input.page, "utf8"), { filename: input.page });
const V = globalThis.AegisVerify;
(async () => {
  const out = { cases: [], clean: input.tasks.map(V.cleanTask) };
  out.sha = await V.sha256Hex(fs.readFileSync(input.sample));
  for (const [s, t, d] of input.cases) {
    seen.length = 0;
    try { out.cases.push({ ok: await V.verify(s, t, d), urls: [...seen] }); }
    catch (e) { out.cases.push({ error: String(e.message), urls: [...seen] }); }
  }
  process.stdout.write(JSON.stringify(out));
})();
"""


def _page(reply: dict, cases: list, tasks: list[str] | None = None) -> dict:
    payload = {
        "page": str(ROOT / "docs" / "verify.js"),
        "sample": str(SAMPLE),
        "reply": reply,
        "cases": cases,
        "tasks": tasks or [],
    }
    run = subprocess.run(
        ["node", "-e", HARNESS],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(run.stdout)


def _cli(reply: dict, task: str) -> tuple[dict, list[str]]:
    seen: list[str] = []
    res = verify_file(SAMPLE, SUBJECT, task, fetch=lambda u: seen.append(u) or reply)
    return res, seen


@pytest.mark.parametrize(
    ("reply", "expected"), [(TRUE_REPLY, True), (FALSE_REPLY, False)]
)
@pytest.mark.parametrize("task", ["review:aegis-attest-onyx-1", " a|b\nc ", "x" * 200])
def test_page_and_cli_send_the_same_query_and_agree(
    reply: dict, expected: bool, task: str
) -> None:
    cli, cli_urls = _cli(reply, task)
    page = _page(reply, [[SUBJECT, task, cli["sha256"]]])
    assert (
        page["sha"] == cli["sha256"] == hashlib.sha256(SAMPLE.read_bytes()).hexdigest()
    )
    assert page["cases"][0] == {"ok": expected, "urls": cli_urls}
    assert cli["attested"] is expected


@pytest.mark.parametrize(
    ("subject", "task", "digest"),
    [
        ("not-an-address", "t", "a" * 64),
        (SUBJECT, "   ", "a" * 64),
        (SUBJECT, 'a"b', "a" * 64),
        (SUBJECT, "a\\b", "a" * 64),
        (SUBJECT, "t", "A" * 64),
        (SUBJECT, "t", "a" * 63),
    ],
)
def test_page_refuses_bad_input_before_any_network_call(
    subject: str, task: str, digest: str
) -> None:
    case = _page(TRUE_REPLY, [[subject, task, digest]])["cases"][0]
    assert "error" in case and case["urls"] == []


def test_page_cleans_a_task_like_the_cli() -> None:
    tasks = ["a|b\nc ", "x" * 200, "\r\n t \r\n", "a||b"]
    assert _page(FALSE_REPLY, [], tasks)["clean"] == [clean_task(t) for t in tasks]


def test_page_and_cli_both_fail_on_a_chain_error() -> None:
    reply = json.loads((FIXTURES / "qeval_error.json").read_text())
    with pytest.raises(RuntimeError):
        _cli(reply, "t")
    case = _page(reply, [[SUBJECT, "t", "a" * 64]])["cases"][0]
    assert case["error"].startswith("qeval failed") and len(case["urls"]) == 1
