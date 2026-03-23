"""
MCP Server for reading Outlook .msg and .eml email files.

Provides three tools:
- read_email: Parse and return structured email content
- extract_attachment: Extract a specific attachment from an email
- list_emails: List .msg/.eml files in a directory
"""

import base64
import email
import email.header
import email.policy
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import chardet
from fastmcp import FastMCP
from msg_parser import MsOxMessage

mcp = FastMCP("email-reader")

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

MAX_ATTACHMENT_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_HTML_LENGTH = 50_000


@dataclass
class Attachment:
    filename: str
    content_type: str
    size: int
    index: int


@dataclass
class ParsedEmail:
    subject: str
    from_address: str
    to: str
    cc: str
    date: str
    body_text: str
    body_html: str
    attachments: list[Attachment] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Encoding helpers
# ---------------------------------------------------------------------------


def _decode_bytes(raw: bytes, declared_charset: Optional[str] = None) -> str:
    """Decode bytes to string, trying declared charset first, then detection."""
    if declared_charset:
        try:
            return raw.decode(declared_charset)
        except (UnicodeDecodeError, LookupError):
            pass
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        detected = chardet.detect(raw[:10240])
        enc = detected.get("encoding") or "latin-1"
        return raw.decode(enc, errors="replace")


def _decode_header(value: Optional[str]) -> str:
    """Decode RFC 2047 encoded header value."""
    if not value:
        return ""
    parts = email.header.decode_header(value)
    decoded_parts: list[str] = []
    for data, charset in parts:
        if isinstance(data, bytes):
            decoded_parts.append(_decode_bytes(data, charset))
        else:
            decoded_parts.append(data)
    return " ".join(decoded_parts)


# ---------------------------------------------------------------------------
# .eml parser
# ---------------------------------------------------------------------------


def _parse_eml(file_path: str) -> ParsedEmail:
    with open(file_path, "rb") as f:
        msg = email.message_from_bytes(f.read(), policy=email.policy.default)

    subject = _decode_header(msg.get("Subject", ""))
    from_addr = _decode_header(msg.get("From", ""))
    to_addr = _decode_header(msg.get("To", ""))
    cc_addr = _decode_header(msg.get("Cc", ""))
    date_str = _decode_header(msg.get("Date", ""))

    body_text = ""
    body_html = ""
    attachments: list[Attachment] = []
    att_index = 0

    for part in msg.walk():
        content_type = part.get_content_type()
        disposition = str(part.get("Content-Disposition") or "")
        filename = part.get_filename()

        # Attachment: has a filename or explicit attachment disposition
        if filename or "attachment" in disposition.lower():
            payload = part.get_payload(decode=True)
            size = len(payload) if payload else 0
            attachments.append(
                Attachment(
                    filename=filename or f"attachment_{att_index}",
                    content_type=content_type,
                    size=size,
                    index=att_index,
                )
            )
            att_index += 1
            continue

        # Body parts
        if content_type == "text/plain" and not body_text:
            payload = part.get_payload(decode=True)
            if payload:
                charset = part.get_content_charset()
                body_text = _decode_bytes(payload, charset)
        elif content_type == "text/html" and not body_html:
            payload = part.get_payload(decode=True)
            if payload:
                charset = part.get_content_charset()
                body_html = _decode_bytes(payload, charset)

    return ParsedEmail(
        subject=subject,
        from_address=from_addr,
        to=to_addr,
        cc=cc_addr,
        date=date_str,
        body_text=body_text,
        body_html=body_html,
        attachments=attachments,
    )


def _extract_attachment_eml(file_path: str, index: int) -> tuple[str, str, bytes]:
    with open(file_path, "rb") as f:
        msg = email.message_from_bytes(f.read(), policy=email.policy.default)

    att_index = 0
    for part in msg.walk():
        disposition = str(part.get("Content-Disposition") or "")
        filename = part.get_filename()
        if filename or "attachment" in disposition.lower():
            if att_index == index:
                payload = part.get_payload(decode=True) or b""
                return (
                    filename or f"attachment_{index}",
                    part.get_content_type(),
                    payload,
                )
            att_index += 1

    raise ValueError(f"Attachment at index {index} not found")


# ---------------------------------------------------------------------------
# .msg parser
# ---------------------------------------------------------------------------


def _parse_msg(file_path: str) -> ParsedEmail:
    msg = MsOxMessage(file_path)
    props = msg.get_properties()

    subject = props.get("Subject", "")
    from_addr = props.get("SenderSmtpAddress", "") or props.get("SenderName", "")
    to_addr = props.get("DisplayTo", "")
    cc_addr = props.get("DisplayCc", "")
    date_str = props.get("ClientSubmitTime", "") or props.get("CreationTime", "")
    body_text = props.get("Body", "")
    body_html = props.get("Html", "")

    # body_html from msg-parser can be bytes
    if isinstance(body_html, bytes):
        body_html = _decode_bytes(body_html)

    attachments: list[Attachment] = []
    raw_attachments = msg.get_attachments() or []
    for i, att in enumerate(raw_attachments):
        att_props = att if isinstance(att, dict) else {}
        filename = att_props.get("Filename", "") or att_props.get(
            "DisplayName", f"attachment_{i}"
        )
        data = att_props.get("data", b"")
        content_type = att_props.get("AttachMimeTag", "application/octet-stream")
        size = len(data) if data else 0
        attachments.append(
            Attachment(
                filename=filename,
                content_type=content_type,
                size=size,
                index=i,
            )
        )

    return ParsedEmail(
        subject=str(subject),
        from_address=str(from_addr),
        to=str(to_addr),
        cc=str(cc_addr),
        date=str(date_str),
        body_text=str(body_text),
        body_html=str(body_html),
        attachments=attachments,
    )


