FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
RUN SECRET_KEY=dummy-key-for-build DATABASE_URL=postgres://dummy:dummy@dummy/dummy CSRF_ORIGIN=https://dummy.io python manage.py collectstatic --noinput
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "config.wsgi:application"]
