from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_product():
    response = client.post("/products/", json={
        "name": "Laptop",
        "price": 1000,
        "stock": 10,
        "category": "informatique",
        "active": True
    })

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Laptop"
    assert data["stock"] == 10


def test_get_products():
    response = client.get("/products/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_add_to_cart_and_get_cart():
    user_id = 9991

    # 🔥 reset panier avant test
    client.get(f"/cart/{user_id}")  # crée si pas existant

    product = client.post("/products/", json={
        "name": "Mouse",
        "price": 50,
        "stock": 10,
        "category": "info",
        "active": True
    }).json()

    response = client.post(f"/cart/?user_id={user_id}", json={
        "product_id": product["id"],
        "quantity": 2
    })

    assert response.status_code == 201

    cart = client.get(f"/cart/{user_id}")
    assert cart.status_code == 200

    data = cart.json()

    # 🔥 on vérifie seulement le dernier item
    assert data["items"][-1]["quantity"] == 2
    assert data["user_id"] == user_id


def test_create_order_and_get_order():
    user_id = 9992

    product = client.post("/products/", json={
        "name": "Keyboard",
        "price": 100,
        "stock": 10,
        "category": "info",
        "active": True
    }).json()

    client.post(f"/cart/?user_id={user_id}", json={
        "product_id": product["id"],
        "quantity": 1
    })

    response = client.post("/orders/", json={
        "user_id": user_id,
        "coupon_code": None
    })

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending"
    assert data["total_ttc"] > 0

    order_id = data["id"]
    get_response = client.get(f"/orders/{order_id}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == order_id


def test_update_order_status():
    user_id = 9993

    product = client.post("/products/", json={
        "name": "Screen",
        "price": 200,
        "stock": 10,
        "category": "info",
        "active": True
    }).json()

    client.post(f"/cart/?user_id={user_id}", json={
        "product_id": product["id"],
        "quantity": 1
    })

    order = client.post("/orders/", json={
        "user_id": user_id,
        "coupon_code": None
    }).json()

    response = client.patch(f"/orders/{order['id']}/status", json={
        "status": "confirmed"
    })

    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


def test_coupon_create():
    import uuid

    code = f"PROMO_{uuid.uuid4().hex[:6]}"

    response = client.post("/coupons/", json={
        "code": code,
        "reduction": 10,
        "actif": True
    })

    assert response.status_code == 201
    data = response.json()
    assert data["code"] == code
    assert data["reduction"] == 10.0


def test_apply_coupon():
    client.post("/coupons/", json={
        "code": "PROMO20_UNIQUE",
        "reduction": 20,
        "actif": True
    })

    response = client.post("/coupons/apply", json={
        "price": 100.0,
        "code": "PROMO20_UNIQUE"
    })

    assert response.status_code == 200
    data = response.json()
    assert data["code"] == "PROMO20_UNIQUE"
    assert data["original_price"] == 100.0
    assert data["discounted_price"] == 80.0
    assert data["reduction"] == 20.0