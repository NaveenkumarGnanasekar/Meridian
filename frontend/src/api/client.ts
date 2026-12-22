export async function api<T>(path: string, role: string): Promise<T> {
  // DEV ONLY header; replaced by a token after real login is built
  const r = await fetch("/api" + path, { headers: { "X-Dev-Role": role } });
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}
