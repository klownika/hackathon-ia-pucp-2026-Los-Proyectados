FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/pulso
RUN useradd --uid 10001 --create-home pulso && install -d -o pulso -g pulso /var/lib/pulso
COPY requirements-platform.txt .
RUN pip install --no-cache-dir -r requirements-platform.txt

FROM runtime AS model
COPY app/ app/
RUN chown pulso:pulso app/cache \
    && pip install --no-cache-dir pandas==2.2.3 \
    && pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu 'torch==2.10.0+cpu'
USER pulso
EXPOSE 8002
CMD ["uvicorn", "app.modelo_api.main:app", "--host", "0.0.0.0", "--port", "8002"]

FROM runtime AS platform
COPY app/ app/
USER pulso
EXPOSE 3000
CMD ["uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "3000"]
