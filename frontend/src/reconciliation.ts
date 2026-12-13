// The API returns observations newest first, including repeated webhook checks.
export function reconciliation(d) {
  const checks = d.checks.filter((c) => c.ref);
  const latest = new Map<string, any>();
  for (const c of checks) {
    const key = JSON.stringify([c.org, c.ref]);
    if (!latest.has(key)) latest.set(key, c);
  }
  const current = [...latest.values()];
  const history = checks.map((c) => {
    const last = latest.get(JSON.stringify([c.org, c.ref]));
    return {
      ...c,
      latest: c === last,
      recovered: !c.matched && !!last.matched && last.at > c.at,
    };
  });
  const operations = d.jobs.map((j) => ({
    ...j,
    obj: JSON.parse(j.result || "{}"),
  }));
  const jobs = operations.map((j) => {
    let recovery = "";
    if (
      j.state === "needs attention" &&
      j.error === "CardError" &&
      j.id.startsWith("subscription/")
    ) {
      const id = j.id.slice("subscription/".length);
      const org = d.orgs.find((o) => o.id === id);
      const replacement = operations.find(
        (x) => x.id === "manual-subscription/" + id,
      );
      if (
        org?.status === "active" &&
        org.customer &&
        org.sub &&
        replacement?.started > j.started &&
        replacement?.state === "submitted" &&
        replacement.obj.id === org.sub &&
        replacement.obj.customer === org.customer
      )
        recovery = org.name + " · replacement subscription active";
    }
    if (j.state === "declined" && j.id.startsWith("acceptance/in_")) {
      const invoice = j.id.split("/")[1];
      const retry = operations.find(
        (x) =>
          x.id.startsWith("acceptance/" + invoice + "/") &&
          x.started > j.started &&
          x.state === "submitted" &&
          x.obj.id === invoice &&
          x.obj.status === "paid",
      );
      const bill = d.bills.find((b) => b.invoice === invoice);
      if (
        retry &&
        bill &&
        d.payments.some(
          (p) =>
            p.invoice === invoice &&
            p.paid > 0 &&
            p.paid === retry.obj.amount_paid,
        )
      )
        recovery =
          (d.orgs.find((o) => o.id === bill.org)?.name || bill.org) +
          " · invoice paid on retry";
    }
    return { ...j, recovery };
  });
  const unresolved = jobs.filter(
    (j) =>
      !j.recovery &&
      ["needs attention", "pending", "declined"].includes(j.state),
  );
  const pending = d.bills.filter(
    (b) => !["paid", "preview matched"].includes(b.status),
  );
  const credits = pending.filter((b) => b.status === "credit pending");
  return {
    jobs,
    unresolved,
    history,
    current,
    matched: current.filter((c) => c.matched).length,
    pending,
    credits,
  };
}
