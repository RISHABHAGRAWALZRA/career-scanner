import { TIMEOUT_MS, USER_AGENT } from "./constants.mjs";

// ── Fetch helpers ─────────────────────────────────────────────────────

async function fetchWithTimeout(url, opts = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    try {
        const res = await fetch(url, {
            signal: controller.signal,
            headers: { 'User-Agent': USER_AGENT, 'Accept': 'application/json, text/html', ...opts.headers },
            ...opts,
        });
        return res;
    } finally {
        clearTimeout(timer);
    }
}

export async function fetchJson(url) {
    const res = await fetchWithTimeout(url);
    if (!res.ok) throw new Error(`HTTP ${res.status} from ${url}`);
    return res.json();
}

export async function fetchHtml(url) {
    const res = await fetchWithTimeout(url, { headers: { 'Accept': 'text/html' } });
    if (!res.ok) throw new Error(`HTTP ${res.status} from ${url}`);
    return res.text();
}