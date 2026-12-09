"""Claude through the official Anthropic SDK.

Credentials come from the environment (ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an
`ant auth login` profile); nothing is stored by the platform.

Server-side refusal fallback is enabled ("default" routing): if a request is declined, the
API re-runs it on a fallback model inside the same call. A final `refusal` stop reason
means the whole chain declined, and the agent layer reports it as a failure.
"""
from __future__ import annotations

import anthropic

from .providers import Provider, ProviderError, Reply


class AnthropicProvider(Provider):
    def __init__(self, model: str = "claude-opus-5-5", effort: str = "high", name: str | None = None):
        self.model = model
        self.effort = effort
        self.name = name or model
        self._client = None

    @property
    def client(self) -> anthropic.Anthropic:
        if self._client is None:
            self._client = anthropic.Anthropic()
        return self._client

    def complete(self, system, user, *, max_tokens=16000, role=""):
        try:
            # Streaming avoids HTTP timeouts on long outputs such as whole game files.
            with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=max(max_tokens, 16000),
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": self.effort},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream:
                msg = stream.get_final_message()
        except anthropic.AuthenticationError as e:
            raise ProviderError(f"{self.name}: authentication failed; set ANTHROPIC_API_KEY or run `ant auth login`") from e
        except anthropic.RateLimitError as e:
            raise ProviderError(f"{self.name}: rate limited after retries") from e
        except anthropic.APIStatusError as e:
            raise ProviderError(f"{self.name}: API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise ProviderError(f"{self.name}: network error") from e
        text = "".join(b.text for b in msg.content if b.type == "text")
        return Reply(text, msg.usage.input_tokens, msg.usage.output_tokens, msg.model, msg.stop_reason or "end_turn")
