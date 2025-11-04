## Deployment Guide

This guide describes how to deploy the chatbot using Podman Compose with separate app and worker images.

### 1) Prepare .env
Create a `.env` file next to `compose.yaml` on the server:

```
APP_PORT=8080
AUTO_INGEST=1
UPLOADS_DIR=/data/uploads
CORS_ORIGINS=*

# LiteMAAS (do not commit keys)
LITEMAAS_BASE_URL=https://litellm-litemaas.apps.prod.rhoai.rh-aiservices-bu.com
LITEMAAS_API_KEY=REDACTED
LITEMAAS_MODEL=Llama-4-Scout-17B-16E-W4A16
LITEMAAS_USE_CHAT=1

TEAM_HOST=demo.192.168.1.117.sslip.io

QDRANT_HOST=qdrant
QDRANT_PORT=6333

WORKER_POLL_INTERVAL=1.0
WORKER_MAX_CONCURRENCY=1
```

### 2) Compose file
Use the following `compose.yaml` (or adapt your current one):

```yaml
version: "3.9"

services:
  qdrant:
    image: registry.192.168.1.117.sslip.io/demo/qdrant:v1.9.1
    restart: unless-stopped
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

  app:
    image: registry.192.168.1.117.sslip.io/demo/mentor-bot-app:latest
    restart: unless-stopped
    environment:
      - QDRANT_HOST=${QDRANT_HOST}
      - QDRANT_PORT=${QDRANT_PORT}
      - AUTO_INGEST=${AUTO_INGEST}
      - LITEMAAS_BASE_URL=${LITEMAAS_BASE_URL}
      - LITEMAAS_API_KEY=${LITEMAAS_API_KEY}
      - LITEMAAS_MODEL=${LITEMAAS_MODEL}
      - LITEMAAS_USE_CHAT=${LITEMAAS_USE_CHAT}
      - UPLOADS_DIR=${UPLOADS_DIR}
      - CORS_ORIGINS=${CORS_ORIGINS}
    depends_on:
      - qdrant
    ports:
      - "18089:8080"
    volumes:
      - uploads:/data/uploads
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.mentor.rule=Host(`${TEAM_HOST}`)"
      - "traefik.http.routers.mentor.entrypoints=web"
      - "traefik.http.services.mentor.loadbalancer.server.port=8080"
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  worker:
    image: registry.192.168.1.117.sslip.io/demo/mentor-bot-worker:latest
    command: python -m app.worker
    restart: unless-stopped
    environment:
      - QDRANT_HOST=${QDRANT_HOST}
      - QDRANT_PORT=${QDRANT_PORT}
      - UPLOADS_DIR=${UPLOADS_DIR}
      - WORKER_POLL_INTERVAL=${WORKER_POLL_INTERVAL}
      - WORKER_MAX_CONCURRENCY=${WORKER_MAX_CONCURRENCY}
    depends_on:
      - qdrant
    volumes:
      - uploads:/data/uploads

volumes:
  qdrant_data:
  uploads:
```

### 3) Pull and start
```
podman-compose pull
podman-compose up -d
podman-compose ps
```

### 4) Validate
- Health:
```
curl -sf http://localhost:18089/health
```
- App in browser: `http://demo.192.168.1.117.sslip.io`
- Worker logs:
```
podman-compose logs -f worker
```

### 5) Common operations
- Clear a namespace (from the app container or via routed hostname):
```
curl -X POST http://localhost:18089/api/clear-namespace
```
- Upload files via UI (right panel → Upload) and monitor job status in the debug panel.

### 6) Images and registry
- App: `registry.192.168.1.117.sslip.io/demo/mentor-bot-app:latest`
- Worker: `registry.192.168.1.117.sslip.io/demo/mentor-bot-worker:latest`
- Qdrant: `registry.192.168.1.117.sslip.io/demo/qdrant:v1.9.1`

### 7) Notes
- CPU-only; threads limited with env vars in images
- The worker image uses headless OpenCV and purges build tools to reduce size
- Uploaded originals are deleted after ingestion; vectors persist in Qdrant
