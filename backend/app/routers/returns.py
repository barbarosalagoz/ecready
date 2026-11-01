import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EcReturn, Party
from app.db.session import get_db
from app.routers.auth import get_party
from app.schemas.models import ReturnCreate, ReturnDetail, ReturnFiled, ReturnOut
from app.services.ec_filing import build_return, render_pdf

router = APIRouter()


def _get(db: Session, party: Party, return_id: uuid.UUID) -> EcReturn:
    ret = db.get(EcReturn, return_id)
    if ret is None or ret.party_id != party.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Return not found")
    return ret


def _detail(db: Session, party: Party, ret: EcReturn) -> ReturnDetail:
    preview = build_return(db, party, ret.period_start, ret.period_end)
    if ret.status == "draft":
        # Drafts track later category edits; filed returns keep the totals they were filed with.
        ret.total_donations = preview.totals.donations
        ret.total_expenditure = preview.totals.expenditure
        db.commit()
    return ReturnDetail(**ReturnOut.model_validate(ret).model_dump(), preview=preview)


@router.get("", response_model=list[ReturnOut])
def list_returns(party: Party = Depends(get_party), db: Session = Depends(get_db)):
    return db.scalars(
        select(EcReturn).where(EcReturn.party_id == party.id).order_by(EcReturn.period_start.desc())
    ).all()


@router.post("", response_model=ReturnDetail, status_code=status.HTTP_201_CREATED)
def create_return(body: ReturnCreate, party: Party = Depends(get_party), db: Session = Depends(get_db)):
    if body.period_end < body.period_start:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Period end is before period start")
    existing = db.scalar(select(EcReturn).where(
        EcReturn.party_id == party.id,
        EcReturn.period_start == body.period_start,
        EcReturn.period_end == body.period_end,
    ))
    ret = existing or EcReturn(party_id=party.id, period_start=body.period_start, period_end=body.period_end)
    if existing is None:
        db.add(ret)
        db.flush()
    return _detail(db, party, ret)


@router.get("/{return_id}", response_model=ReturnDetail)
def get_return(return_id: uuid.UUID, party: Party = Depends(get_party), db: Session = Depends(get_db)):
    return _detail(db, party, _get(db, party, return_id))


@router.get("/{return_id}/pdf")
def return_pdf(return_id: uuid.UUID, party: Party = Depends(get_party), db: Session = Depends(get_db)):
    ret = _get(db, party, return_id)
    pdf = render_pdf(build_return(db, party, ret.period_start, ret.period_end), ret.id)
    filename = f"ec-return-{ret.period_start:%Y-%m-%d}-to-{ret.period_end:%Y-%m-%d}.pdf"
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/{return_id}/filed", response_model=ReturnOut)
def mark_filed(return_id: uuid.UUID, body: ReturnFiled, party: Party = Depends(get_party),
               db: Session = Depends(get_db)):
    ret = _get(db, party, return_id)
    ret.status = "filed"
    ret.filed_at = datetime.now(timezone.utc)
    ret.ec_submission_ref = body.ec_submission_ref
    db.commit()
    return ret
