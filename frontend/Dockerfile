# ── Stage 1: Build ─────────────────────────────────────────────────────────
# Build context must be project root so we can copy nginx/nginx.conf
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies first (layer-cached separately from source code)
COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ .

# Vite bakes env vars into the bundle at build time.
# Pass them as build args so the production image talks to nginx (port 80),
# not directly to the backend container which isn't publicly exposed.
ARG VITE_API_URL=/api/v1
ARG VITE_WS_URL=ws://localhost/ws
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_WS_URL=$VITE_WS_URL

RUN npm run build

# ── Stage 2: Serve ─────────────────────────────────────────────────────────
FROM nginx:1.27-alpine AS production

# Remove default config
RUN rm /etc/nginx/conf.d/default.conf

# Nginx config (proxies /api/ and /ws/ to backend, serves Vue SPA)
COPY nginx/nginx.conf /etc/nginx/conf.d/default.conf

# Built assets from stage 1
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
