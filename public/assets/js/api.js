/* Thin fetch wrapper with a short in-memory cache for public GET requests. */

export class ApiError extends Error {
  constructor(status, data) {
    super((data && (data.message || data.error)) || 'error');
    this.status = status;
    this.code = (data && data.error) || 'network_error';
    this.data = data || {};
  }
}

/* anti-CSRF token of the signed-in visitor account (set by app.js) */
export const session = { csrf: '' };

const cache = new Map();
const TTL = 20000;

async function request(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(session.csrf && method !== 'GET' ? { 'X-CSRF-Token': session.csrf } : {}) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      credentials: 'same-origin',
    });
  } catch (e) {
    throw new ApiError(0, { error: 'network_error' });
  }
  let data = null;
  try { data = await res.json(); } catch (e) { /* empty body */ }
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

export async function get(url, { fresh = false } = {}) {
  const hit = cache.get(url);
  if (!fresh && hit && Date.now() - hit.t < TTL) return hit.v;
  const v = await request('GET', url);
  cache.set(url, { t: Date.now(), v });
  if (cache.size > 80) cache.delete(cache.keys().next().value);
  return v;
}

export const post = (url, body) => request('POST', url, body ?? {});
export const put = (url, body) => request('PUT', url, body ?? {});
