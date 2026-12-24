from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: {"model": ErrorResponse, "description": "Клуб не найден"}},
    summary="Один клуб",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms():
    return list(storage.ROOMS.values())


INVALID = {422: {"model": ErrorResponse, "description": "Некорректные данные запроса"}}
MISSING = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
DUPLICATE = {409: {"model": ErrorResponse, "description": "Название занято"}}


def check_name(name: str, exclude: int | None = None):
    for club in storage.CLUBS.values():
        if club["id"] != exclude and club["name"].casefold() == name.casefold():
            raise HTTPException(409, "Клуб с таким названием уже есть")


@router.post("/clubs", response_model=Club, status_code=201, summary="Создать клуб",
             responses={**INVALID, **DUPLICATE})
def create_club(payload: ClubCreate):
    """Название должно быть уникальным без учёта регистра и крайних пробелов."""
    check_name(payload.name)
    club = {"id": storage.next_club_id(), "name": payload.name}
    storage.CLUBS[club["id"]] = club
    return club


@router.patch("/clubs/{club_id}", response_model=Club, summary="Переименовать клуб",
              responses={**INVALID, **MISSING, **DUPLICATE})
def rename_club(club_id: int, payload: ClubCreate):
    """Меняет название клуба с сохранением номера и всех мероприятий."""
    club = get_club(club_id)
    check_name(payload.name, club_id)
    club["name"] = payload.name
    return club


@router.delete("/clubs/{club_id}", status_code=204, summary="Удалить клуб",
               responses={**INVALID, **MISSING, 409: {"model": ErrorResponse,
                          "description": "У клуба есть мероприятия"}})
def delete_club(club_id: int):
    """Удаляет клуб, только если с ним не связано ни одного мероприятия."""
    get_club(club_id)
    count = sum(event["club_id"] == club_id for event in storage.EVENTS.values())
    if count:
        raise HTTPException(409, f"Нельзя удалить клуб. Связанных мероприятий: {count}")
    del storage.CLUBS[club_id]
