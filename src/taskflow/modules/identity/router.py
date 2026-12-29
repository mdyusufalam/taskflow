from fastapi import APIRouter, HTTPException, status

from taskflow.modules.identity.dependencies import UserServiceDependency
from taskflow.modules.identity.exceptions import InvalidCredentialsError
from taskflow.modules.identity.schemas import (
    LoginResponse,
    UserLoginRequest,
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


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in an existing user",
)
async def login_user(
    request: UserLoginRequest,
    user_service: UserServiceDependency,
) -> LoginResponse:
    """Verify credentials and return an access token."""

    try:
        result = await user_service.login_user(
            email=request.email,
            password=request.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return LoginResponse(
        access_token=result.access_token,
        token_type=result.token_type,
        expires_in=result.expires_in,
        user=UserResponse.model_validate(result.user),
    )
