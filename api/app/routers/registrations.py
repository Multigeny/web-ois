from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import SessionDep
from app.models import Event, Registration, User

router = APIRouter(prefix="/api/events/{event_id}/registrations", tags=["Записи"])


def active_registration(session, event_id, user_id):
    return session.scalar(select(Registration).where(
        Registration.event_id == event_id,
        Registration.user_id == user_id,
        Registration.status == "active",
    ))


@router.post("/{user_id}", status_code=201, summary="Записать студента")
def register(event_id: int, user_id: int, session: SessionDep):
    event = session.get(Event, event_id, with_for_update=True)
    if event is None or session.get(User, user_id) is None:
        raise HTTPException(404, "Мероприятие или студент не найдены")
    if event.status != "published" or event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Запись закрыта")
    if active_registration(session, event_id, user_id):
        raise HTTPException(409, "Студент уже записан")
    # После ожидания блокировки перечитываем счётчик в новом снимке READ COMMITTED.
    session.refresh(event, ["free_seats"])
    if event.free_seats <= 0:
        raise HTTPException(409, "Свободных мест нет")
    registration = Registration(event_id=event_id, user_id=user_id)
    session.add(registration)
    session.commit()
    return {"id": registration.id, "status": registration.status}


@router.delete("/{user_id}", status_code=204, summary="Отменить запись студента")
def cancel(event_id: int, user_id: int, session: SessionDep):
    event = session.get(Event, event_id, with_for_update=True)
    registration = active_registration(session, event_id, user_id)
    if registration is None:
        raise HTTPException(404, "Активной записи нет")
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Мероприятие уже началось")
    registration.status = "cancelled"
    session.commit()
