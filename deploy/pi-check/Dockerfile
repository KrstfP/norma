FROM python:3.14-slim-trixie

RUN apt-get update && apt-get install -y --no-install-recommends rtl-sdr \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.5.5 pyrtlsdr==0.5.2

COPY check.py /app/check.py
ENTRYPOINT ["python", "-u", "/app/check.py"]
