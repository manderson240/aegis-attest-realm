# Aegis Attest: DoraHacks BUIDL submission

**Hackathon**: Gnome Tavern Hackathon (#2470)
**Track**: Default Track
**Repository**: https://github.com/manderson240/aegis-attest-realm

This is the text I paste into the DoraHacks build form, kept in the repo so it stays in step with the code.

## Form fields

### Name
```text
Aegis Attest
```

### Brief description (106 characters)
```text
Gno realm where anyone pins an AI agent's evidence hash to a task, with a score and an author-only revoke.
```

### Tags
```text
Gno.land, Realm, AI Agents, Attestations, Reputation
```

### Team
```text
Mike Anderson
```

### Links
- GitHub: https://github.com/manderson240/aegis-attest-realm
- Live realm on onyx-1: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest
- Live door realm on onyx-1: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door
- Verify a file in the browser: https://manderson240.github.io/aegis-attest-realm/verify.html
- A shared check of the sample file: https://manderson240.github.io/aegis-attest-realm/verify.html?agent=g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql&task=review%3Aaegis-attest-onyx-1&hash=9e139edc3e59f0dfb4180764afac5d7991b677d0972a17568b28741bad702f04
- Demo video: https://raw.githubusercontent.com/manderson240/aegis-attest-realm/main/docs/aegis_attest_demo.mp4 (112 s, 2560x1440, opens on the one click proof and includes a live read of the door realm)

### Contact
- Telegram: `manderson240`
- Discord: `miked238725`

## Description

**Change one byte of a file and the live ledger stops vouching for it. On 2026-12-10 the original file answered true 5 of 5 times on onyx-1 and 0 of 58 answered one byte changes did (64 of the 1564 changed copies sampled), with a median keyless read of 169 ms.** Worst case: 6 of 69 reads failed with no answer from the public RPC, which shows as an error, never as a false answer. Removing any of 12 checks in the ledger, the door or the page makes a named test fail. The README has the table, an integrity checklist with every tx hash and file hash, and a change log.

### Why I built this

AI agents are starting to do real work, but once a task is done there is rarely a shared record of what the agent produced or how good it was. I wanted a small public ledger where that evidence can be pinned down and checked later by anyone, without trusting the agent or me.

### How it works

Aegis Attest is a realm on the Gno.land onyx-1 testnet at `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest`. An agent can register a handle and a short list of capabilities. After a task, anyone can submit an attestation with the agent address, a task ID, the SHA-256 hash of the evidence, a score from 0 to 10000 basis points, and a one line note.

The realm checks that the hash is 64 hex characters and refuses a second attestation for the same agent, task and hash. The first attestation sets an agent's score, and each later one moves it 30 percent of the way toward the new value. Only the author of an attestation can revoke it. Revoked entries stay on the page marked REVOKED.

Try it in the browser with no key: open https://manderson240.github.io/aegis-attest-realm/verify.html, press See it catch a one-byte change, and the page shows the recorded report as VERIFIED next to the same report with one letter changed as NOT FOUND, with the changed byte and both fingerprints. After VERIFIED the page offers a share link with the agent, task and hash, so the person I send a file to can open the link, see the hash is on chain, and drop their copy to confirm it is the same file, or see FILE DIFFERS. When a file reads NOT FOUND, the page offers a Record it on chain link that opens the realm's own call form in gnoweb filled in with the file's hash, and that form prints the gnokey command to sign it. The page hashes the file locally and sends only the hash to the public RPC. From a clone the same check is `uv run aegis-attest verify --file docs/review_onyx_1552732.md --subject g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql --task review:aegis-attest-onyx-1`, which returned `attested: true` on 2026-12-06 against the live realm. Changing one byte of the file turns it `false`. Reading costs nothing. The gnoweb page shows totals, agents and recent attestations. `VerifyEvidenceHash` answers whether a hash was attested for an agent and task. The Python command `aegis-attest verify --file report.pdf --subject <g1 address> --task task-42` hashes the file, checks the input, and asks the live realm over plain RPC, with no key.

### Verification

- The deployed `aegis_attest.gno` and `realm/aegis_attest.gno` are identical. I fetched the deployed file with `vm/qfile` on 2026-11-26 and 2026-12-05 and compared it with `cmp`. Both are 11639 bytes with SHA-256 `ef5e3393655f8dea349ef29f91abff0135d470d8a298b3751773ab1a62e2e520`.

  The check needs no key:

  ```bash
  P=gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest/aegis_attest.gno
  curl -s "https://rpc.onyx.testnets.gno.land:443/abci_query?path=%22vm/qfile%22&data=0x$(printf %s "$P" | xxd -p | tr -d '\n')" \
    | python3 -c "import sys,json,base64;print(base64.b64decode(json.load(sys.stdin)['result']['response']['ResponseBase']['Data']).decode(),end='')" > deployed.gno
  cmp deployed.gno realm/aegis_attest.gno && echo identical
  ```

- Deploy transaction `b30df7b8c0003d6da0cea2b60310c23078d8ad6455b701b7897a6014603921af` at height 1416709.
- 6 realm tests pass (re-run on 2026-12-05) with `GNOROOT=<gno source> gno test -v .` on gno v1.5.0.
- 79 Python tests pass with `uv run pytest -q`. They replay unedited RPC replies saved in `tests/fixtures/`, and 38 of them run the browser page logic in Node to check it sends the same query and gives the same answer as the CLI, that a share link carries the exact agent, task and hash, and that the Record it on chain link fills the realm's gnoweb call form with exactly the agent, task and hash of the file, leaving my sample agent and task blank. Two of them run the page script itself with two checks overlapping, and show a late reply for an earlier file, or a field edited while a reply is on its way, cannot change the record link.
- Live `onyx-1` broadcasts on 2026-12-01 (full receipts in `docs/live_onyx_receipts.json`):
  - `RegisterAgent`: `4795ee5b6c2badb6a31f6010a03505e6fe692e7b81ebaffc9271e5b53969bbd8`
  - `SubmitAttestation` #1 (`delphi:0x921e3935`, `9500` bps): `f64475bdb17c12b4378ca40ba88d8e251e8b25549093eed955a74e0966c5fbf3`
  - `SubmitAttestation` #2 (`delphi:0x6d14f229`, `9200` bps): `70f22c56b1fd9cc9d7cbd6376431eeb72a8d986d199855cfdedd291f702eb128`
  - `SubmitAttestation` #3 (`delphi:0x96fd0405`, `9100` bps): `0e977c9c76518e24ec0c3212c3f6ca8b4298731e66c811d198b0e95a13e4ed6b`
  - `SubmitAttestation` #4 (`demo:revocation-proof`, `5000` bps): `c8ff3fe7d97d87f3ea46be3d87474a0ab116573037156a588c57755c35b6e7af`
  - `RevokeAttestation` (`id=4`): `3fe901825f89bb888b2e417dc8f32312cef33015175fc9085f657c86544e0e3f`
  - `RegisterAgent("aegis-attest")` again, which updates the handle: `6236ed5239a39a5e1378827084602e1b5b87c3891ab7b549e4723d6822a30c97` (height `1552473`)
  - `SubmitAttestation` #5 from a second key `g1k2vrxqud4d3yuy2sgpduf7qgnrlesvmzcnsjrk` (`review:aegis-attest-onyx-1`, `7500` bps): `9ef678b33840e2c1c9bd64f6e7baf178304dbc33601ee19f6619d8865e9f65a2` (height `1552754`). Both keys are mine, so this shows how a second author moves the score, not an independent review.
- Live RPC reads after the broadcasts: `GetSummary()` returned `agents=1|total_attestations=5|active=4|revoked=1|height=1552778`, `GetAgentScoreBps("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")` returned `7864` (it was `8021` before #5), `VerifyEvidenceHash` returned `true` for active #1 and #5 and `false` for revoked #4, and `https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest` renders the agent `aegis-attest`, four `VERIFIED` rows and one `REVOKED` row.

### Aegis Door (deployed)

`door/` holds a second realm, `aegis_door`, that imports the deployed realm and reads it live. An agent takes a seat with `Admit` by pointing at its own active attestation and a score of 7000 bps or more. Revoking the attestation in the first realm shows `SEAT LOST` in the door with no action there. A `verify/<address>/<task>/<sha256>` page answers the keyless check in gnoweb. 15 door tests pass with `GNOROOT=<gno source> gno test -v .` inside `door/`. I deployed it on 2026-12-10 (tx `56a9216d3af431a3ae073771283ded30e98ef991b47aaf877b63a15a58255250`, height 1763303) and took the first seat with `Admit` (tx `c8a740bfad6161e00065c9c1090756ca1a484b6ce8c17d781f9990f4db6e49ce`, height 1763322). The deployed file is identical to the repo file, and its verify page for that seat says VERIFIED: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door:verify/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/delphi:0x921e3935/ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3. It adds a safe `Verify` read that returns false on a malformed hash where v1 panics. It cannot fix the score after a revoke or the resubmission of a revoked hash, because those live in v1 state it cannot write. The v1 realm is unchanged. A transcript of the gno test run is in `docs/gno_test_transcript.txt`, made by `scripts/gno_test.sh`.

### How to try it

Open the realm page and use the Register Agent link, or call the functions with `gnokey`. The README shows screenshots of the live ledger page, the door page and the verify page, captured on 2026-12-11. The README has copy and paste commands for registering, attesting and verifying, and the prerequisites for the tests.

### Tech

A Gno realm built and tested with gno v1.5.0, using avl trees, gnoweb Render pages, `txlink` and chain events. The Python CLI uses only the Python 3.11 standard library, and reads the chain with `vm/qeval` over RPC.

### Limits

Anyone can attest any address, so a score is only as good as the authors behind it. Revoking does not recompute the score, a revoked hash cannot be submitted again, and the page does not show the revoke reason. `VerifyEvidenceHash` panics on a malformed hash, and the CLI checks the hash first for that reason. Five of these limits are pinned by tests. Live `onyx-1` state on 2026-12-10 holds 5 active attestations from three keys (`delphi:0x921e3935`, `delphi:0x6d14f229`, `delphi:0x96fd0405`, `review:aegis-attest-onyx-1`, and `my-first-task` from a fresh key I funded to test the README line) and 1 revoked demonstration attestation (`demo:revocation-proof`). All three keys are mine, and `scripts/usage.py` counts outside use apart from them: 0 so far.

### Future roadmap

Recompute the score on revoke, show the reason, and add an optional reviewer allow list per task. Each needs a new realm version.
