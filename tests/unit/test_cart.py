import pytest

from app.models import Cart, CartItem, Product
from app.services.cart import (
    get_or_create_cart,
    add_item_to_cart,
    get_cart_with_items,
    compute_cart_subtotal,
    clear_cart,
)


@pytest.mark.unit
class TestGetOrCreateCart:
    def test_cree_panier_si_absent(self, db_session):
        cart = get_or_create_cart(db_session, user_id=42)

        assert cart is not None
        assert cart.user_id == 42
        assert cart.id is not None

    def test_retourne_panier_existant(self, db_session):
        cart1 = get_or_create_cart(db_session, user_id=42)
        cart2 = get_or_create_cart(db_session, user_id=42)

        assert cart1.id == cart2.id


@pytest.mark.unit
class TestAddItemToCart:
    def test_ajoute_produit_au_panier(self, db_session):
        product = Product(
            name="Clavier",
            price=50.0,
            stock=10,
            category="informatique",
            active=True,
        )
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        cart = add_item_to_cart(db_session, user_id=1, product_id=product.id, quantity=2)

        assert cart.user_id == 1
        assert len(cart.items) == 1
        assert cart.items[0].product_id == product.id
        assert cart.items[0].quantity == 2

    def test_ajoute_meme_produit_incremente_quantite(self, db_session):
        product = Product(
            name="Souris",
            price=25.0,
            stock=10,
            active=True,
        )
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        add_item_to_cart(db_session, user_id=1, product_id=product.id, quantity=2)
        cart = add_item_to_cart(db_session, user_id=1, product_id=product.id, quantity=3)

        assert len(cart.items) == 1
        assert cart.items[0].quantity == 5

    def test_produit_introuvable_leve_exception(self, db_session):
        with pytest.raises(ValueError, match="Produit introuvable ou inactif"):
            add_item_to_cart(db_session, user_id=1, product_id=9999, quantity=1)

    def test_produit_inactif_leve_exception(self, db_session):
        product = Product(
            name="Produit inactif",
            price=10.0,
            stock=5,
            active=False,
        )
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        with pytest.raises(ValueError, match="Produit introuvable ou inactif"):
            add_item_to_cart(db_session, user_id=1, product_id=product.id, quantity=1)


@pytest.mark.unit
class TestGetCartWithItems:
    def test_retourne_panier_existant_avec_items(self, db_session):
        product = Product(
            name="Ecran",
            price=200.0,
            stock=4,
            active=True,
        )
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        cart = get_or_create_cart(db_session, user_id=7)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=2))
        db_session.commit()

        loaded_cart = get_cart_with_items(db_session, user_id=7)

        assert loaded_cart.id == cart.id
        assert len(loaded_cart.items) == 1
        assert loaded_cart.items[0].quantity == 2
        assert loaded_cart.items[0].product.name == "Ecran"

    def test_cree_panier_si_absent(self, db_session):
        cart = get_cart_with_items(db_session, user_id=999)

        assert cart is not None
        assert cart.user_id == 999
        assert cart.items == []


@pytest.mark.unit
class TestComputeCartSubtotal:
    def test_sous_total_panier_vide(self, db_session):
        cart = get_or_create_cart(db_session, user_id=100)

        assert compute_cart_subtotal(cart) == 0.0

    def test_sous_total_correct(self, db_session):
        p1 = Product(name="P1", price=50.0, stock=10, active=True)
        p2 = Product(name="P2", price=30.0, stock=10, active=True)
        db_session.add_all([p1, p2])
        db_session.commit()
        db_session.refresh(p1)
        db_session.refresh(p2)

        cart = get_or_create_cart(db_session, user_id=101)
        db_session.add_all(
            [
                CartItem(cart_id=cart.id, product_id=p1.id, quantity=2),
                CartItem(cart_id=cart.id, product_id=p2.id, quantity=1),
            ]
        )
        db_session.commit()

        cart = get_cart_with_items(db_session, user_id=101)

        assert compute_cart_subtotal(cart) == 130.0

    def test_ignore_item_sans_produit(self, db_session):
        cart = get_or_create_cart(db_session, user_id=102)
        item = CartItem(cart_id=cart.id, product_id=9999, quantity=2)
        db_session.add(item)
        db_session.commit()

        cart = db_session.query(Cart).filter(Cart.id == cart.id).first()

        assert compute_cart_subtotal(cart) == 0.0


@pytest.mark.unit
class TestClearCart:
    def test_vider_panier_supprime_tous_les_items(self, db_session):
        product = Product(name="PC", price=1000.0, stock=5, active=True)
        db_session.add(product)
        db_session.commit()
        db_session.refresh(product)

        cart = get_or_create_cart(db_session, user_id=55)
        db_session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=2))
        db_session.commit()

        cart = get_cart_with_items(db_session, user_id=55)
        assert len(cart.items) == 1

        clear_cart(db_session, cart)

        cart = get_cart_with_items(db_session, user_id=55)
        assert cart.items == []