def _extract_attachment_msg(file_path: str, index: int) -> tuple[str, str, bytes]:
    msg = MsOxMessage(file_path)
    raw_attachments = msg.get_attachments() or []
    if index < 0 or index >= len(raw_attachments):
        raise ValueError(
            f"Attachment index {index} out of range (0-{len(raw_attachments) - 1})"
        )

    att = raw_attachments[index]
    att_props = att if isinstance(att, dict) else {}
    filename = att_props.get("Filename", "") or att_props.get(
        "DisplayName", f"attachment_{index}"
    )
    content_type = att_props.get("AttachMimeTag", "application/octet-stream")
    data = att_props.get("data", b"")
    if not isinstance(data, bytes):
        data = str(data).encode("utf-8")
    return filename, content_type, data


# ---------------------------------------------------------------------------
# Dispatch helpers
# ---------------------------------------------------------------------------


def _parse_email_file(file_path: str) -> ParsedEmail:
    ext = Path(file_path).suffix.lower()
    if ext == ".eml":
        return _parse_eml(file_path)
    elif ext == ".msg":
        return _parse_msg(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Use .msg or .eml files.")


def _extract_attachment_raw(
    file_path: str, index: int
) -> tuple[str, str, bytes]:
    ext = Path(file_path).suffix.lower()
    if ext == ".eml":
        return _extract_attachment_eml(file_path, index)
    elif ext == ".msg":
        return _extract_attachment_msg(file_path, index)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


# ---------------------------------------------------------------------------
# MCP Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def read_email(file_path: str) -> str:
    """Read a .msg or .eml email file and return structured content.

    Args:
        file_path: Absolute or relative path to the email file.

    Returns:
        JSON string with subject, from_address, to, cc, date,
        body_text, body_html, and attachments list.
    """
    try:
        resolved = str(Path(file_path).resolve())
        if not os.path.isfile(resolved):
            return json.dumps({"error": f"File not found: {resolved}"})

        parsed = _parse_email_file(resolved)
        result = asdict(parsed)

        # Truncate long HTML to avoid flooding the context window
        if len(result["body_html"]) > MAX_HTML_LENGTH:
            result["body_html"] = (
                result["body_html"][:MAX_HTML_LENGTH]
                + f"\n\n... [truncated, original length: {len(parsed.body_html)} chars]"
            )

        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def extract_attachment(
    file_path: str, index: int = 0, filename: str = ""
) -> str:
    """Extract a specific attachment from an email file.

    Args:
        file_path: Path to the .msg or .eml file.
        index: Zero-based index of the attachment (from read_email output).
        filename: Optional filename to match instead of using index.

    Returns:
        JSON with filename, content_type, size, and content (text or base64).
    """
    try:
        resolved = str(Path(file_path).resolve())
        if not os.path.isfile(resolved):
            return json.dumps({"error": f"File not found: {resolved}"})

        # If filename is specified, find its index first
        if filename:
            parsed = _parse_email_file(resolved)
            found = False
            for att in parsed.attachments:
                if att.filename.lower() == filename.lower():
                    index = att.index
                    found = True
                    break
            if not found:
                return json.dumps(
                    {"error": f"Attachment '{filename}' not found in email"}
                )

        att_name, content_type, data = _extract_attachment_raw(resolved, index)

        if len(data) > MAX_ATTACHMENT_SIZE:
            return json.dumps(
                {
                    "filename": att_name,
                    "content_type": content_type,
                    "size": len(data),
                    "error": f"Attachment too large ({len(data)} bytes). Max: {MAX_ATTACHMENT_SIZE} bytes.",
                }
            )

        # Try to return as text if possible
        encoding = "text"
        try:
            if content_type.startswith("text/") or content_type in (
                "application/json",
                "application/xml",
                "application/csv",
            ):
                content = data.decode("utf-8")
            else:
                data.decode("utf-8")
                content = data.decode("utf-8")
        except (UnicodeDecodeError, ValueError):
            content = base64.b64encode(data).decode("ascii")
            encoding = "base64"

        return json.dumps(
            {
                "filename": att_name,
                "content_type": content_type,
                "size": len(data),
                "encoding": encoding,
                "content": content,
            },
            indent=2,
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def list_emails(directory: str, recursive: bool = False) -> str:
    """List .msg and .eml files in a directory.

    Args:
        directory: Path to the directory to scan.
        recursive: If True, search subdirectories as well.

    Returns:
        JSON array of objects with path, filename, size, and modified date.
    """
    try:
        dir_path = Path(directory).resolve()
        if not dir_path.is_dir():
            return json.dumps({"error": f"Directory not found: {directory}"})

        glob_fn = dir_path.rglob if recursive else dir_path.glob
        files: list[dict] = []

        for pattern in ("*.msg", "*.eml", "*.MSG", "*.EML"):
            for fp in glob_fn(pattern):
                stat = fp.stat()
                files.append(
                    {
                        "path": str(fp),
                        "filename": fp.name,
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(
                            stat.st_mtime
                        ).isoformat(),
                    }
                )

        # Deduplicate (case-insensitive glob may match same file twice)
        seen = set()
        unique: list[dict] = []
        for f in files:
            if f["path"] not in seen:
                seen.add(f["path"])
                unique.append(f)

        # Sort newest first
        unique.sort(key=lambda x: x["modified"], reverse=True)

        return json.dumps(unique, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
