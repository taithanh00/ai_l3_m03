CUSTOMERS = {7: {"id": 7, "name": "Lan"}}


def get_customer(customer_id: str) -> tuple[int, dict]:
    """GET /customers/{id}. Trả về (mã HTTP, nội dung JSON)."""
    if not customer_id.isdecimal() or int(customer_id) < 1:
        return 400, {"error": "id phải là số nguyên dương"}
    customer = CUSTOMERS.get(int(customer_id))
    if customer is None:
        return 404, {"error": "không tìm thấy khách hàng"}
    return 200, customer
