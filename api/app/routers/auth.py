from datetime import datetime, timedelta, timezone
from math import ceil

from fastapi import APIRouter, status, HTTPException, Response, Request
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError

from app.auth import CurrentUser
from app.schemas import ErrorResponse, UserRead, RegisterRequest, LoginRequest, PasswordChange
from app.db import SessionDep, violated_constraint
from app.models import User, AuthSession, LoginFailure
from app.security import (
    hash_password,
    verify_password,
    new_session_token,
    token_digest,
    SESSION_TTL, SESSION_COOKIE, COOKIE_SECURE
)

router = APIRouter(prefix="/api/auth", tags=["Вход"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}

@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email уже зарегистрирован"}},
    summary="Регистрация студента",
)
def register(payload: RegisterRequest, session: SessionDep):
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "users_email_key":
            raise HTTPException(status.HTTP_409_CONFLICT, "Этот email уже зарегистрирован") from exc
        raise
    return user

@router.post(
    "/login",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Неверный логин или пароль"},
        429: {"model": ErrorResponse, "description": "Слишком много попыток"},
    },
    summary="Вход",
)
def login(payload: LoginRequest, response: Response, session: SessionDep):
    email = payload.email.strip().lower()
    # Попытки одного адреса обрабатываем по очереди, даже в разных процессах.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtext(email))))
    now = datetime.now(timezone.utc)
    window = timedelta(minutes=15)
    failures = session.scalars(
        select(LoginFailure.created_at)
        .where(LoginFailure.email == email, LoginFailure.created_at > now - window)
        .order_by(LoginFailure.created_at.desc()).limit(5)
    ).all()
    if len(failures) == 5:
        seconds = max(1, ceil((failures[-1] + window - now).total_seconds()))
        raise HTTPException(429, f"Слишком много попыток, попробуйте через {ceil(seconds / 60)} минут",
                            headers={"Retry-After": str(seconds)})

    user = session.scalar(select(User).where(func.lower(User.email) == email).with_for_update())
    if not verify_password(user.password_hash if user else None, payload.password) or not user.is_active:
        session.add(LoginFailure(email=email))
        session.commit()
        raise HTTPException(401, "Неверный email или пароль")

    token = new_session_token()
    session.add(
        AuthSession(
            token_hash=token_digest(token),
            user=user,
            expires_at=datetime.now(timezone.utc) + SESSION_TTL,
        )
    )
    session.commit()

    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax"
    )

    return user

@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=UNAUTHORIZED,
    summary="Выход"
)
def logout(request: Request, response: Response, user: CurrentUser, session: SessionDep):
    token = request.cookies.get(SESSION_COOKIE, "")
    session.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    session.commit()
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=COOKIE_SECURE, samesite="lax")

@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED, summary="Кто я")
def me(user: CurrentUser):
    return user


@router.post("/password", status_code=204, summary="Сменить пароль", responses={
    **UNAUTHORIZED, 400: {"model": ErrorResponse, "description": "Неверный старый пароль"},
})
def change_password(payload: PasswordChange, request: Request, user: CurrentUser, session: SessionDep):
    session.refresh(user, with_for_update=True)
    if not verify_password(user.password_hash, payload.old_password):
        raise HTTPException(400, "Неверный старый пароль")
    user.password_hash = hash_password(payload.new_password)
    current = token_digest(request.cookies[SESSION_COOKIE])
    session.execute(delete(AuthSession).where(
        AuthSession.user_id == user.id, AuthSession.token_hash != current,
    ))
    session.commit()
