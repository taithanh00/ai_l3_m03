# M03: Result reconciliation

Hai phiên song song cho kết quả mâu thuẫn. Bộ test chung phát hiện, một người tích hợp quyết định dựa trên bằng chứng, rồi test lại.

## Cần nộp nằm ở đâu

| Phần | File |
|---|---|
| **Biên bản**: hai kết quả, người chịu trách nhiệm, quyết định, lý do, bằng chứng | [evidence/reconciliation.md](evidence/reconciliation.md) |
| Quyết định dạng máy đọc được | [integrator/decision.json](integrator/decision.json) |
| Test chung trước và sau khi giải quyết | [evidence/report.md](evidence/report.md) |
| Code | [multi/decision.py](multi/decision.py), [run.py](run.py) |

> **Người quyết định:** `taithanh00` là người tích hợp và đã xác nhận chọn 400 ngày 2026-12-31. Nội dung quyết định do Claude soạn, xác nhận được ghi sau lần chạy lấy bằng chứng.

## Chuyện gì đã xảy ra

`GET /orders/abc` nên trả mã nào?

| Phiên | Đọc tài liệu | Kết quả |
|---|---|---|
| implementer | Ticket hỗ trợ số 42 | Code trả **404** |
| test-writer | Quy ước HTTP của dự án | Test đòi **400** |

1. Hai phiên sửa hai file khác nhau, nên Git gộp **không báo xung đột**.
2. Bộ test chung fail: `assert 404 == 400`. Mâu thuẫn lộ ra nhờ test, không nhờ Git.
3. Quyết định: **400**. Quy ước áp dụng cho mọi endpoint, và `GET /customers/abc` đã trả 400, có test chứng minh.
4. Phiên `integrator-fix` sửa đúng một file theo quyết định. Bộ test chung: **6 passed**.

Mâu thuẫn được tạo có chủ đích bằng cách cho hai phiên đọc hai tài liệu khác nhau. Kết quả của hai phiên là do model tự làm ra.

## Lớp mềm và lớp cứng

| Model | Code |
|---|---|
| Viết code, viết test, nêu giả định | Chạy bộ test chung để phát hiện mâu thuẫn |
| Sửa theo quyết định | Bắt buộc có đúng một người tích hợp, đủ phương án và lý do |
| | Test làm chứng phải tồn tại và pass thì quyết định mới được áp dụng |
| | Phiên sửa không có quyền đụng vào test |

## Chạy

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
.venv\Scripts\python -m pytest -q
```
