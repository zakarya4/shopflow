from sqlalchemy.orm import Session, joinedload

from app.models import Cart, CartItem, Coupon, Order, OrderItem, Product
from app.services.pricing import calcul_prix_ttc, calculer_total
from app.services.stock import reserver_stock


VALID_STATUS = {"pending", "confirmed", "shipped"}


def create_order_from_cart(session: Session, user_id: int, coupon_code: str | None = None) -> Order:
    cart = (
        session.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.product))
        .filter(Cart.user_id == user_id)
        .first()
    )

    if cart is None or not cart.items:
        raise ValueError("Panier vide")

    coupon = None
    if coupon_code:
        coupon = session.query(Coupon).filter(Coupon.code == coupon_code.upper()).first()
        if coupon is None:
            raise ValueError("Coupon introuvable")
        if not coupon.actif:
            raise ValueError("Coupon inactif")

    produits = []
    total_ht = 0.0

    for item in cart.items:
        product = item.product
        if product is None:
            raise ValueError("Produit introuvable dans le panier")

        reserver_stock(product, item.quantity, session)
        produits.append((product, item.quantity))
        total_ht += product.price * item.quantity

    total_ht = round(total_ht, 2)
    total_ttc = calculer_total(produits, coupon)

    order = Order(
        user_id=user_id,
        total_ht=total_ht,
        total_ttc=total_ttc,
        coupon_code=coupon.code if coupon else None,
        status="pending",
    )
    session.add(order)
    session.commit()
    session.refresh(order)

    for item in cart.items:
        session.add(
            OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.product.price,
            )
        )

    for item in list(cart.items):
        session.delete(item)

    session.commit()

    order = (
        session.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order.id)
        .first()
    )
    return order


def get_order(session: Session, order_id: int) -> Order | None:
    return (
        session.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )


def update_order_status(session: Session, order_id: int, status: str) -> Order:
    status = status.lower()
    if status not in VALID_STATUS:
        raise ValueError("Statut invalide")

    order = session.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise ValueError("Commande introuvable")

    order.status = status
    session.commit()
    session.refresh(order)
    return order