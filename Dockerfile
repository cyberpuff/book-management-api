FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py alembic.ini ./
COPY migrations ./migrations

RUN useradd --create-home appuser
USER appuser

# Update the database tables first, then start the API
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port 8000"]
