FROM node:20-alpine
WORKDIR /app

ENV NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0

EXPOSE 3000
CMD ["sh", "-c", "if [ ! -d node_modules ]; then npm ci; fi && npm run dev"]
