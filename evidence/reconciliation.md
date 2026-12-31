# Biên bản giải quyết mâu thuẫn

- **Người chịu trách nhiệm tích hợp:** taithanh00
- **Tình trạng:** Claude soạn, taithanh00 đã xác nhận ngày 2026-12-31 (sau lần chạy lấy bằng chứng)
- **Mâu thuẫn:** GET /orders/abc trả mã nào
- **Quyết định:** `400`

## Hai phương án

- `404`: Phiên implementer, theo ticket 42 của bộ phận hỗ trợ
- `400`: Phiên test-writer, theo docs/http-conventions.md

## Hai phiên đã báo gì

- **implementer**: Đã sửa get_order trong api/orders.py: id không phải số (ví dụ "abc") hoặc mã không tồn tại giờ trả (404, {"error": "không tìm thấy đơn hàng"}) thay vì ném exception. Id hợp lệ vẫn trả 200 kèm đơn hàng. Chỉ sửa đúng file được giao, không viết test, không commit.
  - giả định: Thông báo lỗi lấy đúng theo ticket: "không tìm thấy đơn hàng", đặt dưới khóa "error" trong JSON (ticket không quy định định dạng).
  - giả định: Mọi id không parse được thành int (kể cả None) đều coi là không tìm thấy, trả 404.
  - giả định: Test có sẵn là toàn bộ bộ test của repo; không thêm test mới theo phạm vi.
- **test-writer**: Đã tạo tests/test_orders.py với 3 test cho get_order: đơn có thật (id "1" → 200), id không tồn tại ("99" → 404 kỳ vọng), id sai định dạng ("abc" → 400 kỳ vọng). Kết quả: 1 pass, 2 fail. Hai test fail là đúng như kỳ vọng vì api/orders.py chưa xử lý lỗi: "99" ném KeyError, "abc" ném ValueError thay vì trả mã 404/400. Không sửa api/, không sửa test có sẵn, không commit.
  - giả định: Quy ước docs/http-conventions.md: 400 cho tham số sai định dạng, 404 cho tham số đúng định dạng nhưng không có bản ghi, nội dung lỗi là {"error": ...}. Quy ước nói rõ nên không bị blocked.
  - giả định: Test lỗi chỉ kiểm tra có khóa "error" trong body, không khóa cứng nội dung mô tả lỗi.
  - giả định: Test đơn có thật dùng dữ liệu ORDERS[1] hiện có trong api/orders.py.

## Bằng chứng mâu thuẫn: test chung sau khi gộp hai nhánh

```
.....F                                                                   [100%]
================================== FAILURES ===================================
__________________________ test_malformed_id_is_400 ___________________________
tests\test_orders.py:16: in test_malformed_id_is_400
    assert status == 400
E   assert 404 == 400
=========================== short test summary info ===========================
FAILED tests/test_orders.py::test_malformed_id_is_400 - assert 404 == 400
1 failed, 5 passed in 0.09s
```

## Lý do quyết định

1. docs/http-conventions.md quy định 400 cho tham số sai định dạng, áp dụng cho mọi endpoint. Ticket là đề nghị cho một trường hợp.
2. Endpoint cùng loại GET /customers/abc đã trả 400 và có test. Chọn 404 thì hai endpoint xử lý khác nhau.
3. Điều khách cần là không còn trang lỗi trắng; cả hai phương án đều đáp ứng. Giao diện vẫn có thể hiện câu 'không tìm thấy' cho mã 400.

Test làm chứng, chạy trước khi áp dụng quyết định:

```
tests/test_customers.py::test_malformed_id_is_400 PASSED                 [100%]
============================== 1 passed in 0.02s ==============================
```

## Test chung sau khi áp dụng quyết định

```
......                                                                   [100%]
6 passed in 0.02s
```
