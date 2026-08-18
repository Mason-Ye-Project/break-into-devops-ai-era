FROM python:3.12.11-slim@sha256:47ae396f09c1303b8653019811a8498470603d7ffefc29cb07c88f1f8cb3d19f

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY northstar_lab /app/northstar_lab

USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["python", "-m", "northstar_lab"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8080"]
