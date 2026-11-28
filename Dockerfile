# CI image: Python 3.13 venv with the pinned requirements, a fixed font for
# engraved text, and (default target) kicad-cli for PCB exports.
#
#   docker build -t cad .                  # with KiCad (kicad-cli)
#   docker build -t cad:slim --target cad .  # without KiCad, much smaller
#
# The repo itself is not baked in: mount it at /work (PYTHONPATH makes
# cadlib importable without installing it, so nothing is written into the
# checkout as root).
#
#   docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" cad python projects/<name>/<name>.py

ARG PYTHON_VERSION=3.13.12
ARG KICAD_TAG=10.0.7
ARG UV_VERSION=0.13.6

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

# --- Slim image: build123d stack only -------------------------------------
FROM python:${PYTHON_VERSION}-slim-trixie AS cad

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-core fontconfig libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /usr/local/bin/uv
ENV VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

COPY requirements.txt /tmp/requirements.txt
# The lock file installs the repo itself with "-e ."; that happens at run time.
RUN uv venv --python "$(command -v python3)" "$VIRTUAL_ENV" \
    && grep -v '^-e ' /tmp/requirements.txt > /tmp/requirements.deps.txt \
    && uv pip install --no-cache -r /tmp/requirements.deps.txt \
    && python -c "import build123d, bd_warehouse; print('build123d', build123d.__version__)"

ENV PYTHONPATH=/work \
    HOME=/tmp
WORKDIR /work

# --- Default image: plus kicad-cli ----------------------------------------
# KiCad's image ships its own system Python for pcbnew; build123d needs 3.13,
# so uv installs a standalone 3.13 next to it. Use KICAD_TAG=<ver>-full to
# include KiCad's 3D model libraries (needed for board STEP with components).
FROM kicad/kicad:${KICAD_TAG} AS kicad

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-core fontconfig \
    && rm -rf /var/lib/apt/lists/*

ARG PYTHON_VERSION
COPY --from=uv /uv /usr/local/bin/uv
ENV VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_INSTALL_DIR=/opt/python

COPY requirements.txt /tmp/requirements.txt
RUN uv python install "$PYTHON_VERSION" \
    && uv venv --python "$PYTHON_VERSION" "$VIRTUAL_ENV" \
    && grep -v '^-e ' /tmp/requirements.txt > /tmp/requirements.deps.txt \
    && uv pip install --no-cache -r /tmp/requirements.deps.txt \
    && python -c "import build123d, bd_warehouse; print('build123d', build123d.__version__)" \
    && kicad-cli version

ENV PYTHONPATH=/work \
    HOME=/tmp
WORKDIR /work
