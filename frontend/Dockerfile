FROM node:22-alpine
WORKDIR /app

ENV NODE_ENV=development \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    CHOKIDAR_USEPOLLING=1

EXPOSE 3000

# Install deps if next binary is missing (handles empty dir on first run)
CMD ["sh", "-lc", "\
  if [ -f package-lock.json ]; then \
    [ -x node_modules/.bin/next ] || npm ci; \
  else \
    echo 'No package-lock.json found -> using npm install'; \
    [ -x node_modules/.bin/next ] || npm install; \
  fi; \
  exec npm run dev"]
