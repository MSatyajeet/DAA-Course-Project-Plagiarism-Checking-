"""User History and Report Management API Router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ComparisonRecord, User
from ..schemas import HistoryItemResponse, HistoryDetailResponse
from ..auth.dependencies import get_current_user

router = APIRouter(prefix="/history", tags=["History Management"])


@router.get("", response_model=List[HistoryItemResponse])
def get_user_history(
    tool_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves saved comparison records scoped strictly to the authenticated user.
    Supports filtering by tool_type and pagination.
    """
    query = db.query(ComparisonRecord).filter(ComparisonRecord.user_id == current_user.id)
    if tool_type:
        query = query.filter(ComparisonRecord.tool_type == tool_type)

    records = query.order_by(ComparisonRecord.created_at.desc()).offset(offset).limit(limit).all()
    return [HistoryItemResponse.model_validate(r) for r in records]


@router.get("/{record_id}", response_model=HistoryDetailResponse)
def get_history_detail(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves full details of a single record, verifying user ownership."""
    record = db.query(ComparisonRecord).filter(
        ComparisonRecord.id == record_id,
        ComparisonRecord.user_id == current_user.id
    ).first()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found or you do not have permission to view it."
        )

    return HistoryDetailResponse.model_validate(record)


@router.delete("/{record_id}")
def delete_history_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes an individual history record owned by the authenticated user."""
    record = db.query(ComparisonRecord).filter(
        ComparisonRecord.id == record_id,
        ComparisonRecord.user_id == current_user.id
    ).first()

    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found.")

    db.delete(record)
    db.commit()
    return {"message": "Record deleted successfully.", "deleted_id": record_id}


@router.delete("")
def clear_all_user_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clears all comparison records belonging to the authenticated user."""
    deleted_count = db.query(ComparisonRecord).filter(
        ComparisonRecord.user_id == current_user.id
    ).delete()
    db.commit()
    return {"message": f"Successfully cleared {deleted_count} history records."}
