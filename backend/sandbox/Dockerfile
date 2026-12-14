# LogicQuest Python sandbox image.
#
# One short-lived container is started per "Run". The API server adds the
# runtime restrictions (no network, read-only FS, memory/CPU/PID limits,
# dropped capabilities, non-root user); see app/services/sandbox_runner.py.
#
# Build (from the backend/ folder):
#   docker build -t logicquest-python-sandbox:latest sandbox
#
# BASE_IMAGE can be overridden for offline/air-gapped builds.
ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}

COPY tracer.py /opt/logicquest/tracer.py

# Run as "nobody". The runner also passes --user 65534:65534.
USER 65534:65534
WORKDIR /tmp

# -I isolated mode, -S no site-packages, -B no .pyc writes
ENTRYPOINT ["python", "-I", "-S", "-B", "/opt/logicquest/tracer.py"]
