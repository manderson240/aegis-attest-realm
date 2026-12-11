// Verify an Aegis Attest record from the browser. Free reads over public RPC, no key, no wallet.
// The same checks as src/aegis_attest/client.py, so the page and the CLI agree.
(function (root) {
  const RPC = "https://rpc.onyx.testnets.gno.land:443";
  const REALM = "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest";
  const SAMPLE = {
    file: "review_onyx_1552732.md",
    subject: "g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql",
    task: "review:aegis-attest-onyx-1",
  };

  async function sha256Hex(bytes) {
    const d = new Uint8Array(await root.crypto.subtle.digest("SHA-256", bytes));
    return Array.from(d, (b) => b.toString(16).padStart(2, "0")).join("");
  }

  function hex(s) {
    return Array.from(new TextEncoder().encode(s), (b) => b.toString(16).padStart(2, "0")).join("");
  }

  // The realm cleans a task id this way before it builds the lookup key.
  function cleanTask(task) {
    return task.replace(/\r|\n/g, " ").replace(/\|/g, "/").trim().slice(0, 96);
  }

  // A stalled RPC must end in an error, never leave the page waiting or look like an answer.
  const TIMEOUT_MS = root.AEGIS_TIMEOUT_MS || 20000;

  async function qeval(expr) {
    const url = RPC + '/abci_query?path=%22vm/qeval%22&data=0x' + hex(REALM + "." + expr);
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
    let body;
    try {
      const res = await root.fetch(url, { signal: ctl.signal });
      if (!res.ok) throw new Error("RPC returned HTTP " + res.status);
      body = await res.json();
    } catch (e) {
      if (ctl.signal.aborted) throw new Error("The RPC timed out after " + TIMEOUT_MS / 1000 + " s. Try again.");
      throw e.message.startsWith("RPC returned HTTP") ? e : new Error("RPC request failed: " + e.message);
    } finally {
      clearTimeout(timer);
    }
    const base = body.result.response.ResponseBase;
    if (base.Error) throw new Error("qeval failed: " + JSON.stringify(base.Error));
    const bin = atob(base.Data || "");
    return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
  }

  // Checked here first, because VerifyEvidenceHash on chain panics on a malformed hash.
  async function verify(subject, task, digest) {
    subject = subject.trim();
    if (!/^g1[0-9a-z]{38}$/.test(subject)) throw new Error("The agent must be a g1 address.");
    task = cleanTask(task);
    if (!task || /["\\]/.test(task)) throw new Error("The task must be set and contain no double quote or backslash.");
    if (!/^[0-9a-f]{64}$/.test(digest)) throw new Error("The hash must be 64 hex characters.");
    const raw = await qeval('VerifyEvidenceHash("' + subject + '","' + task + '","' + digest + '")');
    return raw.startsWith("(true ");
  }

  async function summary() {
    const raw = await qeval("GetSummary()");
    const m = raw.match(/"([^"]*)"/);
    return m ? m[1] : raw;
  }

  async function score(subject) {
    const raw = await qeval('GetAgentScoreBps("' + subject + '")');
    const m = raw.match(/^\((-?\d+) int\)/);
    return m ? Number(m[1]) : null;
  }

  // A share link carries the agent, task and hash, so the person checking needs only their copy of the file.
  function shareLink(base, subject, task, digest) {
    return base + "?" + new URLSearchParams({ agent: subject, task: task, hash: digest }).toString();
  }

  // The realm's own call form in gnoweb, filled in with this file's hash, so recording it needs no typing.
  // The form prints the gnokey command that signs it. The score starts at 8000 and can be edited there.
  // The page opens on the sample agent and task, which are mine, so those two are left blank: a visitor
  // fills in their own address and task instead of adding a record to my agent by accident.
  function attestLink(subject, task, digest) {
    const page = "https://onyx.testnets.gno.land/" + REALM.replace(/^gno\.land\//, "") + "$help&";
    return page + new URLSearchParams({
      func: "SubmitAttestation",
      subject: subject === SAMPLE.subject ? "" : subject,
      taskOrMarketID: task === SAMPLE.task ? "" : task,
      evidenceSHA256: digest,
      scoreBps: "8000", summary: "attested from the verify page",
    }).toString();
  }

  // Null unless all three are present, so ?sample=1 links keep their meaning.
  function readShare(search) {
    const q = new URLSearchParams(search);
    const subject = q.get("agent"), task = q.get("task"), digest = q.get("hash");
    if (!subject || !task || !digest) return null;
    return { subject: subject.trim(), task: task, digest: digest.trim().toLowerCase() };
  }

  // Change one character a reader can see: the first ASCII letter at or after the middle of the file
  // has its case swapped. A file with no letter there gets its last byte changed instead.
  function changeOneByte(bytes) {
    const out = bytes.slice();
    const isLetter = (b) => (b >= 65 && b <= 90) || (b >= 97 && b <= 122);
    let i = Math.floor(out.length / 2);
    while (i < out.length && !isLetter(out[i])) i++;
    if (i >= out.length) i = out.length - 1;
    const before = out[i];
    out[i] = isLetter(before) ? before ^ 0x20 : before ^ 1;
    return { bytes: out, index: i, before: before, after: out[i] };
  }

  // Positions where two hex strings differ, so the page can highlight them.
  function diffPositions(a, b) {
    const out = [];
    for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) out.push(i);
    return out;
  }

  // 7864 basis points reads as 78.6%.
  function percent(bps) {
    return bps === null || bps === undefined ? "?" : (bps / 100).toFixed(1) + "%";
  }

  root.AegisVerify = { RPC, REALM, SAMPLE, sha256Hex, cleanTask, verify, summary, score, shareLink, attestLink, readShare, changeOneByte, diffPositions, percent };
})(globalThis);
