FROM node:20-bookworm-slim

WORKDIR /app

# Enable pnpm via corepack
RUN corepack enable

# Copy workspace manifests, including the lockfile, before install.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml turbo.json /app/
COPY apps/web/package.json /app/apps/web/package.json

RUN pnpm install --frozen-lockfile

COPY apps/web /app/apps/web

WORKDIR /app/apps/web

# NEXT_PUBLIC_* must be present at build time (inlined into the client bundle).
# API_INTERNAL_BASE_URL must also be present at build time: next.config.mjs
# evaluates rewrites() during `next build` and stores the destination in
# `.next/routes-manifest.json`. Runtime Compose env cannot retarget `next start`.
ARG NEXT_PUBLIC_API_BASE_URL=/backend
ARG NEXT_PUBLIC_API_AUTH_MODE=bearer
ARG API_INTERNAL_BASE_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
ENV NEXT_PUBLIC_API_AUTH_MODE=$NEXT_PUBLIC_API_AUTH_MODE
ENV API_INTERNAL_BASE_URL=$API_INTERNAL_BASE_URL

RUN pnpm exec next build

EXPOSE 3000

CMD ["pnpm", "exec", "next", "start", "-H", "0.0.0.0", "-p", "3000"]
