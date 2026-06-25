# FieldMind frontend — build the SPA, serve it with nginx (which also proxies /api).
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
# Relative API base so nginx proxies /api -> the api service.
ENV VITE_API_BASE=""
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
