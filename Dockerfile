FROM python:3.12-slim
ENV PORT=8080 PYTHONUNBUFFERED=1
WORKDIR /app
COPY app/ app/
COPY blocks/ blocks/
COPY intent/ intent/
COPY docs/ docs/
EXPOSE 8080
CMD ["python", "-m", "app.server"]
