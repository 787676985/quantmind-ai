FROM nginx:alpine
COPY default.conf /etc/nginx/conf.d/default.conf

# 创建非 root 用户
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
USER appuser

EXPOSE 80
