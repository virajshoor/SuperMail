from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI as OpenAIClient
import anthropic


class AIClient:
    """
    Provider-agnostic AI client supporting OpenAI and Anthropic.

    Provider selection order:
    1) Explicit provider argument
    2) AI_PROVIDER env var ("openai" or "anthropic")
    3) Auto-detect by presence of OPENAI_API_KEY or ANTHROPIC_API_KEY
    """

    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        load_dotenv()

        self.provider = (provider or os.getenv("AI_PROVIDER", "").strip().lower() or self._auto_detect_provider())
        if self.provider not in ("openai", "anthropic"):
            raise ValueError(
                "AI provider must be one of: 'openai', 'anthropic'. Set AI_PROVIDER env or pass --provider."
            )

        if self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError(
                    "OPENAI_API_KEY is not set. Put it in your environment or in a .env file."
                )
            self.client = OpenAIClient(api_key=api_key)
            self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        else:
            api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError(
                    "ANTHROPIC_API_KEY is not set. Put it in your environment or in a .env file."
                )
            self.client = anthropic.Anthropic(api_key=api_key)
            # Claude model naming as of mid-2025; adjust as needed
            self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620")

    def _auto_detect_provider(self) -> str:
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        if os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        raise RuntimeError(
            "No AI API key found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY (and optionally AI_PROVIDER)."
        )

    def summarize_email(
        self,
        subject: str,
        from_addr: str,
        snippet: str,
        body_text: str,
        max_words: int = 80,
    ) -> str:
        system_prompt = (
            "You are an efficient email summarizer. Return a single concise bullet (no preamble) "
            "that captures intent, key asks, and deadlines."
        )
        user_content = (
            f"Subject: {subject}\nFrom: {from_addr}\nSnippet: {snippet}\nBody: {body_text}\n\n"
            f"Summarize in <= {max_words} words."
        )

        if self.provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.2,
            )
            return response.choices[0].message.content.strip()
        else:
            # Anthropic Messages API
            response = self.client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=[{"role": "user", "content": user_content}],
                max_tokens=256,
                temperature=0.2,
            )
            # response.content is a list of Text blocks
            texts = []
            for block in getattr(response, "content", []) or []:
                # Newer SDK returns objects with .type and .text
                text = getattr(block, "text", None)
                if isinstance(text, str):
                    texts.append(text)
            return "\n".join(texts).strip() if texts else "".
