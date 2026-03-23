# Email Reader MCP Server

本地 MCP server，讓 Claude Code 直接讀取 Outlook `.msg` 和 `.eml` 郵件檔案。

## 安裝

```bash
cd email_server
pip install -r requirements.txt
```

## 設定

專案根目錄的 `.mcp.json` 已設定好，重新啟動 Claude Code session 即可自動載入。

```json
{
  "mcpServers": {
    "email-reader": {
      "command": "python3",
      "args": ["email_server/server.py"]
    }
  }
}
```

## 提供的 Tools

### `read_email`

讀取郵件檔案，回傳結構化 JSON（主旨、寄件人、收件人、日期、本文、附件清單）。

```
read_email(file_path="/path/to/email.msg")
```

### `extract_attachment`

提取郵件中的特定附件。文字檔回傳純文字，二進位檔回傳 base64 編碼。

```
extract_attachment(file_path="/path/to/email.eml", index=0)
extract_attachment(file_path="/path/to/email.msg", filename="report.pdf")
```

### `list_emails`

列出目錄下所有 `.msg` / `.eml` 檔案。

```
list_emails(directory="/path/to/mailbox")
list_emails(directory="/path/to/mailbox", recursive=True)
```

## 限制

- 附件大小上限：10 MB
- HTML body 超過 50,000 字元會被截斷
- 加密或 S/MIME 簽署的郵件可能無法完整解析

## 手動測試

```bash
python3 server.py
```

Server 啟動後會透過 stdio 等待 JSON-RPC 請求。可用 [MCP Inspector](https://github.com/modelcontextprotocol/inspector) 進行互動測試。
