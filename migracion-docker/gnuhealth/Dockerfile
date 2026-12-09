FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libxml2-dev \
    libxslt1-dev \
    libjpeg-dev \
    zlib1g-dev \
    libffi-dev \
    libfreetype6-dev \
    libmagic1 \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r /app/requirements.txt \
    && pip check

COPY sao /app/sao

RUN groupadd --gid 10001 gnuhealth \
    && useradd --uid 10001 --gid 10001 --create-home gnuhealth \
    && mkdir -p /app/attach /app/config \
    && chown -R gnuhealth:gnuhealth /app

USER gnuhealth

EXPOSE 8000

CMD ["trytond", "-c", "/app/config/trytond.conf"]
