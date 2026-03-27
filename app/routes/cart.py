from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CartItemCreate, CartResponse
from app.services.cart import add_item_to_cart, get_cart_with_items, compute_cart_subtotal

router = APIRouter(prefix="/cart", tags=["cart"])


@router.post("/", response_model=CartResponse, status_code=201)
def add_to_cart(
    payload: CartItemCreate,
    user_id: int = Query(..., gt=0),
    db: Session = Depends(get_db),
):
    try:
        cart = add_item_to_cart(db, user_id, payload.product_id, payload.quantity)
        return CartResponse.model_validate(
            {
                "id": cart.id,
                "user_id": cart.user_id,
                "items": cart.items,
                "sous_total": compute_cart_subtotal(cart),
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{user_id}", response_model=CartResponse)
def get_cart(user_id: int, db: Session = Depends(get_db)):
    cart = get_cart_with_items(db, user_id)
    return CartResponse.model_validate(
        {
            "id": cart.id,
            "user_id": cart.user_id,
            "items": cart.items,
            "sous_total": compute_cart_subtotal(cart),
        }
    )