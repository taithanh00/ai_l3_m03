ORDERS = {
    1: {"id": 1, "customer_id": 7, "status": "paid", "total": 225.0},
    2: {"id": 2, "customer_id": 7, "status": "cancelled", "total": 90.0},
}


def get_order(order_id: str) -> tuple[int, dict]:
    """GET /orders/{id}. Trả về (mã HTTP, nội dung JSON)."""
    return 200, ORDERS[int(order_id)]  # chưa xử lý id sai
