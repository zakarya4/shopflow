from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Coupon
from app.schemas import CouponCreate, CouponResponse
from app.services.pricing import appliquer_coupon

router = APIRouter(prefix="/coupons", tags=["coupons"])


class CouponApplyRequest(BaseModel):
    price: float = Field(..., gt=0)
    code: str = Field(..., min_length=1, max_length=20)


class CouponApplyResponse(BaseModel):
    code: str
    original_price: float
    discounted_price: float
    reduction: float


@router.post("/", response_model=CouponResponse, status_code=201)
def create_coupon(payload: CouponCreate, db: Session = Depends(get_db)):
    existing = db.query(Coupon).filter(Coupon.code == payload.code.upper()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon déjà existant")

    coupon = Coupon(**payload.model_dump())
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.post("/apply", response_model=CouponApplyResponse)
def apply_coupon(payload: CouponApplyRequest, db: Session = Depends(get_db)):
    coupon = db.query(Coupon).filter(Coupon.code == payload.code.upper()).first()
    if coupon is None:
        raise HTTPException(status_code=404, detail="Coupon introuvable")

    try:
        discounted_price = appliquer_coupon(payload.price, coupon)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return CouponApplyResponse(
        code=coupon.code,
        original_price=payload.price,
        discounted_price=discounted_price,
        reduction=coupon.reduction,
    )