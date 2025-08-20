from __future__ import annotations

import base64
import email
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

import os
import pathlib

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.compose",
]


@dataclass
class GmailMessage:
    id: str
    thread_id: str
    snippet: str
    subject: str
    from_addr: str
    to_addr: str
    date: str
    plain_text: str


class GmailClient:
    def __init__(self, workspace_dir: str):
        self.workspace_dir = pathlib.Path(workspace_dir)
        self.creds_path = self.workspace_dir / "credentials.json"
        self.token_path = self.workspace_dir / "token.json"
        self.service = self._authorize()

    def _authorize(self):
        creds: Optional[Credentials] = None
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)
        # Refresh or re-run OAuth if needed
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.creds_path.exists():
                    raise FileNotFoundError(
                        f"credentials.json not found at {self.creds_path}. Place your OAuth client file there."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(self.creds_path), SCOPES)
                creds = flow.run_local_server(port=0)
            # Save the credentials for the next run
            with open(self.token_path, "w") as token_file:
                token_file.write(creds.to_json())
        return build("gmail", "v1", credentials=creds)

    def list_recent_message_ids(self, max_results: int = 20, query: str = "label:inbox -category:promotions newer_than:14d") -> List[str]:
        response = self.service.users().messages().list(userId="me", maxResults=max_results, q=query, includeSpamTrash=False).execute()
        messages = response.get("messages", [])
        return [m["id"] for m in messages]

    def get_message(self, message_id: str) -> GmailMessage:
        msg = self.service.users().messages().get(userId="me", id=message_id, format="full").execute()
        payload = msg.get("payload", {})
        headers: List[Dict[str, Any]] = payload.get("headers", [])

        def _header(name: str, default: str = "") -> str:
            for h in headers:
                if h.get("name", "").lower() == name.lower():
                    return h.get("value", default)
            return default

        subject = _header("Subject", "")
        from_addr = _header("From", "")
        to_addr = _header("To", "")
        date = _header("Date", "")

        plain_text = self._extract_plain_text(payload)

        return GmailMessage(
            id=msg["id"],
            thread_id=msg.get("threadId", ""),
            snippet=msg.get("snippet", ""),
            subject=subject,
            from_addr=from_addr,
            to_addr=to_addr,
            date=date,
            plain_text=plain_text,
        )

    def _extract_plain_text(self, payload: Dict[str, Any]) -> str:
        def walk(parts: List[Dict[str, Any]]) -> Optional[str]:
            for p in parts:
                mime_type = p.get("mimeType", "")
                if mime_type == "text/plain":
                    body = p.get("body", {})
                    data = body.get("data")
                    if data:
                        try:
                            decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
                            return decoded_bytes.decode("utf-8", errors="replace")
                        except Exception:
                            continue
                if "parts" in p:
                    inner = walk(p.get("parts", []))
                    if inner:
                        return inner
            return None

        if payload.get("mimeType") == "text/plain":
            body = payload.get("body", {})
            data = body.get("data")
            if data:
                try:
                    decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
                    return decoded_bytes.decode("utf-8", errors="replace")
                except Exception:
                    pass

        if "parts" in payload:
            text = walk(payload.get("parts", []))
            if text:
                return text

        # Fallback: try text/html -> strip tags minimally
        html_text = self._extract_html(payload)
        if html_text:
            # naive strip
            import re
            return re.sub(r"<[^>]+>", " ", html_text)
        return ""

    def _extract_html(self, payload: Dict[str, Any]) -> Optional[str]:
        def walk(parts: List[Dict[str, Any]]) -> Optional[str]:
            for p in parts:
                mime_type = p.get("mimeType", "")
                if mime_type == "text/html":
                    body = p.get("body", {})
                    data = body.get("data")
                    if data:
                        try:
                            decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
                            return decoded_bytes.decode("utf-8", errors="replace")
                        except Exception:
                            continue
                if "parts" in p:
                    inner = walk(p.get("parts", []))
                    if inner:
                        return inner
            return None

        if payload.get("mimeType") == "text/html":
            body = payload.get("body", {})
            data = body.get("data")
            if data:
                try:
                    decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
                    return decoded_bytes.decode("utf-8", errors="replace")
                except Exception:
                    pass

        if "parts" in payload:
            return walk(payload.get("parts", []))
        return None
