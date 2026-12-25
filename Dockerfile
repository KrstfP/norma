FROM python:3.12-slim

# ---- Base système ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ca-certificates gnupg build-essential \
    libusb-1.0-0 udev \
    librtlsdr0 rtl-sdr sox \
    && rm -rf /var/lib/apt/lists/*

# ---- Node.js (requis pour Claude Code et BMAD) ----
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs

# ---- Claude Code ----
RUN npm install -g @anthropic-ai/claude-code

# ---- Docker CLI (mode DooD : socket partagé) ----
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker

# ---- Python : deps communes SDR/RF (à ajuster) ----
RUN pip install --no-cache-dir \
    numpy scipy matplotlib \
    pyusb uv

# ---- BMAD ----
# BMAD s'installe DANS un projet (pas en global) :
# on prépare juste l'environnement, l'install se fait via:
#   npx skills add bmad-code-org/BMAD-METHOD
# depuis le répertoire de travail.

WORKDIR /workspace
ENV SHELL=/bin/bash

# Entrée interactive pour utiliser claude
CMD ["bash"]