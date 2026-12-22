import { createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";
import fs from "node:fs";
import assert from "node:assert/strict";
import { verifyReceipt } from "./guard.mjs";
const { network, address, transactions, reads } = JSON.parse(
  fs.readFileSync("evidence.json"),
);
const client = createClient({ chain: studionet });
assert.equal(network, 61999);
assert.equal(await client.getChainId(), network);
assert.equal(
  await client.getContractCode(address),
  fs.readFileSync("contract.py", "utf8"),
);
assert.equal(transactions[0].method, "deploy");
for (const item of transactions) {
  const tx = await client.getTransaction({ hash: item.hash });
  verifyReceipt(tx, item, address);
  console.log(item.method, item.hash, tx.statusName, tx.result_name);
}
for (const { method, args, expected } of reads) {
  const record = JSON.parse(
    await client.readContract({
      address,
      functionName: method,
      args,
      transactionHashVariant: "latest-final",
    }),
  );
  for (const [field, value] of Object.entries(expected))
    assert.deepEqual(record[field], value, method + "." + field);
  console.log(method, args.join(" "), "verified");
}

// Reconstruct each grade from the signed pre-appeal inputs and the public
// decision vector. A fixed evidence snapshot alone cannot check this linkage.
for (const {
  method,
  args: [key],
  expected: r,
} of reads) {
  if (method !== "appeal") continue;
  const opened = transactions.find(
    (t) =>
      t.method === "open_case" &&
      t.signer.toLowerCase() + "/" + t.args[0] === key,
  );
  assert(opened);
  const [, text, options, original, otherItems, threshold, roster] =
    opened.args;
  assert.equal(r.passage, text);
  assert.deepEqual(r.options, JSON.parse(options));
  assert.deepEqual(
    [r.original, r.other_items, r.threshold],
    [original, otherItems, threshold],
  );
  const members = JSON.parse(roster);
  const confirmed = transactions
    .filter((t) => t.method === "confirm" && t.args[0] === key && t.args[1])
    .map((t) => t.signer.toLowerCase())
    .sort();
  assert.deepEqual(confirmed, members.map((x) => x[0].toLowerCase()).sort());
  assert.deepEqual(confirmed, Object.keys(r.members).sort());
  assert.equal(
    transactions.filter((t) => t.method === "decide" && t.args[0] === key)
      .length,
    1,
  );
  assert.equal(r.phase, "FINAL");
  assert.equal(r.mask.length, r.options.length);
  assert(r.mask.every((m) => m === "YES" || m === "NO"));
  const accepted = r.mask.flatMap((m, i) => (m === "YES" ? [i] : []));
  assert.deepEqual(r.accepted, accepted);
  assert.equal(r.total, otherItems + Number(accepted.length > 0));
  assert.equal(
    r.ruling,
    accepted.length === 0
      ? "VOID"
      : accepted.length > 1
        ? "MULTIPLE"
        : accepted[0] === original
          ? "UPHELD"
          : "CORRECTED",
  );
  for (const [member, choice, base] of members) {
    const who = member.toLowerCase();
    const before = base + Number(choice === original),
      points = base + Number(accepted.includes(choice));
    const passed = 100 * points >= r.total * threshold;
    assert.deepEqual(r.members[who], {
      base,
      choice,
      before,
      points,
      passed,
      confirmed: true,
      before_pass: 100 * before >= (otherItems + 1) * threshold,
    });
    const credit = reads.find(
      (row) =>
        row.method === "credit" && row.args[0] === key && row.args[1] === who,
    );
    const claims = transactions.filter(
      (t) =>
        t.method === "claim" &&
        t.args[0] === key &&
        t.signer.toLowerCase() === who,
    );
    assert.equal(claims.length, Number(Boolean(credit)));
    if (credit) {
      assert(passed);
      assert.deepEqual(credit.expected, {
        case: key,
        holder: who,
        points,
        total: r.total,
        threshold,
      });
    }
  }
  console.log(key, r.ruling, "cohort grades reproduced");
}
