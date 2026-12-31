from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.plan import RepairPlanCreate, RepairPlanResponse, RepairPlanUpdate
from perbaikan_iot.services.plan_service import PlanService

router = APIRouter(prefix="/plans", tags=["Daily Repair Plans"])


@router.get("", response_model=list[RepairPlanResponse])
def list_plan_items(
    plan_date: date | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RepairPlanResponse]:
    return PlanService(db).list_plans(plan_date=plan_date, status_filter=status_filter)


@router.post("", response_model=RepairPlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan_item(
    payload: RepairPlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairPlanResponse:
    return PlanService(db).create_plan_item(payload, current_user)


@router.patch("/{plan_id}", response_model=RepairPlanResponse)
def update_plan_item(
    plan_id: int,
    payload: RepairPlanUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RepairPlanResponse:
    return PlanService(db).update_plan_item(plan_id, payload, current_user)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan_item(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    PlanService(db).delete_plan_item(plan_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
