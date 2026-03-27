import pytest

from app.models import CartItem, Product, Coupon
from app.services.order import (
    create_order_from_cart,
    get_order,
    update_order_status,
)


@pytest.mark.unit
class TestCreateOrder:
    def test_creer_commande_depuis_panier(self, db_session):
        # produit
        product = Product(name="PC", price=1000.0, stock=10, active=True)
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        # panier
        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=1)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=2))
        db_session.commit()

        order = create_order_from_cart(db_session, user_id=1)

        assert order.user_id == 1
        assert order.total_ht == 2000.0
        assert order.total_ttc == 2400.0
        assert order.status == "pending"
        assert len(order.items) == 1

    def test_panier_vide_leve_exception(self, db_session):
        with pytest.raises(ValueError, match="Panier vide"):
            create_order_from_cart(db_session, user_id=999)

    def test_coupon_applique(self, db_session):
        product = Product(name="PC", price=100.0, stock=10, active=True)
        coupon = Coupon(code="PROMO20", reduction=20.0, actif=True)

        db_session.add_all([product, coupon])
        db_session.commit()
        db_session.refresh(product)

        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=2)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
        db_session.commit()

        order = create_order_from_cart(db_session, user_id=2, coupon_code="PROMO20")

        assert order.total_ht == 100.0
        assert order.total_ttc == 96.0  # 120 TTC → -20%

    def test_coupon_invalide(self, db_session):
        product = Product(name="PC", price=100.0, stock=10, active=True)
        db_session.add(product)
        db_session.commit()

        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=3)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
        db_session.commit()

        with pytest.raises(ValueError, match="Coupon introuvable"):
            create_order_from_cart(db_session, user_id=3, coupon_code="FAKE")

    def test_coupon_inactif(self, db_session):
        product = Product(name="PC", price=100.0, stock=10, active=True)
        coupon = Coupon(code="PROMO20", reduction=20.0, actif=False)

        db_session.add_all([product, coupon])
        db_session.commit()

        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=4)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
        db_session.commit()

        with pytest.raises(ValueError, match="Coupon inactif"):
            create_order_from_cart(db_session, user_id=4, coupon_code="PROMO20")


@pytest.mark.unit
class TestGetOrder:
    def test_get_order(self, db_session):
        product = Product(name="PC", price=100.0, stock=10, active=True)
        db_session.add(product)
        db_session.commit()

        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=5)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
        db_session.commit()

        order = create_order_from_cart(db_session, user_id=5)

        loaded = get_order(db_session, order.id)

        assert loaded.id == order.id
        assert len(loaded.items) == 1


@pytest.mark.unit
class TestUpdateOrderStatus:
    def test_update_status(self, db_session):
        product = Product(name="PC", price=100.0, stock=10, active=True)
        db_session.add(product)
        db_session.commit()

        from app.services.cart import get_or_create_cart

        cart = get_or_create_cart(db_session, user_id=6)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
        db_session.commit()

        order = create_order_from_cart(db_session, user_id=6)

        updated = update_order_status(db_session, order.id, "confirmed")

        assert updated.status == "confirmed"

    def test_status_invalide(self, db_session):
        with pytest.raises(ValueError, match="Statut invalide"):
            update_order_status(db_session, 1, "invalid")

    def test_commande_introuvable(self, db_session):
        with pytest.raises(ValueError, match="Commande introuvable"):
            update_order_status(db_session, 999, "confirmed")