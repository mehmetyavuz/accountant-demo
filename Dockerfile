FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings \
    DB_PATH=/data/demo.db

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Statik dosyalar imaj icinde toplanir; calisma aninda diske yazma gerekmez.
RUN DJANGO_DEBUG=True python manage.py collectstatic --noinput --clear

EXPOSE 8000
CMD ["./entrypoint.sh"]
