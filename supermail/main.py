from __future__ import annotations

import argparse
from typing import List

from rich.console import Console
from rich.table import Table

from .gmail_client import GmailClient
from .ai_client import AIClient


console = Console()


def run(max_results: int, query: str, provider: str | None, model: str | None):
    gmail = GmailClient(workspace_dir=".")
    ai = AIClient(provider=provider, model=model)

    message_ids: List[str] = gmail.list_recent_message_ids(max_results=max_results, query=query)

    rows = []
    for mid in message_ids:
        m = gmail.get_message(mid)
        summary = ai.summarize_email(m.subject, m.from_addr, m.snippet, m.plain_text)
        rows.append((m.date, m.from_addr, m.subject, summary))

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Date", style="dim", width=22)
    table.add_column("From", width=35)
    table.add_column("Subject", width=50)
    table.add_column("AI Summary", width=80)

    for date, from_addr, subject, summary in rows:
        table.add_row(date, from_addr, subject, summary)

    console.print(table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SuperMail: summarize recent Gmail messages")
    parser.add_argument("--max", type=int, default=10, help="Max messages to fetch")
    parser.add_argument(
        "--query",
        type=str,
        default="label:inbox -category:promotions newer_than:14d",
        help="Gmail search query",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["openai", "anthropic"],
        default=None,
        help="AI provider to use. Defaults to AI_PROVIDER env or auto-detect by available API keys.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model name to use for the selected provider (e.g., 'gpt-4o-mini' or 'claude-3-5-sonnet-20240620').",
    )
    args = parser.parse_args()

    run(max_results=args.max, query=args.query, provider=args.provider, model=args.model)
