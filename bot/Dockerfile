FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir '.[dev,eval]'
RUN useradd -m -u 1000 watcher && chown -R watcher:watcher /app
USER watcher
ENV PYTHONUNBUFFERED=1
EXPOSE 7860
CMD ["python", "-m", "bot.app"]
