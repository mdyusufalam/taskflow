
from fastapi import APIRouter, HTTPException, status

from taskflow.modules.identity.dependencies import UserServiceDependency
from taskflow.modules.identity.schemas import (
    UserRegisterRequest,
    UserResponse,
)
from taskflow.modules.identity.service import EmailAlreadyRegisteredError

router = APIRouter(
    prefix="/identity",
    tags=["Identity"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register_user(
    request: UserRegisterRequest,
    user_service: UserServiceDependency,
) -> UserResponse:
    """Register a new user account."""

    try:
        user = await user_service.register_user(
            email=request.email,
            password=request.password,
            display_name=request.display_name,
        )
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return UserResponse.model_validate(user)
