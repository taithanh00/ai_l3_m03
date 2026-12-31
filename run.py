"""Hai phiên song song ra kết quả mâu thuẫn. Bộ test chung phát hiện, một người tích hợp quyết định, rồi test lại.

Chạy: python run.py            (kết quả ghi vào evidence/, repo thật ở workspace/)
"""
import json
import sys
from pathlib import Path

from multi.contract import load_contract
from multi.decision import evidence_holds, fix_contract, load_decision
from multi.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent


def claims(pipeline: Pipeline) -> str:
    return "\n".join(f"- **{s.name}**: {s.report['summary']}\n" + "\n".join(f"  - giả định: {a}" for a in s.report["assumptions"])
                     for s in pipeline.sessions[:2])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    contracts = [load_contract(ROOT / "contracts" / f"{name}.json") for name in ("implementer", "test-writer")]
    decision = load_decision(ROOT / "integrator" / "decision.json")
    pipeline = Pipeline(ROOT)
    if not pipeline.delegate(contracts):
        pipeline.report.append("DỪNG: có phiên không đạt, không gộp.")
        pipeline.save()
        return 1
    passed, before = pipeline.merge(contracts)
    if passed:
        pipeline.report.append("Hai phiên không mâu thuẫn, không cần quyết định.")
        pipeline.save()
        return 0

    pipeline.report += ["", "## MÂU THUẪN: gộp không xung đột ở mức Git nhưng bộ test chung fail"]
    holds, proof = evidence_holds(decision, pipeline.repo)
    if not holds:
        raise SystemExit(f"Test làm chứng cho quyết định không pass:\n{proof}")
    fix = fix_contract(decision)
    fixed = pipeline.delegate([fix])
    after = "chưa chạy"
    if fixed:
        fixed, after = pipeline.merge([fix])
    options = "\n".join(f"- `{code}`: {source}" for code, source in decision["options"].items())
    reasons = "\n".join(f"{i}. {reason}" for i, reason in enumerate(decision["reasons"], 1))
    (pipeline.evidence / "reconciliation.md").write_text(f"""# Biên bản giải quyết mâu thuẫn

- **Người chịu trách nhiệm tích hợp:** {decision['integrator']}
- **Tình trạng:** {decision['status']}
- **Mâu thuẫn:** {decision['conflict']}
- **Quyết định:** `{decision['chosen']}`

## Hai phương án

{options}

## Hai phiên đã báo gì

{claims(pipeline)}

## Bằng chứng mâu thuẫn: test chung sau khi gộp hai nhánh

```
{before}
```

## Lý do quyết định

{reasons}

Test làm chứng, chạy trước khi áp dụng quyết định:

```
{proof}
```

## Test chung sau khi áp dụng quyết định

```
{after}
```
""", encoding="utf-8")
    pipeline.save()
    print(json.dumps({"đã giải quyết": fixed}, ensure_ascii=False))
    return 0 if fixed else 1


if __name__ == "__main__":
    sys.exit(main())
