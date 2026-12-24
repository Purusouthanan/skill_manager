# Stage 1: Build the React + Vite production bundle
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package manifests first for better Docker layer caching
COPY package*.json ./
RUN npm install

# Copy frontend source files and build static assets
COPY . .
RUN npm run build

# Stage 2: Serve static bundle with Nginx
FROM nginx:1.27-alpine

# Configure SPA routing and /api proxy to the backend service
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built static files from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
