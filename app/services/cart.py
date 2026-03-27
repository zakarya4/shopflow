from sqlalchemy.orm import Session, joinedload

from app.models import Cart, CartItem, Product


def get_or_create_cart(session: Session, user_id: int) -> Cart:
    cart = session.query(Cart).filter(Cart.user_id == user_id).first()
    if cart is None:
        cart = Cart(user_id=user_id)
        session.add(cart)
        session.commit()
        session.refresh(cart)
    return cart


def add_item_to_cart(session: Session, user_id: int, product_id: int, quantity: int) -> Cart:
    cart = get_or_create_cart(session, user_id)

    product = session.query(Product).filter(
        Product.id == product_id,
        Product.active.is_(True)
    ).first()

    if product is None:
        raise ValueError("Produit introuvable ou inactif")

    item = (
        session.query(CartItem)
        .filter(CartItem.cart_id == cart.id, CartItem.product_id == product_id)
        .first()
    )

    if item:
        item.quantity += quantity
    else:
        item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
        session.add(item)

    session.commit()

    return (
        session.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.product))
        .filter(Cart.id == cart.id)
        .first()
    )


def get_cart_with_items(session: Session, user_id: int) -> Cart:
    cart = (
        session.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.product))
        .filter(Cart.user_id == user_id)
        .first()
    )

    if cart is None:
        cart = Cart(user_id=user_id)
        session.add(cart)
        session.commit()

        cart = (
            session.query(Cart)
            .options(joinedload(Cart.items).joinedload(CartItem.product))
            .filter(Cart.id == cart.id)
            .first()
        )

    return cart


def compute_cart_subtotal(cart: Cart) -> float:
    total = 0.0
    for item in cart.items:
        if item.product:
            total += item.product.price * item.quantity
    return round(total, 2)


def clear_cart(session: Session, cart: Cart) -> None:
    for item in list(cart.items):
        session.delete(item)
    session.commit()