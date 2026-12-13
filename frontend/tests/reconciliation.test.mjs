import { test } from "node:test";
import assert from "node:assert/strict";
import { reconciliation } from "../src/reconciliation.ts";

const base = { jobs: [], checks: [], payments: [], orgs: [], bills: [] };
test("a newer check only supersedes the same reference and organization", () => {
  const first = { org: "A", ref: "sub_A", at: "2026-01-01", matched: 0 };
  const last = { ...first, at: "2026-01-02", matched: 1 };
  const r = reconciliation({
    ...base,
    checks: [last, first, { ...first, org: "B" }, { ...first, ref: "sub_B" }],
  });
  assert.equal(r.matched, 1);
  assert.equal(r.current.length, 3);
  assert.equal(r.history.filter((c) => c.recovered).length, 1);
  assert.equal(
    reconciliation({
      ...base,
      checks: [
        { ...last, matched: 0 },
        { ...first, matched: 1 },
      ],
    }).matched,
    0,
  );
});
test("a later active replacement must match the customer and subscription", () => {
  const jobs = [
    {
      id: "subscription/B",
      started: 1,
      state: "needs attention",
      error: "CardError",
    },
    {
      id: "manual-subscription/B",
      started: 2,
      state: "submitted",
      result: JSON.stringify({ id: "sub_B", customer: "cus_B" }),
    },
  ];
  const org = { id: "B", status: "active", customer: "cus_B", sub: "sub_B" };
  const issues = (change) =>
    reconciliation({ ...base, jobs, orgs: [{ ...org, ...change }] }).unresolved
      .length;
  assert.equal(issues({}), 0);
  for (const change of [
    { customer: "other" },
    { sub: "other" },
    { status: "incomplete" },
  ])
    assert.equal(issues(change), 1);
});
test("a decline needs a paid retry and matching signed payment", () => {
  const jobs = [
    { id: "acceptance/in_A/first", state: "declined", started: 1 },
    {
      id: "acceptance/in_A/second",
      started: 2,
      state: "submitted",
      result: JSON.stringify({ id: "in_A", status: "paid", amount_paid: 400 }),
    },
  ];
  const data = {
    ...base,
    jobs,
    bills: [
      { org: "A", invoice: "in_A", status: "paid" },
      { status: "credit pending" },
      { status: "pending" },
      { status: "preview matched" },
    ],
  };
  for (const payments of [
    [],
    [{ invoice: "in_B", paid: 400 }],
    [{ invoice: "in_A", paid: 300 }],
  ])
    assert.equal(reconciliation({ ...data, payments }).unresolved.length, 1);
  const r = reconciliation({
    ...data,
    payments: [{ invoice: "in_A", paid: 400 }],
  });
  assert.equal(r.unresolved.length, 0);
  assert.equal(r.pending.length, 2);
  assert.equal(r.credits.length, 1);
});
