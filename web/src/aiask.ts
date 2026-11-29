// Option/Alt+Enter in the console: turn a request (plain words or half-written
// code) into Gython. Python builds the prompt (py/guess/ai.py: fixed rules and
// command index, this graph's fields, the most relevant commands' help) and
// checks the reply (it must compile and use only names that exist); one
// failed check goes back to the model once for a fix.
import { chat, getSettings, provider, type ChatMessage } from "./llm";

export interface AiBridge {
  ask(args: { request: string; recent: string[]; error: string | null; compact: boolean }): Promise<{ system: string; user: string }>;
  check(code: string): Promise<{ ok: boolean; problems: string[] }>;
}

/** The code in a reply: its first fenced block, or the whole reply if it has none. */
export function extractCode(reply: string): string {
  const m = reply.match(/```[a-zA-Z]*\s*\n([\s\S]*?)```/);
  return (m ? m[1] : reply).replace(/\s+$/, "");
}

export async function askForCode(bridge: AiBridge, request: string, ctx: { recent: string[]; error: string | null },
                                 signal: AbortSignal): Promise<{ code: string; model: string; problems: string[] }> {
  const s = getSettings();
  // small local models get the names-only command index (their context is short)
  const compact = provider(s.provider).id !== "anthropic" && provider(s.provider).id !== "openai";
  const prompt = await bridge.ask({ request, recent: ctx.recent, error: ctx.error, compact });
  const messages: ChatMessage[] = [{ role: "user", content: prompt.user }];
  let reply = await chat({ system: prompt.system, cacheSystem: true, messages, signal });
  let code = extractCode(reply);
  let check = await bridge.check(code);
  if (!check.ok && !signal.aborted) {
    messages.push({ role: "assistant", content: reply },
                  { role: "user", content: `That code has a problem: ${check.problems.join("; ")}. Reply with the corrected code only.` });
    reply = await chat({ system: prompt.system, cacheSystem: true, messages, signal });
    code = extractCode(reply);
    check = await bridge.check(code);
  }
  return { code, model: s.model, problems: check.problems };
}
