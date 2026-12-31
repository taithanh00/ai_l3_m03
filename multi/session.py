"""Chạy một phiên Claude Code thật trong worktree, quyền lấy từ bản giao việc."""
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from multi.contract import REPORT_SCHEMA, Contract
from multi.proc import run_proc

MODEL = "claude-haiku-5-5"


@dataclass
class Session:
    name: str
    status: str  # done | blocked | timeout | error
    report: dict = field(default_factory=dict)
    tokens: int = 0
    usd: float = 0
    seconds: float = 0
    denied: list[str] = field(default_factory=list)
    log: str = ""


def find_claude() -> str:
    """CLAUDE_BIN, rồi PATH, rồi bản đi kèm extension VS Code."""
    found = os.getenv("CLAUDE_BIN") or shutil.which("claude")
    bundled = Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*")
    found = found or str(max(bundled, key=lambda p: p.stat().st_mtime, default=""))
    if not found:
        sys.exit("Không tìm thấy lệnh claude. Đặt biến môi trường CLAUDE_BIN.")
    return found


def permissions(contract: Contract) -> tuple[str, list[str]]:
    """Trả về (tool được thấy, luật được phép). Ngoài luật này thì harness từ chối vì không có ai để hỏi."""
    tools, allowed = ["Read", "Glob", "Grep"], ["Read", "Glob", "Grep"]
    if "edit" in contract.tools:
        tools += ["Edit", "Write"]
        allowed += [f"Edit({pattern})" for pattern in contract.may_edit]  # luật Edit áp cho cả Write
    if "pytest" in contract.tools:
        for shell in ("Bash", "PowerShell"):  # tên tool shell tùy hệ điều hành
            tools.append(shell)
            allowed.append(f"{shell}(python -m pytest:*)")
    return ",".join(tools), allowed


def run_session(contract: Contract, worktree: Path) -> Session:
    tools, allowed = permissions(contract)
    cmd = [find_claude(), "-p", "--model", MODEL, "--tools", tools, "--allowedTools", *allowed,
           "--permission-mode", "default", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands",
           "--no-session-persistence", "--max-budget-usd", str(contract.stop["max_usd"]),
           "--json-schema", json.dumps(REPORT_SCHEMA), "--output-format", "stream-json", "--verbose"]
    env = os.environ | {"PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        code, out, err = run_proc(cmd, contract.stop["max_seconds"], cwd=worktree, env=env, stdin=contract.prompt())
    except subprocess.TimeoutExpired:
        return Session(contract.name, "timeout", log="Phiên bị dừng vì quá thời gian")
    events = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
    end = next((e for e in reversed(events) if e.get("type") == "result"), None)
    log = readable(events, worktree)
    if end is None or end.get("is_error") or not isinstance(end.get("structured_output"), dict):
        reason = (end or {}).get("subtype") or err.strip()[-300:] or f"exit code {code}"
        return Session(contract.name, "error", log=f"{log}\nPhiên lỗi: {reason}")
    usage, report = end["usage"], end["structured_output"]
    tokens = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    denied = [f"{d['tool_name']} {json.dumps(d['tool_input'], ensure_ascii=False)[:150]}" for d in end.get("permission_denials", [])]
    return Session(contract.name, report["status"], report, tokens, round(end["total_cost_usd"], 4),
                   round(end["duration_ms"] / 1000, 1), [clean(d, worktree) for d in denied], log)


def clean(text: str, worktree: Path) -> str:
    """Bỏ đường dẫn riêng của máy khỏi log."""
    for path, name in ((worktree, "<worktree>"), (Path.home(), "~")):
        for form in (str(path), str(path).replace("\\", "\\\\"), path.as_posix()):
            text = text.replace(form, name)
    return text


def readable(events: list[dict], worktree: Path) -> str:
    lines = []
    for event in events:
        message = event.get("message")  # có loại sự kiện để message là chuỗi
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if block["type"] == "tool_use":
                lines.append(f"[gọi {block['name']}] {json.dumps(block['input'], ensure_ascii=False)[:600]}")
            elif block["type"] == "tool_result":
                text = block["content"] if isinstance(block["content"], str) else json.dumps(block["content"], ensure_ascii=False)
                lines.append(f"[{'LỖI' if block.get('is_error') else 'kết quả'}] {text[:600]}")
            elif block["type"] == "text" and block["text"].strip():
                lines.append(f"[model] {block['text'][:600]}")
    return clean("\n".join(lines), worktree)
