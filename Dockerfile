# Development container: runs on the Mac (ARM64), without USB or Docker access.
# Versions come from the Stack table in
# _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md

# ---- Node.js (frontend build, Claude Code, BMAD) ----
FROM node:26-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS node

FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0

# ---- System packages (libatomic1 and libstdc++6 are needed by Node.js) ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git libatomic1 libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# ---- Claude Code ----
RUN npm install -g @anthropic-ai/claude-code@2.1.358

# ---- Chromium for the browser tests. Keep the version equal to @playwright/test in frontend/ ----
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
RUN npx --yes playwright@1.66.1 install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* /root/.npm

# ---- Python: NumPy for the core, and the check tools ----
RUN pip install --no-cache-dir \
    numpy==2.5.5 \
    pytest==9.2.0 ruff==0.17.8 import-linter==2.18 \
    uv==0.14.0

# BMAD is installed in the project, not in the image:
#   npx skills add bmad-code-org/BMAD-METHOD

# Fail the build if a tool does not start.
RUN node --version && npm --version && claude --version \
    && python -c "import numpy; print(numpy.__version__)" \
    && pytest --version && ruff --version && lint-imports --help > /dev/null \
    && uv --version

WORKDIR /workspace
ENV SHELL=/bin/bash

CMD ["bash"]
