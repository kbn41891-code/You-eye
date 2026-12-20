"""Build-team members reachable over OpenAI-compatible chat APIs.

Keys are never stored here: the session's network proxy (or the caller's
environment) supplies them. Every call is logged with its raw answer.
"""
import json, os, time, urllib.request, urllib.error

MEMBERS = {
    "gpt-oss-120b": {"url": "https://api.groq.com/openai/v1/chat/completions",
                     "model": "openai/gpt-oss-120b", "key_env": "GROQ_API_KEY",
                     "tokens_per_minute": 8000},
    "nemotron-3-ultra": {"url": "https://openrouter.ai/api/v1/chat/completions",
                         "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
                         "key_env": "OPENROUTER_API_KEY", "tokens_per_minute": None},
    # Added 2026-12-20 to speed up reviews: separate free quotas from the members above.
    "gpt-oss-20b": {"url": "https://api.groq.com/openai/v1/chat/completions",
                    "model": "openai/gpt-oss-20b", "key_env": "GROQ_API_KEY",
                    "tokens_per_minute": 8000, "extra": {"reasoning_effort": "low"}},
    "nemotron-3.5-super": {"url": "https://openrouter.ai/api/v1/chat/completions",
                           "model": "nvidia/nemotron-3.5-super-vl:free",
                           "key_env": "OPENROUTER_API_KEY", "tokens_per_minute": None,
                           "extra": {"reasoning": {"effort": "low"}}, "review_max_tokens": 5000},
    # Free on OpenRouter but often rate-limited upstream; used when they answer.
    "glm-5.3": {"url": "https://openrouter.ai/api/v1/chat/completions", "model": "z-ai/glm-5.3:free",
                "key_env": "OPENROUTER_API_KEY", "tokens_per_minute": None},
    "gemma-4-31b": {"url": "https://openrouter.ai/api/v1/chat/completions", "model": "google/gemma-4-31b-it:free",
                    "key_env": "OPENROUTER_API_KEY", "tokens_per_minute": None},
    "qwen3.8-27b": {"url": "https://api.groq.com/openai/v1/chat/completions",
                    "model": "qwen/qwen3.8-27b", "key_env": "GROQ_API_KEY",
                    "tokens_per_minute": 8000,
                    "review_max_tokens": 700},  # Groq caps Qwen at 1,000 output tokens a minute
}


def ask(member, prompt, max_tokens=4000, retries=4):
    m = MEMBERS[member]
    key = os.environ.get(m["key_env"], "proxy-injected")
    body = json.dumps({"model": m["model"], "max_tokens": max_tokens, "temperature": 0.2,
                       "messages": [{"role": "user", "content": prompt}], **m.get("extra", {})}).encode()
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}",
               "User-Agent": "betterment-team/0.1"}
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(m["url"], body, headers)
        try:
            with urllib.request.urlopen(req, timeout=600) as f:
                d = json.load(f)
            choice = d["choices"][0]
            text = choice["message"].get("content")
            if not text:  # usually: all the room went to hidden reasoning
                raise RuntimeError(f"empty answer (finish_reason {choice.get('finish_reason')})")
            return {"member": member, "model": m["model"], "text": text,
                    "usage": d.get("usage"), "error": None,
                    "cut_off": choice.get("finish_reason") == "length"}
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:300]!r}"
            if e.code not in (429, 500, 502, 503):
                break
        except Exception as e:  # network or empty answer
            last = repr(e)
        time.sleep(30 * (attempt + 1))
    return {"member": member, "model": m["model"], "text": None, "usage": None, "error": last, "cut_off": False}
