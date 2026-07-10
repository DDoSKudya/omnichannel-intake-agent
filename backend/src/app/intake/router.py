from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.intake.repository import (
    delete_intake_request,
    get_intake_request,
    get_intake_request_detail,
    list_intake_request_items,
    update_intake_request_status,
)
from app.intake.schemas import (
    Channel,
    IntakeRequestDetail,
    IntakeRequestListItem,
    IntakeRequestStatusPatch,
)

router = APIRouter(tags=["intake"])


@router.get("/requests", response_model=list[IntakeRequestListItem])
def list_requests(
    channel: Channel | None = None,
    needs_human: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[IntakeRequestListItem]:
    return list_intake_request_items(
        channel=channel,
        needs_human=needs_human,
        limit=limit,
        offset=offset,
    )


@router.get("/requests/{request_id}", response_model=IntakeRequestDetail)
def get_request(request_id: UUID) -> IntakeRequestDetail:
    if (detail := get_intake_request_detail(request_id)) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="request not found")
    return detail


@router.patch("/requests/{request_id}", response_model=IntakeRequestDetail)
def patch_request_status(request_id: UUID, body: IntakeRequestStatusPatch) -> IntakeRequestDetail:
    row = update_intake_request_status(request_id, body.status)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="request not found")
    detail = get_intake_request_detail(request_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="request not found")
    return detail


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_request(request_id: UUID) -> None:
    row = get_intake_request(request_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="request not found")
    if row.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="only completed requests can be deleted",
        )
    delete_intake_request(request_id)
