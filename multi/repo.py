"""Thao tác Git: repo demo, worktree cho từng phiên, kiểm tra phạm vi, merge, chạy test chung."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

IDENTITY = {f"GIT_{who}_{key}": value for who in ("AUTHOR", "COMMITTER")
            for key, value in (("NAME", "demo"), ("EMAIL", "demo@example.com"))}


def git(repo: Path, *args: str, check: bool = True) -> str:
    cmd = ["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", "core.quotepath=false", *args]
    done = subprocess.run(cmd, cwd=repo, env=os.environ | IDENTITY, capture_output=True, text=True, encoding="utf-8")
    if check and done.returncode:
        raise RuntimeError(f"git {' '.join(args)} lỗi: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.strip()


def create_repo(source: Path, target: Path) -> str:
    """Trả về mã commit gốc."""
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    git(target, "init", "-q", "-b", "main")
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "API đơn hàng và khách hàng")
    return git(target, "rev-parse", "HEAD")


def add_worktree(repo: Path, name: str, base: str) -> Path:
    """Mỗi phiên một thư mục và một branch riêng, cùng tách từ một commit gốc."""
    path = repo.parent / f"wt-{name}"
    git(repo, "worktree", "add", "-q", "-b", f"agent/{name}", str(path), base)
    return path


def changed_files(worktree: Path) -> list[str]:
    return sorted({*git(worktree, "diff", "--name-only", "HEAD").splitlines(),
                   *git(worktree, "ls-files", "--others", "--exclude-standard").splitlines()})


def overlaps(changes: dict[str, list[str]]) -> dict[str, list[str]]:
    """File bị từ hai phiên trở lên cùng sửa."""
    owners: dict[str, list[str]] = {}
    for name, files in changes.items():
        for file in files:
            owners.setdefault(file, []).append(name)
    return {file: names for file, names in owners.items() if len(names) > 1}


def run_tests(folder: Path) -> tuple[bool, str]:
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"], cwd=folder,
                          capture_output=True, text=True, encoding="utf-8", timeout=60,
                          env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"})
    return done.returncode == 0, (done.stdout + done.stderr).strip()
