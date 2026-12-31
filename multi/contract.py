"""Bản giao việc: đủ 6 mục thì mới được giao, và là nguồn duy nhất để cấp quyền cho phiên con."""
import json
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

TOOLS = ("read", "edit", "pytest")
REPORT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["status", "summary", "assumptions", "evidence"],
    "properties": {
        "status": {"enum": ["done", "blocked"]},
        "summary": {"type": "string"},
        "assumptions": {"type": "array", "items": {"type": "string"}, "description": "Giả định đã dùng, để người tích hợp đối chiếu"},
        "evidence": {"type": "array", "items": {"type": "string"}, "description": "Lệnh đã chạy và kết quả, hoặc file:dòng làm căn cứ"},
    },
}


class ContractError(ValueError):
    pass


@dataclass(frozen=True)
class Contract:
    name: str
    goal: str
    may_edit: tuple[str, ...]
    must_not: tuple[str, ...]
    input: tuple[str, ...]
    tools: tuple[str, ...]
    output: str
    stop: dict
    tests_must_pass: bool = True  # False khi phiên viết test cho code mà phiên khác đang làm

    def allows(self, path: str) -> bool:
        return any(fnmatch(path, pattern) for pattern in self.may_edit)

    def prompt(self) -> str:
        lines = [
            "Bạn là một phiên con. Làm đúng bản giao việc sau, không làm thêm.",
            f"MỤC TIÊU: {self.goal}",
            f"PHẠM VI: chỉ tạo hoặc sửa {', '.join(self.may_edit)}. Không được: {'; '.join(self.must_not)}.",
            f"ĐẦU VÀO: đọc {', '.join(self.input)}.",
            f"TOOL: {', '.join(self.tools)}." + (" Chạy test bằng lệnh: python -m pytest -q" if "pytest" in self.tools else ""),
            f"ĐẦU RA: {self.output}",
            f"DỪNG KHI: {self.stop['done_when']}. Báo blocked khi: {self.stop['blocked_when']}.",
            "Không commit. Kết thúc bằng báo cáo có status, summary, assumptions và evidence kiểm chứng được.",
        ]
        return "\n".join(lines)


def load_contract(path: Path) -> Contract:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        contract = Contract(
            data["name"], data["goal"], tuple(data["scope"]["may_edit"]), tuple(data["scope"]["must_not"]),
            tuple(data["input"]), tuple(data["tools"]), data["output"], data["stop"],
            data.get("tests_must_pass", True),
        )
        stop = contract.stop
        texts = [contract.name, contract.goal, contract.output, stop["done_when"], stop["blocked_when"]]
        limits = [stop["max_seconds"], stop["max_usd"]]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ContractError(f"{path.name}: thiếu hoặc sai mục {exc}") from exc
    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise ContractError(f"{path.name}: có mục để trống")
    if not all((contract.may_edit, contract.must_not, contract.input, contract.tools)):
        raise ContractError(f"{path.name}: phạm vi, đầu vào và tool không được để trống")
    if not set(contract.tools) <= set(TOOLS):
        raise ContractError(f"{path.name}: tool chỉ được là {TOOLS}")
    if any(pattern.startswith(("/", "*")) or ".." in pattern or ":" in pattern for pattern in contract.may_edit):
        raise ContractError(f"{path.name}: phạm vi quá rộng hoặc ra ngoài repo")
    if not all(isinstance(n, (int, float)) and n > 0 for n in limits):
        raise ContractError(f"{path.name}: giới hạn phải lớn hơn 0")
    return contract
