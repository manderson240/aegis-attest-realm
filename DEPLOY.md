# Deploy the Aegis Door realm

## Status

| Piece | State | How to check |
|---|---|---|
| `aegis_attest` realm | Deployed on `onyx-1`, tx `b30df7b8c0003d6da0cea2b60310c23078d8ad6455b701b7897a6014603921af` at height 1416709 | `cmp` check in README, identical on 2026-12-05 |
| `aegis_door` realm (`door/`) | Not deployed. Tests pass locally, 15 of 15 | steps below |

I have not run any step below. I could not, because deploying needs the key that owns the namespace.

## Before you start

- The package path is `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door`. The address in the path is the namespace, so the signing key must be the key for `g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql`, the same one that deployed `aegis_attest`. Any other key will be refused.
- That key needs test GNOT from https://faucet.gno.land. Replace `MyKey` with its name in your keyring.
- Run `gnokey maketx addpkg -h` first and confirm the flag names match your gnokey version. If the chain asks for a storage deposit, the v1.5.0 flag is `-max-deposit`, for example `-max-deposit 10000000ugnot`.

## Checked on 2026-12-10 (free reads, nothing signed)

- The flags used below (`-pkgpath`, `-pkgdir`, `-func`, `-args`, `-gas-fee`, `-gas-wanted`, `-broadcast`, `-chainid`, `-remote`) are the ones gnokey v1.5.0 registers in its source.
- The three packages the door imports (`p/moul/txlink/v0`, `p/nt/avl/v0`, `p/nt/ufmt/v0`) exist on onyx-1.
- `aegis_door` is not on chain yet, so the path is free.
- `VerifyEvidenceHash` for the step 4 agent, task and hash returns true, and the score is 7864, so `Admit` should pass both checks.
- The `:verify/...` page shape answers `VERIFIED` on the live `aegis_attest` realm.

## Steps

1. Re-run the tests with `scripts/gno_test.sh` (see README, Tests). Both must pass: 6 realm tests, 15 door tests. `docs/gno_test_transcript.txt` shows a passing run.

2. Deploy the door from the repo root:

```bash
gnokey maketx addpkg \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door" \
  -pkgdir ./door \
  -gas-fee 1000000ugnot -gas-wanted 100000000 \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey
```

Keep the printed tx hash and height. If gas runs out, raise `-gas-wanted`.

3. Check it is live. These are free reads:

```bash
curl -s https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door | head -c 400
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door.HasSeat("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")'
# expect false before Admit
```

4. Take one seat, so the page shows a real entry. The agent `g185...` holds an active attestation for task `delphi:0x921e3935` with this hash (from `docs/live_onyx_receipts.json`), and its score of 7864 clears the 7000 line:

```bash
gnokey maketx call \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door" \
  -func "Admit" \
  -args "delphi:0x921e3935" \
  -args "ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3" \
  -gas-fee 1000000ugnot -gas-wanted 30000000 \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey
```

5. Check the seat and the keyless verify page:

```bash
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door.HasSeat("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")'
# expect true
```

Open this in a browser, it should say `VERIFIED`:

https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door:verify/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/delphi:0x921e3935/ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3

If gnoweb on this chain uses a different separator for render paths, open the door page and follow its own verify link instead.

## After it works

- Paste the door page link into the DoraHacks BUIDL as a second live link: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door
- Tell me the door tx hash and height. I will then replace "written, not deployed" in README.md and BUIDL_SUBMISSION.md with the real receipt, and only then push.
- If step 2 fails, do not edit the realm on chain. Send me the error text.

The main entry link stays the `aegis_attest` page, which is already live.
