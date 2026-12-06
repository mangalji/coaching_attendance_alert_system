FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Always collect static files against production settings here, independent of
# whatever .env is mounted at runtime - this is what generates WhiteNoise's manifest,
# and it must match the storage backend the running container will actually use.
RUN DJANGO_SECRET_KEY=build DJANGO_SETTINGS_MODULE=config.settings.production python manage.py collectstatic --noinput
RUN chmod +x docker-entrypoint.sh
# The web service's command. The alerts worker (docker-compose.yml) overrides this
# with its own `command:` and never runs this entrypoint.
CMD ["./docker-entrypoint.sh"]
