"""Các bước dùng chung: giao việc song song, kiểm tra từng phiên, gộp qua một đầu mối."""
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from multi.contract import Contract
from multi.repo import add_worktree, changed_files, create_repo, git, overlaps, run_tests
from multi.session import Session, clean, run_session


class Pipeline:
    def __init__(self, root: Path):
        self.evidence = root / "evidence"
        self.evidence.mkdir(exist_ok=True)
        self.work = root / "workspace" / datetime.now().strftime("%Y%m%d-%H%M%S")
        self.repo = self.work / "repo"
        self.base = create_repo(root / "demo", self.repo)
        self.report = [f"Commit gốc: {self.base}"]
        self.sessions: list[Session] = []

    def delegate(self, contracts: list[Contract]) -> bool:
        """Chạy song song mỗi phiên một worktree, tách từ cùng một commit. True nếu nhận hết và không trùng file."""
        start = git(self.repo, "rev-parse", "HEAD")
        trees = {c.name: add_worktree(self.repo, c.name, start) for c in contracts}
        self.report += ["", "$ git worktree list", git(self.repo, "worktree", "list")]
        with ThreadPoolExecutor(len(contracts)) as pool:
            sessions = list(pool.map(lambda c: run_session(c, trees[c.name]), contracts))
        self.sessions += sessions
        changes = {c.name: changed_files(trees[c.name]) for c in contracts}
        accepted = [self.accept(c, s, trees[c.name], changes[c.name]) for c, s in zip(contracts, sessions)]
        clash = overlaps(changes)
        self.report += ["", f"File bị nhiều phiên cùng sửa: {clash or 'không có'}"]
        return all(accepted) and not clash

    def accept(self, contract: Contract, session: Session, tree: Path, files: list[str]) -> bool:
        """Kiểm tra bằng git diff và pytest do script tự chạy, không dựa vào lời kể của phiên."""
        outside = [file for file in files if not contract.allows(file)]
        passed, test_log = run_tests(tree)
        ok = (session.status == "done" and bool(files) and not outside and bool(session.report.get("evidence"))
              and (passed or not contract.tests_must_pass))
        self.report += [
            "", f"## Phiên {contract.name}: {'NHẬN' if ok else 'KHÔNG NHẬN'}",
            f"trạng thái: {session.status} | {session.seconds}s | {session.tokens} token | {session.usd} USD",
            f"file đã sửa: {files}", f"ngoài phạm vi: {outside or 'không có'}",
            f"bị harness từ chối: {session.denied or 'không có'}",
            f"pytest do script chạy lại trong worktree: {test_log.splitlines()[-1]}"
            + ("" if contract.tests_must_pass else "   (hợp đồng cho phép fail vì code do phiên khác làm)"),
        ]
        git(tree, "add", "-A")
        diff = git(tree, "diff", "--cached", "HEAD")
        (self.evidence / f"session-{contract.name}.md").write_text(
            f"# Phiên {contract.name}\n\n## Báo cáo của phiên\n\n```json\n"
            f"{clean(json.dumps(session.report, ensure_ascii=False, indent=2), tree)}\n```\n\n## Diff\n\n````diff\n{diff}\n````\n\n"
            f"## pytest do script chạy lại\n\n```\n{test_log}\n```\n\n## Log phiên\n\n````\n{session.log}\n````\n", encoding="utf-8")
        if ok:
            git(tree, "commit", "-q", "-m", f"{contract.name}: {contract.goal}")
        return ok

    def merge(self, contracts: list[Contract]) -> tuple[bool, str]:
        """Một đầu mối duy nhất gộp vào main rồi chạy bộ test chung."""
        for contract in contracts:
            git(self.repo, "merge", "-q", "--no-ff", f"agent/{contract.name}", "-m", f"Gộp agent/{contract.name}")
        passed, log = run_tests(self.repo)
        self.report += ["", "$ git log --graph --oneline --all", git(self.repo, "log", "--graph", "--oneline", "--all"),
                        "", "$ python -m pytest -q   (trên main sau khi gộp)", log,
                        "", f"KẾT QUẢ: bộ test chung {'PASS' if passed else 'FAIL'}"]
        return passed, log

    def save(self) -> None:
        text = clean("\n".join(self.report), self.work).replace("<worktree>", "workspace") + "\n"
        (self.evidence / "report.md").write_text(text, encoding="utf-8")
        rows = [{k: v for k, v in asdict(s).items() if k not in ("log", "report")} for s in self.sessions]
        (self.evidence / "sessions.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(text)
