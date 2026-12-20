# Reproduces the CI environment locally.
#
#   docker build -t thucyd .
#   docker run --rm thucyd pytest
#
# The uv version matches UV_VERSION in .gitlab-ci.yml.

FROM ghcr.io/astral-sh/uv:0.11.32-python3.12-trixie-slim

ENV UV_PROJECT_ENVIRONMENT=/opt/venv-thucyd \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/opt/venv-thucyd/bin:$PATH"

WORKDIR /app

# Layer 1: dependencies only, rebuilt when uv.lock or pyproject.toml change.
COPY pyproject.toml uv.lock .python-version README.md LICENSE ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

# Layer 2: the project itself.
COPY src ./src
COPY tests ./tests
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked

CMD ["pytest"]
