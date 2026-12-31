"""Biên bản giải quyết mâu thuẫn: một người chịu trách nhiệm, và lý do phải có test làm chứng."""
import json
import subprocess
import sys
from pathlib import Path

from multi.contract import Contract


def load_decision(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("integrator", "status", "conflict", "options", "chosen", "reasons", "evidence_tests", "instruction", "may_edit"):
        if not data.get(key):
            raise ValueError(f"{path.name}: thiếu {key}")
    if not isinstance(data["integrator"], str) or "," in data["integrator"]:
        raise ValueError("Chỉ được có một người chịu trách nhiệm tích hợp")
    if len(data["options"]) < 2 or data["chosen"] not in data["options"]:
        raise ValueError("Phải ghi đủ các phương án và chọn một trong số đó")
    return data


def evidence_holds(decision: dict, repo: Path) -> tuple[bool, str]:
    """Các test làm chứng phải tồn tại và pass trên repo hiện tại."""
    done = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", *decision["evidence_tests"]],
                          cwd=repo, capture_output=True, text=True, encoding="utf-8")
    lines = [line for line in done.stdout.splitlines() if "::" in line or " passed" in line or " failed" in line]
    return done.returncode == 0, "\n".join(lines) or done.stderr.strip()


def fix_contract(decision: dict) -> Contract:
    """Việc sửa theo quyết định cũng đi qua một bản giao việc có phạm vi."""
    return Contract(
        name="integrator-fix", goal=f"Áp dụng quyết định của người tích hợp: {decision['conflict']} là {decision['chosen']}.",
        may_edit=tuple(decision["may_edit"]), must_not=("Sửa test", "Thay đổi quyết định"),
        input=(*decision["may_edit"], "docs/http-conventions.md"), tools=("read", "edit", "pytest"),
        output=decision["instruction"],
        stop={"done_when": "Mọi test pass", "blocked_when": "Quyết định không làm test pass", "max_seconds": 170, "max_usd": 0.3},
    )
