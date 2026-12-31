import json
from pathlib import Path

import pytest

from multi.contract import ContractError, load_contract
from multi.decision import evidence_holds, fix_contract, load_decision
from multi.repo import add_worktree, changed_files, create_repo, git, overlaps, run_tests
from multi.session import permissions, readable

ROOT = Path(__file__).parent.parent
CONTRACTS = sorted((ROOT / "contracts").glob("*.json"))


@pytest.fixture
def repo(tmp_path):
    create_repo(ROOT / "demo", tmp_path / "repo")
    return tmp_path / "repo"


def test_contracts_do_not_overlap():
    owners = {c.name: list(c.may_edit) for c in map(load_contract, CONTRACTS)}
    assert len(owners) >= 2 and overlaps(owners) == {}


@pytest.mark.parametrize("change", [
    lambda d: d.pop("goal"), lambda d: d.pop("scope"), lambda d: d.pop("input"), lambda d: d.pop("tools"),
    lambda d: d.pop("output"), lambda d: d.pop("stop"), lambda d: d.update(goal=" "), lambda d: d.update(input=[]),
    lambda d: d.update(tools=["shell"]), lambda d: d["scope"].update(may_edit=["**"]),
    lambda d: d["scope"].update(may_edit=["../x.py"]), lambda d: d["stop"].update(max_seconds=0),
])
def test_incomplete_contract_is_refused(tmp_path, change):
    data = json.loads(CONTRACTS[0].read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "c.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ContractError):
        load_contract(path)


def test_permissions_come_from_contract():
    contract = next(c for c in map(load_contract, CONTRACTS) if "pytest" not in c.tools or len(c.tools) == 3)
    tools, allowed = permissions(contract)
    assert f"Edit({contract.may_edit[0]})" in allowed and "Edit" not in allowed
    assert ("PowerShell" in tools) == ("pytest" in contract.tools)


def test_worktrees_are_isolated(repo):
    base = git(repo, "rev-parse", "HEAD")
    one, two = add_worktree(repo, "one", base), add_worktree(repo, "two", base)
    (one / "api" / "orders.py").write_text("x = 1", encoding="utf-8")
    (one / "docs" / "mới.md").write_text("a", encoding="utf-8")
    assert changed_files(one) == ["api/orders.py", "docs/mới.md"]
    assert changed_files(two) == changed_files(repo) == []


def test_overlap_is_found():
    assert overlaps({"a": ["x.py", "y.py"], "b": ["y.py"]}) == {"y.py": ["a", "b"]}


def test_demo_starts_green(repo):
    assert run_tests(repo)[0]


DECISION = ROOT / "integrator" / "decision.json"


@pytest.mark.parametrize("change", [
    {"integrator": ""}, {"integrator": "an, binh"}, {"chosen": "500"}, {"reasons": []}, {"evidence_tests": []},
])
def test_incomplete_decision_is_refused(tmp_path, change):
    path = tmp_path / "d.json"
    path.write_text(json.dumps(json.loads(DECISION.read_text(encoding="utf-8")) | change), encoding="utf-8")
    with pytest.raises(ValueError):
        load_decision(path)


def test_evidence_must_really_pass(repo):
    decision = load_decision(DECISION)
    assert evidence_holds(decision, repo)[0]
    assert not evidence_holds(decision | {"evidence_tests": ["tests/test_customers.py::khong_co"]}, repo)[0]


def test_fix_cannot_touch_tests():
    assert not fix_contract(load_decision(DECISION)).allows("tests/test_orders.py")


def test_log_reader_accepts_every_event_shape(tmp_path):
    events = [{"type": "system", "message": "chuỗi"}, {"type": "result"}, {"message": {"content": "chuỗi"}},
              {"message": {"content": [{"type": "text", "text": f"xem {tmp_path}"}]}}]
    assert readable(events, tmp_path) == "[model] xem <worktree>"
