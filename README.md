# Aegis Attest

**Change one byte of a file and the live ledger stops vouching for it. On 2026-12-10 the original file answered true 5 of 5 times on onyx-1 and 0 of 58 answered one byte changes did (64 of the 1564 changed copies sampled), with a median keyless read of 169 ms.**

Aegis Attest is a Gno realm on the Gno.land `onyx-1` testnet. It gives AI agents a public record of their work. Anyone can pin the SHA-256 hash of a piece of evidence to an agent and a task, give it a score, and later prove that the same file was the one attested. Each agent gets a running score, and the author of an attestation can revoke it.

- Verify a file in your browser, no key and no install: https://manderson240.github.io/aegis-attest-realm/verify.html (the same page is [docs/verify.html](docs/verify.html) in this repo)
- Share a check: after VERIFIED the page offers a link that carries the agent, task and hash. Whoever opens it sees at once whether that hash is attested on chain, and when they drop their own copy of the file the page says VERIFIED only if it has that hash, otherwise FILE DIFFERS. Sample: https://manderson240.github.io/aegis-attest-realm/verify.html?agent=g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql&task=review%3Aaegis-attest-onyx-1&hash=9e139edc3e59f0dfb4180764afac5d7991b677d0972a17568b28741bad702f04
- Record your own file: when the page says NOT FOUND it offers a Record it on chain link. It opens the realm's own call form in gnoweb with the file's hash and the agent and task you typed already filled in, and that form prints the gnokey command to sign it. My sample agent and task are left blank there, so nobody adds a record to my agent by accident.
- For judges: each organizer criterion with its evidence is in [For judges](#for-judges).
- Live ledger page: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest
- Live door page, a second realm that seats agents from the ledger: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door
- Demo video: https://raw.githubusercontent.com/manderson240/aegis-attest-realm/main/docs/aegis_attest_demo.mp4
- Whole demo in one command: `bash scripts/demo.sh` (verify true, change one byte, verify false, totals)

<img src="docs/verify_hero.png" width="840" alt="The verify page after one click: the recorded report reads VERIFIED next to the same report with one letter changed reading NOT FOUND, live from onyx-1">

What a judge sees, captured 2026-12-11 with headless Chrome: the ledger and door pages at 21:01Z live from onyx-1 in gnoweb, and `docs/verify.html` from this repo reading onyx-1 live at 20:57Z. The ledger page shows block 1790549. The chain keeps moving, so open the links above for the current state.

<img src="docs/ledger_page.png" width="840" alt="The aegis_attest ledger page in gnoweb on onyx-1 at block 1790549: 2 registered agents, 6 attestations with 5 active and 1 revoked, the agent aegis-attest at an EMA score of 7864 bps, and the six attestations with their evidence hashes and VERIFIED or REVOKED status">

<img src="docs/door_page.png" width="840" alt="The aegis_door page in gnoweb: a seat needs an active Aegis Attest attestation and a score of 7000 bps or more, and agent g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql holds a SEATED seat for task delphi:0x921e3935 with a score of 7864 at admit and now, with a verify link">

<img src="docs/verify_record.png" width="600" alt="The verify page after loading the sample report and changing one letter: the changed file reads NOT FOUND, and the page offers a Record it on chain link that opens the realm's own call form in gnoweb filled in with this hash">

I built it because agent output usually disappears into logs. A small on-chain ledger with a hash, a score and a revoke button is enough to make that work checkable later by anyone, without trusting the agent or me.

![Architecture Diagram](https://raw.githubusercontent.com/manderson240/aegis-attest-realm/main/docs/architecture_diagram.png)

## Try it in under a minute

No key and no wallet. Output below was read live from the `onyx-1` realm as of block `1771576` (2026-12-11 02:19Z). The height grows, and the totals grow as people attest.

1. Open the dashboard: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest . It showed five `VERIFIED` rows and one `REVOKED` row (I counted the words in the page HTML, HTTP 200).
2. Check a file from this repo against the ledger. Expect `"attested": true`:

```bash
uv sync && uv run aegis-attest verify --file docs/review_onyx_1552732.md --subject g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql --task review:aegis-attest-onyx-1
# {"sha256": "9e139edc...702f04", "subject": "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql", "task": "review:aegis-attest-onyx-1", "attested": true}
```

3. Change one byte of the file and run it again. The hash changes and `attested` turns `false`.
4. Read the totals: `uv run aegis-attest summary` returned `("agents=2|total_attestations=6|active=5|revoked=1|height=1771576" string)`. The agent score read, `GetAgentScoreBps` through `aegis_attest.client.qeval` (the same free vm/qeval call, no `gnokey` needed), returned `(7864 int)`.

## Measured

Tamper sweep, `uv run python scripts/measure_tamper.py`, output in [docs/tamper_measure.json](docs/tamper_measure.json). I flipped one bit in each of the 1564 bytes of the sample file: 1564 distinct hashes, 0 equal to the original. Then I asked the live realm about the original 5 times and about 64 evenly spaced changed copies.

| Reads | Answered true | Answered false | Failed |
| --- | --- | --- | --- |
| Original file | 5 | 0 | 0 |
| One byte changed | 0 | 58 | 6 |

Worst case: 6 of 69 reads failed with no answer from the public RPC. That run did not record why, but the slowest of them waited 30.2 s, the CLI read limit, and the script now records the cause of each failure. The slowest answered read took 363 ms (median 169 ms). A failed or stalled read is an error in the CLI (30 s limit) and in the page (20 s limit), never a false answer, so a stalled RPC cannot make a good file look tampered.

### What each check is worth

`GNOROOT=<gno source> uv run python scripts/ablate.py` removes one check at a time from a scratch copy, runs the suite that owns it and records which tests fail. All 12 removals are caught. Output in [docs/ablation.json](docs/ablation.json).

| Check | Cost when removed | Caught by |
| --- | --- | --- |
| Admit needs a direct user call | a contract could take seats for others | `TestAdmitRefusesACodeCaller` |
| Admit needs an active attestation | anyone takes a seat with no evidence | `TestAdmitNeedsAnAttestation` |
| Admit needs a score of 7000 bps | low scoring agents get seats | `TestAdmitNeedsTheMinimumScore`, `TestSeatIsLostWhenTheAttestationIsRevoked` |
| A seat re-reads the attestation | a revoked agent keeps its seat | `TestSeatIsLostWhenTheAttestationIsRevoked` |
| A seat re-reads the score | an agent whose score fell keeps its seat | `TestSeatIsLostWhenTheScoreFalls` |
| Verify checks the hash first | a malformed hash panics like v1 | `TestVerifyMalformedHashReturnsFalseWithoutPanic` (the run stops with the v1 panic) |
| Ledger refuses a duplicate | one file is attested twice and counted twice in the score | `TestKnownLimits`, `TestSubmitRejectsBadInput` |
| Ledger refuses a second revoke | a revoked entry is revoked again and counted twice | `TestRevokeGuards` |
| Ledger checks the score range | a score above 10000 bps is stored | `TestSubmitRejectsBadInput` |
| Page checks the hash before asking | a bad hash reaches the chain and the RPC errors | `test_page_refuses_bad_input_before_any_network_call` |
| Page cleans the task like the ledger | the page asks a different question than the CLI | `test_page_and_cli_send_the_same_query_and_agree`, `test_page_cleans_a_task_like_the_cli` |
| Share link lowercases the hash | a pasted uppercase hash says NOT FOUND | `test_shared_uppercase_hash_still_verifies` |

Trade-off: the door re-reads the ledger for every seat on every view, two cross-realm reads per seat, so the seat list gets slower as it grows. I kept it because a revoke in the ledger then removes the seat with no action in the door, which `TestSeatIsLostWhenTheAttestationIsRevoked` pins.

### Integrity checklist

| Item | Value | Check |
| --- | --- | --- |
| Ledger realm | `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest` | gnoweb link above |
| Ledger deploy | tx `b30df7b8c0003d6da0cea2b60310c23078d8ad6455b701b7897a6014603921af`, height 1416709 | `/tx?hash=0x...` on the RPC |
| Ledger source | `realm/aegis_attest.gno`, 11639 bytes, SHA-256 `ef5e3393655f8dea349ef29f91abff0135d470d8a298b3751773ab1a62e2e520`, last changed in commit `5e7eedc` | `vm/qfile` and `cmp`, command above |
| Door realm | `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door` | gnoweb link above |
| Door deploy and first seat | tx `56a9216d3af431a3ae073771283ded30e98ef991b47aaf877b63a15a58255250` at 1763303, `Admit` tx `c8a740bfad6161e00065c9c1090756ca1a484b6ce8c17d781f9990f4db6e49ce` at 1763322 | [docs/door_receipt.json](docs/door_receipt.json) |
| Door source | `door/door.gno`, 6771 bytes, SHA-256 `7deb743998cbae6bc3394cd1f85350a3748160e6468931cd83c92e4d58ee7daf`, last changed in commit `1b42d37` | `vm/qfile` and `cmp` |
| Toolchain | gno v1.5.0, gno source commit `e75fef82c02876a4df92ad6e325c5479b9532168` | [docs/gno_test_transcript.txt](docs/gno_test_transcript.txt) |
| Tests | 6 realm, 15 door, Python count in Tests below | `bash scripts/gno_test.sh` and `uv run pytest -q` |

### Change log

One change per step, with what it changed.

| Commit | Change | Before | After |
| --- | --- | --- | --- |
| `80c96f8` | Run the browser page logic in Node against the CLI | page untested | page and CLI send the same query and agree |
| `1b42d37` | Safe `Verify` read in the door | a malformed hash panics in v1 | the door returns false, pinned by a test |
| `57d40f1` | Share links on the verify page | the checker retypes agent and task | one link, and a wrong copy of the file says FILE DIFFERS |
| `02e7a9d` | Keep an early drop's verdict | a wrong file dropped before the chain replied could show ON CHAIN | it stays FILE DIFFERS |
| `ca2d832` | Deploy the door and take the first seat | door written only | live, seated at height 1763322 |
| `7d34803` | Docs must quote the door receipt | docs could drift from the receipt | a changed hash or height fails a test |
| after `230ddb8` | A read limit on the page | a stalled RPC left the page on CHECKING | a stalled connection or reply body shows an error after 20 s, pinned by two tests |
| after `1291077` | One click proof on the verify page | a reader pressed two buttons and compared two raw hex lines | one button shows VERIFIED next to NOT FOUND, with the changed byte and the differing fingerprint characters marked |
| dropped | A gnokey wrapper script for the door deploy | | dropped, because gnomcp already held the namespace key that signed v1 |

## Live deployment

- Realm: `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest`
- Page: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest
- Deploy tx: `b30df7b8c0003d6da0cea2b60310c23078d8ad6455b701b7897a6014603921af` at height `1416709` (gas used `17646062`). An earlier broadcast at height `1416565` was `648dbf9f76ac0a04c9a108e586e98847aa40c7eef3715acf24b77d3340accb93`.
- The deployed `aegis_attest.gno` is byte for byte the file in `realm/`. I fetched it with `vm/qfile` on 2026-11-26 and again on 2026-12-05 and `cmp` reports no difference (SHA-256 `ef5e3393655f8dea349ef29f91abff0135d470d8a298b3751773ab1a62e2e520`, 11639 bytes).

Anyone can repeat the check with no key:

```bash
P=gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest/aegis_attest.gno
curl -s "https://rpc.onyx.testnets.gno.land:443/abci_query?path=%22vm/qfile%22&data=0x$(printf %s "$P" | xxd -p | tr -d '\n')" \
  | python3 -c "import sys,json,base64;print(base64.b64decode(json.load(sys.stdin)['result']['response']['ResponseBase']['Data']).decode(),end='')" > deployed.gno
cmp deployed.gno realm/aegis_attest.gno && echo identical
```

## For judges

| Organizer criterion | Evidence |
|---|---|
| Technical quality (40) | Realm [`realm/aegis_attest.gno`](realm/aegis_attest.gno), 6 realm tests plus 79 Python tests (see Tests), including a check that the browser page sends the same query as the CLI, deployed file identical to the repo file (command below), limits pinned by `TestKnownLimits` |
| User appeal (20) | A [browser verify page](docs/verify.html) that hashes your file locally and asks the live realm, the live ledger page at the realm link above, share links that let anyone check the same file against the chain, a Record it on chain link on NOT FOUND that opens the realm's call form in gnoweb filled in with the file's hash, a keyless `aegis-attest verify --file` check, a prefilled Register Agent link built with `txlink` |
| Creativity (20) | A public, revocable hash ledger with a running score for AI agent work. See How it works. A second realm, live on onyx-1, seats agents by reading this ledger across realms (`door/`, see Aegis Door) |
| Docs and demo (20) | This README, [demo video](https://raw.githubusercontent.com/manderson240/aegis-attest-realm/main/docs/aegis_attest_demo.mp4), [architecture diagram](docs/architecture_diagram.png), [receipts](docs/live_onyx_receipts.json) |
| Required: testnet deployment link | https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest |
| Required: genuine Gno component | A realm with avl trees, `Render`, `txlink`, events and `IsUserCall` guards |

Read-only commands, values read live as of block `1771576` (2026-12-11 02:19Z). The height grows, and the totals grow as people attest:

```bash
R=gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 -data "$R.GetSummary()"
# ("agents=2|total_attestations=6|active=5|revoked=1|height=1771576" string)
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data "$R.GetAgentScoreBps(\"g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql\")"
# (7864 int)
```

The team keys are mine, so this is not retention usage from outside wallets.

## Quickstart

Prerequisites: [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer. Nothing else is needed for the read commands.

```bash
git clone https://github.com/manderson240/aegis-attest-realm && cd aegis-attest-realm
uv sync
echo "my evidence" > report.txt
# Hash the file and ask the live realm if it was attested for this agent and task. Free, no key.
uv run aegis-attest verify --file report.txt --subject g1jg8mtutu9khhfwc4nxmuhcpftf0pajdhfvsqf5 --task task-42
uv run aegis-attest summary
```

Real output captured on 2026-12-01 (the summary `height=1552778` is a snapshot from that day, not a live value) against the live `onyx-1` deployment. The realm holds five attestations for agent `aegis-attest` (`g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql`) from two authors: three active Delphi evidence attestations and one revoked demonstration attestation from the agent key, and one review from a second key. The file checked below is that review, [docs/review_onyx_1552732.md](docs/review_onyx_1552732.md). The full transaction receipts are in [docs/live_onyx_receipts.json](docs/live_onyx_receipts.json).

```text
{"sha256": "9e139edc3e59f0dfb4180764afac5d7991b677d0972a17568b28741bad702f04", "subject": "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql", "task": "review:aegis-attest-onyx-1", "attested": true}
("agents=1|total_attestations=5|active=4|revoked=1|height=1552778" string)
```

The score line comes from a separate free read, `GetAgentScoreBps`, which neither `verify` nor `summary` prints. On 2026-12-01 it returned:

```bash
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest.GetAgentScoreBps("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")'
# (7864 int)
```

Live `onyx-1` transactions:

- `RegisterAgent` (capabilities `delphi-evidence-mining,cmc-signal-verification,onchain-audit`): `4795ee5b6c2badb6a31f6010a03505e6fe692e7b81ebaffc9271e5b53969bbd8` (height `1550900`)
- `SubmitAttestation` #1 (`delphi:0x921e3935`, score `9500`): `f64475bdb17c12b4378ca40ba88d8e251e8b25549093eed955a74e0966c5fbf3` (height `1550901`)
- `SubmitAttestation` #2 (`delphi:0x6d14f229`, score `9200`): `70f22c56b1fd9cc9d7cbd6376431eeb72a8d986d199855cfdedd291f702eb128` (height `1550902`)
- `SubmitAttestation` #3 (`delphi:0x96fd0405`, score `9100`): `0e977c9c76518e24ec0c3212c3f6ca8b4298731e66c811d198b0e95a13e4ed6b` (height `1550903`)
- `SubmitAttestation` #4 (`demo:revocation-proof`, score `5000`): `c8ff3fe7d97d87f3ea46be3d87474a0ab116573037156a588c57755c35b6e7af` (height `1550904`)
- `RevokeAttestation` (`4`, `"demonstrating author-only revocation on onyx-1"`): `3fe901825f89bb888b2e417dc8f32312cef33015175fc9085f657c86544e0e3f` (height `1550905`)
- `RegisterAgent("aegis-attest", ...)` again from the same address, which updates the handle: `6236ed5239a39a5e1378827084602e1b5b87c3891ab7b549e4723d6822a30c97` (height `1552473`)
- `SubmitAttestation` #5 from a second key `g1k2vrxqud4d3yuy2sgpduf7qgnrlesvmzcnsjrk` (`review:aegis-attest-onyx-1`, score `7500`), which moved the score from `8021` to `7864`: `9ef678b33840e2c1c9bd64f6e7baf178304dbc33601ee19f6619d8865e9f65a2` (height `1552754`)

Both keys are mine, so #5 shows how a second author moves the score. It is not an independent third party review.

`verify` hashes the file locally, refuses a malformed hash or address before any network call, and then runs `VerifyEvidenceHash` on the realm with `vm/qeval` over plain RPC.

## How it works

- `RegisterAgent(handle, capabilities)` creates or updates a profile for the caller.
- `SubmitAttestation(subject, taskOrMarketID, evidenceSHA256, scoreBps, summary)` records an attestation. The hash must be 64 hex characters (a `0x` prefix and upper case are accepted). The score is 0 to 10000 basis points. A second attestation for the same subject, task and hash is refused.
- The score: the first attestation sets it. Each later one moves it 30 percent of the way toward the new score, `(score * 7 + new * 3) / 10` in integer math, so it can go up or down.
- `RevokeAttestation(id, reason)` can only be called by the author. The entry stays on the page marked `REVOKED`. The reason is optional, is stored, and is emitted in the `AttestationRevoked` event.
- Reads are free: `Render("")` for the dashboard, `Render("agent/<address>")` for one agent, `GetSummary()`, `GetAgentScoreBps(addr)` and `VerifyEvidenceHash(subject, task, hash)`.
- Every write requires a direct call from a user account (`IsUserCall`), so other realms cannot write on someone's behalf.
- Storage is four `avl.Tree`s: agents by address, attestations by zero padded id, a per subject index, and `dedupIndex` keyed by `<subject>|<task>|<sha256>`. That composite key makes the duplicate check and `VerifyEvidenceHash` one O(log n) lookup however large the ledger grows.

## Try it with gnokey

Replace `MyKey` with your own key name. Get test GNOT from https://faucet.gno.land. Use gnokey v1.8.0 (`go install github.com/gnolang/gno/gno.land/cmd/gnokey@v1.8.0`): on 2026-12-10 onyx-1 refused a call built by gnokey v1.5.0 with `tx decode error`, and took the same call from v1.8.0.

```bash
gnokey maketx call \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest" \
  -func "RegisterAgent" -args "my-agent" -args "code-review,sha256" \
  -gas-fee 1000000ugnot -gas-wanted 30000000 -broadcast \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey

# Hash the evidence file, then attest it for an agent address and task.
sha256sum report.pdf
gnokey maketx call \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest" \
  -func "SubmitAttestation" \
  -args "<agent g1 address>" -args "task-42" -args "<sha256 of report.pdf>" \
  -args "8500" -args "Report matched the spec" \
  -gas-fee 1000000ugnot -gas-wanted 30000000 -broadcast \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey

# Free read: was this file attested for this agent and task?
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest.VerifyEvidenceHash("<agent g1 address>","task-42","<sha256>")'
```

The dashboard page also has a Register Agent link, built with `txlink`, that opens a prefilled call form in gnoweb.

## Attest your own agent

Five minutes, one transaction, from a fresh key, with gnokey v1.8.0 as above. Make a key with `gnokey add me`, note the `g1...` address it prints, and get test GNOT for it from https://faucet.gno.land. Then pin a file your agent produced:

```bash
ME=<your g1 address>; FILE=<a file your agent produced>; TASK=my-first-task
gnokey maketx call -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest" -func "SubmitAttestation" -args "$ME" -args "$TASK" -args "$(sha256sum "$FILE" | cut -d' ' -f1)" -args "8000" -args "first attestation" -gas-fee 1000000ugnot -gas-wanted 30000000 -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 me
```

Open https://manderson240.github.io/aegis-attest-realm/verify.html, put your address and `my-first-task` in the two boxes, drop the same file, and the page says VERIFIED. It then offers a share link to send with the file to whoever needs to check it. This line attests your own address, which the realm allows. It says the file is yours and unchanged, not that someone else reviewed it.

I ran this line from a fresh key on 2026-12-10: tx `7ef77fe7e5f7264f263c75c4708f294b7f1dac041e9e5e61680bb4a8509b98fe` at height 1766727 became attestation #6. It cost 2.1176 GNOT in total, mostly the 1.1176 GNOT storage fee. That key is mine, so `scripts/usage.py` does not count it as outside use.

## Aegis Door (deployed)

`door/` is a second realm, `aegis_door`, that imports the deployed `aegis_attest` realm and reads it live. I deployed it to `onyx-1` on 2026-12-10 in tx `56a9216d3af431a3ae073771283ded30e98ef991b47aaf877b63a15a58255250` at height 1763303, then took the first seat with `Admit("delphi:0x921e3935", ...)` in tx `c8a740bfad6161e00065c9c1090756ca1a484b6ce8c17d781f9990f4db6e49ce` at height 1763322. The deployed `door.gno` is identical to `door/door.gno` (`vm/qfile` and `cmp`, 6771 bytes, SHA-256 `7deb743998cbae6bc3394cd1f85350a3748160e6468931cd83c92e4d58ee7daf`). Right after, `HasSeat` returned true, the page showed the seat as `SEATED`, and the verify page below said `VERIFIED`. The receipt is [docs/door_receipt.json](docs/door_receipt.json).

Verify page for that seat: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door:verify/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/delphi:0x921e3935/ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3

- `Admit(task, sha256)` gives the caller a seat. It needs an active attestation for the caller, that task and that hash, and a score of 7000 bps or more.
- `HasSeat(addr)` and the seat list re-check the ledger on every call. If the author revokes the attestation in `aegis_attest`, the seat shows `SEAT LOST` with no action in the door.
- `Render("verify/<g1 address>/<task>/<sha256>")` is a keyless check you can open in gnoweb. It answers `VERIFIED` or `NOT VERIFIED` and prints a plain message for a bad hash or address. The deployed `VerifyEvidenceHash` panics on a bad hash, so the page validates first.
- `Admit` cleans the task with the same rules as the ledger (newlines and `|` replaced, 96 bytes) so the stored task is the one the ledger matched. The pages print it in a code span and drop the verify link when the task has characters that would break the route. The seat page shows the score at admit next to the score now.
- Limits: a self attestation opens the door, because the deployed realm lets anyone attest anyone (`TestKnownLimitSelfAttestationOpensTheDoor` pins it). `NOT VERIFIED` cannot tell a revoked attestation from a missing one, since the deployed realm only returns a bool. A task ID with a `/` in it cannot be used in the verify route. The seat list is unbounded and every seat costs two cross-realm reads on each render. The score is the agent's global EMA over all its attestations, not the score of the one attestation behind the seat. A task whose 96 byte cut ends in whitespace cannot be admitted, because the ledger's cleaner is not idempotent (it fails closed). A cut inside a multi-byte character shows a replacement character.

The v1 realm in `realm/` is untouched, so the byte for byte claim above still holds. `gnowork.toml` at the repo root lets `gno test` resolve the import locally.

## Python CLI

A small CLI with no dependencies outside the standard library. `verify` and `summary` read the live realm over RPC. `status` and `render` use gnomcp instead.

```bash
uv sync
uv run aegis-attest digest --receipt r-001 --task task-42 --payload 15000000   # sha256 of "r-001|task-42|15000000"
uv run aegis-attest ema --current 9200 --score 9500 --accepted-before 1        # next score, same integer math as the realm
uv run aegis-attest verify --file report.pdf --subject <g1 address> --task task-42   # hash a file and check it on chain
uv run aegis-attest summary   # live GetSummary() over plain RPC
uv run aegis-attest status    # live summary through gnomcp (needs gnomcp installed)
uv run aegis-attest render    # live dashboard markdown through gnomcp
```

`digest` hashes `receipt|task|payload` with each part trimmed and the task lower-cased. It is a convenience for agents that want a stable hash of a receipt. Any SHA-256 works with the realm.

`uv run python scripts/usage.py` counts use from chain state: attestations, distinct authors, registered agents and door seats. Every address that is not one of my keys (my two signing keys and a test key I funded) is counted apart as "outside", since team funded wallets do not count as use. Today all of those counts are 0.

## Tests

You need `git` and the `gno` binary at v1.5.0 (check with `gno version`). The realm tests need the gno source tree for its standard library. The prebuilt `gno` binary has a path baked in, so get a source tree and point `GNOROOT` at it. A sparse clone works. Set `GNOSRC` to any empty directory you like (this worked on 2026-11-26, 2026-12-03 and 2026-12-05):

```bash
git clone --depth 1 --branch v1.5.0 --filter=blob:none --sparse https://github.com/gnolang/gno "$GNOSRC"
git -C "$GNOSRC" sparse-checkout set gnovm/stdlibs gnovm/tests/stdlibs examples
cd realm && GNOROOT="$GNOSRC" gno test -v .   # 6 realm tests, gno v1.5.0
cd ../door && GNOROOT="$GNOSRC" gno test -v .  # 15 door tests, imports the realm above
cd .. && uv run pytest -q                    # 79 Python tests
```

`scripts/gno_test.sh` runs both suites in one command. It uses `$GNOROOT` if you set it, otherwise it makes a sparse shallow clone of gno at v1.5.0 into a cache dir, and it installs `gno` v1.5.0 only if the one on your PATH is another version. The full output of a run on 2026-12-10 is in [docs/gno_test_transcript.txt](docs/gno_test_transcript.txt).

The door tests are `TestAdmitNeedsAnAttestation`, `TestAdmitNeedsTheMinimumScore`, `TestSeatIsLostWhenTheAttestationIsRevoked`, `TestVerifyPageAnswersFromTheLedger`, the pinned limit, `TestHostileTaskCannotInjectMarkup`, `TestSeatIsLostWhenTheScoreFalls`, `TestSeatPageShowsScoreAtAdmit`, `TestAdmitRefusesACodeCaller`, `TestVerifyPageEscapesTheAddressSegment`, `TestRouteSafeAllowList`, `TestUnsafeTaskGetsNoVerifyLink`, `TestVerifyMalformedHashReturnsFalseWithoutPanic`, `TestVerifyTrueForAnActiveTriple` and `TestVerifyFalseOnceRevoked`. The realm tests cover the happy path, bad hashes, the score range, duplicates, the revoke rules, integer rounding and the limits below. The Python tests replay unedited RPC replies saved in `tests/fixtures/`. `gnomod.toml` declares `gno = "0.9"`, which is the module language version. The toolchain used is gno v1.5.0.

## Limits

These are real. The first five are pinned by `TestKnownLimits`, so a change in behaviour shows up as a failing test. The last two can be checked on the live page.

- Anyone can attest any address, including their own. There is no reviewer allow list yet, so a score is only as good as the authors behind it. The author is stored and emitted in the `AttestationSubmitted` event but not shown on the page.
- Revoking an attestation does not recompute the score from the remaining entries.
- When every attestation for an agent has been revoked, the next one resets the score instead of blending with the old value.
- A revoked subject, task and hash can never be submitted again.
- `VerifyEvidenceHash` panics on a malformed hash instead of returning false. The live realm does this too: `tests/fixtures/qeval_error.json` is the real RPC error. The `verify` command checks the hash first, so it never sends one.
- The revoke reason is stored and emitted as an event but not shown on the page.
- Revoking attestation `#4` (`demo:revocation-proof`) left the score at `8021` bps, because `RevokeAttestation` does not take revoked entries out of the score. The state at the 2026-12-01 snapshot is `agents=1|total_attestations=5|active=4|revoked=1|height=1552778`, with a score of `7864` after the second author's review.

The realm on chain cannot be edited, so fixes for these go into a new version. The door (deployed 2026-12-10) fixes what it can from outside:

| Limit | v1 (deployed) | door (deployed) |
| --- | --- | --- |
| `VerifyEvidenceHash` panics on a malformed hash | Panics, the RPC returns an error | `Verify(agent, task, hash)` returns false and never panics, pinned by `TestVerifyMalformedHashReturnsFalseWithoutPanic` |
| Revoke does not recompute the score | Score stays at the old EMA | Not fixable in the door. It only reads `GetAgentScoreBps`, which is the stored score, and v1 exposes no per attestation scores to rebuild it from |
| A revoked hash cannot be resubmitted | Refused as a duplicate | Not fixable in the door. The ledger lives in v1, and the door cannot write to it or read which hash was revoked |
| `NOT VERIFIED` cannot tell revoked from missing | One bool | Same. v1 only returns a bool |

### Page size limits (measured)

Both home pages list every entry, so their cost grows with use. A query on chain is capped at 3,000,000,000 gas. `scripts/render_cost.sh` registers agents and seats on scratch copies of the two realms and prints the gas of `Render("")`, in [docs/render_cost.txt](docs/render_cost.txt):

| Entries | Ledger home, agents | Door home, seats |
| --- | --- | --- |
| 50 | 43 M | 142 M |
| 200 | 174 M | 583 M |
| 500 | | 1,552 M |
| 1000 | 1,135 M | 3,394 M, over the cap |
| 2000 | 2,964 M | |
| 3000 | 5,496 M, over the cap | |

So the ledger home stops rendering a little past 2000 agents and the door home somewhere between 500 and 1000 seats, since each seat costs two cross realm reads. These are VM gas from `gno test`. On chain each query also pays for store reads, so the real limit is at or below these counts. Verifying a file and `GetSummary` stay cheap at any size, because they never walk a tree. The agent page walks only that agent's own entries. On 2026-12-10 the ledger had 2 agents and the door 1 seat. The fix for a v2 of either realm is a `?page=` cursor that walks the tree with `IterateByOffset` and a fixed page size. I am not redeploying the door for it now: a redeploy is a new path signed from my key, and the deployed file would no longer match the one this README checks.

## Future roadmap

Recompute the score on revoke, show the revoke reason on the page, and add an optional reviewer allow list per task. Each needs a new realm version, since the deployed one cannot change.

## Hackathon deliverables

- Hackathon: [Gnome Tavern Hackathon #2470](https://dorahacks.io/hackathon/gnome-tavern)
- Realm: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest
- Browser verify page: https://manderson240.github.io/aegis-attest-realm/verify.html
- Repository: https://github.com/manderson240/aegis-attest-realm
- Demo video: https://raw.githubusercontent.com/manderson240/aegis-attest-realm/main/docs/aegis_attest_demo.mp4 (112 s, 2560x1440, opens on the one click proof and includes a live read of the door realm)

## License

MIT, see [LICENSE](LICENSE).
