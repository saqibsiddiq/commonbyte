export const token = () => sessionStorage.getItem("cb") || "";
export async function request(path = "state", body?: any) {
  const r = await fetch("/api/" + path, {
    headers: { "X-Token": token(), "Content-Type": "application/json" },
    ...(body ? { method: "POST", body: JSON.stringify(body) } : {}),
  });
  if (!r.ok) throw Error((await r.json()).detail || r.statusText);
  return path.startsWith("file/") ? r.blob() : r.json();
}
export const post = (op, x = {}) => request("action/" + op, x);
async function hash(b: ArrayBuffer) {
  return Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", b)),
    (v) => v.toString(16).padStart(2, "0"),
  ).join("");
}
export async function upload(org, file: File, size: number) {
  if (!file.size || file.size > 16 * 1024 ** 2)
    throw Error("Choose a non-empty file up to 16 MiB");
  const data = await file.arrayBuffer(),
    blocks = new Map(),
    manifest: string[] = [];
  for (let n = 0; n < data.byteLength; n += size) {
    const b = data.slice(n, n + size),
      h = await hash(b);
    manifest.push(h);
    blocks.set(h, b);
  }
  const info = { org, name: file.name, manifest, digest: await hash(data) };
  const missing = await post("missing", info),
    payload = {};
  for (const h of missing)
    payload[h] = btoa(
      Array.from(new Uint8Array(blocks.get(h)), (b) =>
        String.fromCharCode(b),
      ).join(""),
    );
  return post("save", { ...info, payload });
}
export async function download(f) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await request("file/" + f.org + "/" + f.id));
  a.download = f.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
