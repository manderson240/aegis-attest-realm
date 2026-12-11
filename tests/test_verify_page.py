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
const stall = (opts) => new Promise((_, reject) => opts.signal.addEventListener("abort", () => reject(new Error("aborted"))));
globalThis.fetch = input.hang
  ? (url, opts) => { seen.push(url); return stall(opts); }
  : input.hangBody
  ? async (url, opts) => { seen.push(url); return { ok: true, json: () => stall(opts) }; }
  : async (url) => { seen.push(url); return { ok: true, json: async () => input.reply }; };
if (input.timeoutMs) globalThis.AEGIS_TIMEOUT_MS = input.timeoutMs;
require("vm").runInThisContext(fs.readFileSync(input.page, "utf8"), { filename: input.page });
const V = globalThis.AegisVerify;
(async () => {
  const out = { cases: [], clean: input.tasks.map(V.cleanTask) };
  out.links = (input.links || []).map((a) => V.shareLink(...a));
  out.attests = (input.attests || []).map((a) => V.attestLink(...a));
  out.reads = (input.searches || []).map((q) => V.readShare(q));
  out.sha = await V.sha256Hex(fs.readFileSync(input.sample));
  if (input.helpers) {
    const flip = (arr) => { const r = V.changeOneByte(Uint8Array.from(arr)); return { bytes: Array.from(r.bytes), index: r.index, before: r.before, after: r.after }; };
    out.helpers = {
      flips: input.helpers.flips.map(flip),
      sampleFlip: (() => { const r = V.changeOneByte(new Uint8Array(fs.readFileSync(input.sample))); return { index: r.index, before: r.before, after: r.after }; })(),
      diffs: input.helpers.diffs.map(([a, b]) => V.diffPositions(a, b)),
      percents: input.helpers.percents.map(V.percent),
    };
  }
  for (const [s, t, d] of input.cases) {
    seen.length = 0;
    try { out.cases.push({ ok: await V.verify(s, t, d), urls: [...seen] }); }
    catch (e) { out.cases.push({ error: String(e.message), urls: [...seen] }); }
  }
  process.stdout.write(JSON.stringify(out));
})();
"""


def _page(
    reply: dict,
    cases: list,
    tasks: list[str] | None = None,
    links: list | None = None,
    searches: list[str] | None = None,
    hang: bool = False,
    hang_body: bool = False,
    timeout_ms: int | None = None,
    helpers: dict | None = None,
    attests: list | None = None,
) -> dict:
    payload = {
        "page": str(ROOT / "docs" / "verify.js"),
        "sample": str(SAMPLE),
        "reply": reply,
        "cases": cases,
        "tasks": tasks or [],
        "links": links or [],
        "searches": searches or [],
        "hang": hang,
        "hangBody": hang_body,
        "timeoutMs": timeout_ms,
        "helpers": helpers,
        "attests": attests or [],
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


PAGE_URL = "https://manderson240.github.io/aegis-attest-realm/verify.html"
DIGEST = hashlib.sha256(SAMPLE.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "task", ["review:aegis-attest-onyx-1", "a b&c=d?e#f", "delphi:0x921e3935", "t\u00e9che", " padded "]
)
def test_share_link_round_trips_the_exact_task(task: str) -> None:
    link = _page(FALSE_REPLY, [], links=[[PAGE_URL, SUBJECT, task, DIGEST]])["links"][0]
    assert link.startswith(PAGE_URL + "?")
    search = "?" + link.split("?", 1)[1]
    read = _page(FALSE_REPLY, [], searches=[search])["reads"][0]
    assert read == {"subject": SUBJECT, "task": task, "digest": DIGEST}


@pytest.mark.parametrize(
    "search",
    ["", "?sample=1", "?sample=1&flip=1", f"?agent={SUBJECT}&task=t", f"?task=t&hash={DIGEST}", f"?agent={SUBJECT}&hash={DIGEST}"],
)
def test_share_reader_ignores_links_that_are_not_complete_shares(search: str) -> None:
    assert _page(FALSE_REPLY, [], searches=[search])["reads"] == [None]


def test_shared_uppercase_hash_still_verifies() -> None:
    read = _page(FALSE_REPLY, [], searches=[f"?agent={SUBJECT}&task=t&hash={DIGEST.upper()}"])["reads"][0]
    assert read["digest"] == DIGEST
    assert _page(TRUE_REPLY, [[read["subject"], read["task"], read["digest"]]])["cases"][0]["ok"] is True


def test_opening_a_share_link_sends_the_cli_query() -> None:
    task = "review:aegis-attest-onyx-1"
    link = _page(TRUE_REPLY, [], links=[[PAGE_URL, SUBJECT, task, DIGEST]])["links"][0]
    read = _page(TRUE_REPLY, [], searches=["?" + link.split("?", 1)[1]])["reads"][0]
    page = _page(TRUE_REPLY, [[read["subject"], read["task"], read["digest"]]])["cases"][0]
    cli, cli_urls = _cli(TRUE_REPLY, task)
    assert page == {"ok": True, "urls": cli_urls}


def test_a_stalled_rpc_ends_in_a_timeout_error_not_an_answer() -> None:
    case = _page(TRUE_REPLY, [[SUBJECT, "t", DIGEST]], hang=True, timeout_ms=50)["cases"][0]
    assert "ok" not in case
    assert "timed out" in case["error"] and len(case["urls"]) == 1


def test_a_stalled_reply_body_also_ends_in_a_timeout_error() -> None:
    case = _page(TRUE_REPLY, [[SUBJECT, "t", DIGEST]], hang_body=True, timeout_ms=50)["cases"][0]
    assert "ok" not in case
    assert "timed out" in case["error"]


def _helpers(**kw) -> dict:
    base = {"flips": [], "diffs": [], "percents": []}
    base.update(kw)
    return _page(FALSE_REPLY, [], helpers=base)["helpers"]


def test_one_byte_change_swaps_the_case_of_a_letter_a_reader_can_see() -> None:
    flip = _helpers(flips=[list(b"12345abcde\n")])["flips"][0]
    assert flip["index"] == 5 and chr(flip["before"]) == "a" and chr(flip["after"]) == "A"
    assert flip["bytes"] == list(b"12345Abcde\n")


def test_one_byte_change_on_the_sample_changes_exactly_one_byte_and_flips_the_verdict_hash() -> None:
    raw = SAMPLE.read_bytes()
    got = _helpers()["sampleFlip"]
    assert chr(got["before"]).isalpha() and chr(got["after"]) == chr(got["before"]).swapcase()
    changed = bytearray(raw)
    changed[got["index"]] = got["after"]
    assert sum(a != b for a, b in zip(raw, changed)) == 1
    assert hashlib.sha256(bytes(changed)).hexdigest() != hashlib.sha256(raw).hexdigest()


def test_one_byte_change_without_a_letter_still_changes_one_byte() -> None:
    flip = _helpers(flips=[[0, 1, 2, 3]])["flips"][0]
    assert flip["index"] == 3 and flip["bytes"] == [0, 1, 2, 2]


def test_hash_diff_marks_every_differing_position_and_nothing_else() -> None:
    assert _helpers(diffs=[["abcd", "abXd"], ["aaaa", "aaaa"], ["ab", "ba"]])["diffs"] == [[2], [], [0, 1]]


def test_score_reads_as_a_percent() -> None:
    assert _helpers(percents=[7864, 10000, 0, None])["percents"] == ["78.6%", "100.0%", "0.0%", "?"]


# On NOT FOUND the page links to the realm's own gnoweb call form, filled in with the file's hash.
# gnoweb fills each input from the query parameter named after the realm parameter, so the names
# and the values must survive the round trip exactly, including a task with ":", "|" and a space.
def test_attest_link_fills_the_realms_own_call_form() -> None:
    from urllib.parse import parse_qs

    digest = hashlib.sha256(SAMPLE.read_bytes()).hexdigest()
    task = "review:aegis attest|x"
    agent = "g1khzn40yxc3929jr00m4mm5tggzzaru3w2zduw2"
    (link,) = _page(FALSE_REPLY, [], attests=[[agent, task, digest]])["attests"]
    page, _, query = link.partition("$help&")
    assert page == "https://onyx.testnets.gno.land/r/" + SUBJECT + "/aegis_attest"
    fields = {k: v[0] for k, v in parse_qs(query, keep_blank_values=True).items()}
    assert fields == {
        "func": "SubmitAttestation",
        "subject": agent,
        "taskOrMarketID": task,
        "evidenceSHA256": digest,
        "scoreBps": "8000",
        "summary": "attested from the verify page",
    }
    realm = (ROOT / "realm" / "aegis_attest.gno").read_text()
    for name in ("subject address", "taskOrMarketID string", "evidenceSHA256 string", "scoreBps int", "summary string"):
        assert name in realm


# The page opens on my sample agent and task. A visitor who follows the link from there must not
# attest my agent by accident, so those two fields come back blank while the hash stays filled in.
def test_attest_link_leaves_my_sample_agent_and_task_blank() -> None:
    from urllib.parse import parse_qs

    digest = "ab" * 32
    (link,) = _page(FALSE_REPLY, [], attests=[[SUBJECT, "review:aegis-attest-onyx-1", digest]])["attests"]
    fields = {k: v[0] for k, v in parse_qs(link.partition("$help&")[2], keep_blank_values=True).items()}
    assert fields["subject"] == "" and fields["taskOrMarketID"] == ""
    assert fields["evidenceSHA256"] == digest


# The page script itself, run in Node with a small fake DOM. The first VerifyEvidenceHash reply is held
# until the driver releases it, so two checks overlap the way they do when someone drops two files fast.
PAGE_HARNESS = r"""
const fs = require("fs"), vm = require("vm");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const els = new Map();
const el = (id) => { if (!els.has(id)) els.set(id, { id, value: "", textContent: "", hidden: false, href: "", className: "", disabled: false, classList: { add() {}, remove() {} }, replaceChildren() {}, append() {}, select() {}, click() {} }); return els.get(id); };
globalThis.document = { getElementById: el, createElement: () => ({}), createTextNode: () => ({}) };
globalThis.location = { search: "", origin: "https://example.test", pathname: "/verify.html" };
globalThis.setInterval = () => 0;
const hex = (s) => Buffer.from(s).toString("hex");
const reply = (text) => ({ ok: true, json: async () => ({ result: { response: { ResponseBase: { Error: null, Data: Buffer.from(text).toString("base64") } } } }) });
let held = null, verifies = 0;
globalThis.fetch = async (url) => {
  if (!url.includes(hex("VerifyEvidenceHash"))) return reply('("agents=1|total_attestations=1|active=1|revoked=0|height=1" string)');
  if (verifies++ === 0) await new Promise((r) => { held = r; });
  return reply("(false bool)");
};
vm.runInThisContext(fs.readFileSync(input.page + "/verify.js", "utf8"));
const html = fs.readFileSync(input.page + "/verify.html", "utf8");
const inline = html.split("<script>")[1].split("</script>")[0];
const driver = `
(async () => {
  const until = async (f) => { for (let i = 0; i < 500 && !f(); i++) await new Promise((r) => setTimeout(r, 2)); };
  const enc = (s) => new TextEncoder().encode(s);
  const out = {};
  $("subject").value = ${JSON.stringify(input.agentA)}; $("task").value = "task-a";
  bytes = enc("file A"); name = "a.txt"; const first = check();
  await until(() => held);
  if (${JSON.stringify(input.mode)} === "overlap") {
    bytes = enc("file B"); name = "b.txt"; await check();
    out.hashB = await V.sha256Hex(enc("file B"));
  } else {
    $("subject").value = ${JSON.stringify(input.agentB)}; $("task").value = "task-b";
  }
  held(); await first;
  out.hashA = await V.sha256Hex(enc("file A"));
  out.shown = $("hash").textContent; out.verdict = $("verdict").textContent;
  out.link = $("attest-link").href; out.linkShown = !$("attest").hidden;
  process.stdout.write(JSON.stringify(out));
})();`;
vm.runInThisContext(inline + driver);
"""

AGENT_A = "g1khzn40yxc3929jr00m4mm5tggzzaru3w2zduw2"
AGENT_B = "g1k2vrxqud4d3yuy2sgpduf7qgnrlesvmzcnsjrk"


def _run_page(mode: str) -> dict:
    payload = {"page": str(ROOT / "docs"), "mode": mode, "agentA": AGENT_A, "agentB": AGENT_B}
    run = subprocess.run(["node", "-e", PAGE_HARNESS], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def test_a_late_reply_for_an_earlier_file_does_not_overwrite_the_newer_file() -> None:
    out = _run_page("overlap")
    assert out["shown"] == "sha256 " + out["hashB"]
    assert out["verdict"] == "NOT FOUND" and out["linkShown"]
    assert out["hashB"] in out["link"] and out["hashA"] not in out["link"]


def test_a_field_changed_while_a_reply_is_on_its_way_does_not_enter_the_record_link() -> None:
    out = _run_page("edit")
    assert out["shown"] == "sha256 " + out["hashA"]
    assert out["hashA"] in out["link"]
    assert AGENT_A in out["link"] and "task-a" in out["link"]
    assert AGENT_B not in out["link"] and "task-b" not in out["link"]
