
# --------------------------------------------------
# TaskFlow Development Container
# --------------------------------------------------

# 1. Python base image
FROM python:3.12-slim-bookworm

# 2. Install uv from its official image
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /usr/local/bin/

# 3. Prevent Python from creating .pyc files
#    and ensure logs appear immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 4. Configure uv 
ENV UV_LINK_MODE=copy \
    UV_CACHE_DIR=/home/vscode/.cache/uv

# 5. Install essential development utilities
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
    && rm -rf /var/lib/apt/lists/*

# 6. Create a non-root development user
ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=1000

RUN groupadd --gid ${USER_GID} ${USERNAME} \
    && useradd \
        --uid ${USER_UID} \
        --gid ${USER_GID} \
        --create-home \
        --shell /bin/bash \
        ${USERNAME} \
    && mkdir -p /workspaces/taskflow \
    && chown -R ${USERNAME}:${USERNAME} /workspaces

# 7. Set the working directory
WORKDIR /workspaces/taskflow

# 8. Switch to the non-root user
USER ${USERNAME}
