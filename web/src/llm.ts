// Language models for GUESS: which provider, model and key to use, and one
// call (chat) that works for each kind:
//   - Anthropic (Claude), through the Anthropic SDK;
//   - anything that speaks the OpenAI-compatible chat-completions protocol:
//     OpenAI, OpenRouter, and local servers such as Ollama and LM Studio.
// A key is kept in this page only (and in localStorage if "remember" is on);
// Python never holds it. On the dev server, keys in .env are used through a
// local proxy (vite.config.ts), so they never reach the browser at all.
import Anthropic from "@anthropic-ai/sdk";

export type Protocol = "anthropic" | "openai";

export interface Provider {
  id: string;
  label: string;
  protocol: Protocol;
  baseURL: string;
  /** a sensible first model, when the provider has one we can name */
  model: string;
  needsKey: boolean;
  /** the .env variable the dev-server proxy reads for it */
  env?: string;
}

export const PROVIDERS: Provider[] = [
  { id: "anthropic", label: "Anthropic (Claude)", protocol: "anthropic", baseURL: "https://api.anthropic.com",
    model: "claude-opus-5-5", needsKey: true, env: "ANTHROPIC_API_KEY" },
  { id: "openai", label: "OpenAI", protocol: "openai", baseURL: "https://api.openai.com/v1", model: "",
    needsKey: true, env: "OPENAI_API_KEY" },
  { id: "ollama", label: "Ollama (local)", protocol: "openai", baseURL: "http://localhost:11434/v1", model: "", needsKey: false },
  { id: "lmstudio", label: "LM Studio (local)", protocol: "openai", baseURL: "http://localhost:1234/v1", model: "", needsKey: false },
  { id: "custom", label: "Other (OpenAI-compatible)", protocol: "openai", baseURL: "", model: "", needsKey: false },
];

export interface LLMSettings {
  provider: string;
  model: string;
  baseURL: string;
  /** "" = none set here (a .env key may still be used on the dev server) */
  apiKey: string;
  /** keep the key in this browser's storage */
  remember: boolean;
}

const STORE = "guess.llm";

export function provider(id: string): Provider {
  return PROVIDERS.find((p) => p.id === id) ?? PROVIDERS[0];
}

function defaults(id = "anthropic"): LLMSettings {
  const p = provider(id);
  return { provider: p.id, model: p.model, baseURL: p.baseURL, apiKey: "", remember: false };
}

let current: LLMSettings = load();

function load(): LLMSettings {
  try {
    const s = JSON.parse(localStorage.getItem(STORE) ?? "null");
    if (s && typeof s === "object") return { ...defaults(s.provider), ...s };
  } catch {
    /* storage unavailable or damaged: start fresh */
  }
  return defaults();
}

export function getSettings(): LLMSettings {
  return { ...current };
}

/** Change settings; the key is written to storage only when remember is on. */
export function setSettings(next: Partial<LLMSettings>) {
  if (next.provider && next.provider !== current.provider) {
    // a different provider: its own address and first model unless given
    const d = defaults(next.provider);
    current = { ...current, baseURL: d.baseURL, model: d.model, apiKey: "" };
  }
  current = { ...current, ...next };
  try {
    localStorage.setItem(STORE, JSON.stringify({ ...current, apiKey: current.remember ? current.apiKey : "" }));
  } catch {
    /* storage unavailable: the settings last until the page closes */
  }
}

// ---- keys from .env (dev server only) ----------------------------------------------
let envKeys: Promise<Record<string, boolean>> | null = null;

/** Which providers have a key in .env, as the dev server reports (never the keys). */
export function envAvailable(): Promise<Record<string, boolean>> {
  envKeys ??= fetch("/__guess/llm/env")
    .then((r) => (r.ok ? r.json() : {}))
    .catch(() => ({}));
  return envKeys;
}

/** Where requests go and with what key: the settings' own key, or the dev
 *  server's proxy when the key is in .env. */
async function endpoint(s: LLMSettings): Promise<{ baseURL: string; key: string; via: "key" | "env" | "none" }> {
  const p = provider(s.provider);
  if (s.apiKey) return { baseURL: s.baseURL, key: s.apiKey, via: "key" };
  if (p.env && (await envAvailable())[p.id] && s.baseURL === p.baseURL)
    return { baseURL: `${location.origin}/__guess/llm/${p.id}`, key: "from-env", via: "env" };
  return { baseURL: s.baseURL, key: "", via: "none" };
}

/** A line for the settings dialog and setApiKey(): where the key comes from. */
export async function keyStatus(s = current): Promise<string> {
  const p = provider(s.provider);
  const e = await endpoint(s);
  if (e.via === "key") return s.remember ? "key set, remembered in this browser" : "key set for this session";
  if (e.via === "env") return `key from .env (${p.env}), used by the dev server`;
  return p.needsKey ? "no key set" : "no key needed";
}

// ---- the call ----------------------------------------------------------------------
export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatRequest {
  system?: string;
  /** the system prompt is the same every time: let the provider cache it */
  cacheSystem?: boolean;
  messages: ChatMessage[];
  maxTokens?: number;
  signal?: AbortSignal;
}

export class LLMError extends Error {}

/** One request to the configured model; resolves to its text. */
export async function chat(req: ChatRequest, s = current): Promise<string> {
  const p = provider(s.provider);
  if (!s.model) throw new LLMError(`No model is set for ${p.label}: choose one in Edit → Settings.`);
  if (!s.baseURL) throw new LLMError(`No server address is set for ${p.label}: set it in Edit → Settings.`);
  const e = await endpoint(s);
  if (p.needsKey && e.via === "none") throw new LLMError(`No API key for ${p.label}: set one in Edit → Settings, or with setApiKey().`);
  return p.protocol === "anthropic" ? chatAnthropic(req, s, e) : chatOpenAI(req, s, e);
}

const FALLBACK_MODELS = new Set(["claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"]);

async function chatAnthropic(req: ChatRequest, s: LLMSettings, e: { baseURL: string; key: string }): Promise<string> {
  // the key is the user's own, entered in their own browser: direct browser access is intended
  const client = new Anthropic({ apiKey: e.key, baseURL: e.baseURL, dangerouslyAllowBrowser: true });
  try {
    const system = req.system
      ? req.cacheSystem ? [{ type: "text" as const, text: req.system, cache_control: { type: "ephemeral" as const } }] : req.system
      : undefined;
    const params = { model: s.model, max_tokens: req.maxTokens ?? 16000, ...(system ? { system } : {}), messages: req.messages };
    // on these models a declined request is re-run on a fallback model in the same call
    const stream = FALLBACK_MODELS.has(s.model)
      ? client.beta.messages.stream({ ...params, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" }, { signal: req.signal })
      : client.messages.stream(params, { signal: req.signal });
    const msg = await stream.finalMessage();
    if (msg.stop_reason === "refusal") throw new LLMError("The model declined this request.");
    let text = "";
    for (const b of msg.content) if (b.type === "text") text += b.text;
    return text;
  } catch (err) {
    if (err instanceof LLMError) throw err;
    if (err instanceof Anthropic.AuthenticationError) throw new LLMError("The API key was not accepted (check it in Edit → Settings).");
    if (err instanceof Anthropic.NotFoundError) throw new LLMError(`Model "${s.model}" was not found.`);
    if (err instanceof Anthropic.RateLimitError) throw new LLMError("Rate limited: try again in a moment.");
    if (err instanceof Anthropic.APIConnectionError) throw new LLMError(`Couldn't reach ${e.baseURL}.`);
    if (err instanceof Anthropic.APIError) throw new LLMError(`The API returned an error (${err.status}): ${err.message}`);
    throw err;
  }
}

async function chatOpenAI(req: ChatRequest, s: LLMSettings, e: { baseURL: string; key: string }): Promise<string> {
  const messages = [...(req.system ? [{ role: "system", content: req.system }] : []), ...req.messages];
  let res: Response;
  try {
    res = await fetch(`${e.baseURL.replace(/\/+$/, "")}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(e.key ? { Authorization: `Bearer ${e.key}` } : {}) },
      body: JSON.stringify({ model: s.model, messages, max_tokens: req.maxTokens ?? 4096 }),
      signal: req.signal,
    });
  } catch {
    throw new LLMError(`Couldn't reach ${e.baseURL} (is the server running, and does it allow requests from this page?).`);
  }
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    if (res.status === 401 || res.status === 403) throw new LLMError("The API key was not accepted (check it in Edit → Settings).");
    throw new LLMError(`The server returned an error (${res.status}): ${detail.slice(0, 300)}`);
  }
  const data = await res.json();
  const text = data?.choices?.[0]?.message?.content;
  if (typeof text !== "string") throw new LLMError("The server's reply had no text in it.");
  return text;
}

/** The provider's models, for the settings dialog's list ([] if it can't say). */
export async function listModels(s = current): Promise<string[]> {
  const p = provider(s.provider);
  const e = await endpoint(s);
  try {
    if (p.protocol === "anthropic") {
      const client = new Anthropic({ apiKey: e.key, baseURL: e.baseURL, dangerouslyAllowBrowser: true });
      const out: string[] = [];
      for await (const m of client.models.list()) out.push(m.id);
      return out;
    }
    const res = await fetch(`${e.baseURL.replace(/\/+$/, "")}/models`, {
      headers: e.key ? { Authorization: `Bearer ${e.key}` } : {},
    });
    const data = await res.json();
    return Array.isArray(data?.data) ? data.data.map((m: { id: string }) => m.id) : [];
  } catch {
    return [];
  }
}

/** Blank out the key in setApiKey("…") calls and passwords (password="…", makeFromCypher's
 * fourth argument), wherever code is shown or kept; as py/guess/ai.py's redact. */
export function redactKeys(code: string): string {
  return code.replace(/(setApiKey\(\s*(?:key\s*=\s*)?)(["'])[^"'\n]*\2/g, "$1$2…$2")
    .replace(/(\bpassword\s*=\s*)(["'])[^"'\n]*\2/g, "$1$2…$2")
    .replace(/(makeFromCypher\(\s*(?:(["'])(?:(?!\2)[^\n])*\2\s*,\s*){3})(["'])[^"'\n]*\3/g, "$1$3…$3");
}
