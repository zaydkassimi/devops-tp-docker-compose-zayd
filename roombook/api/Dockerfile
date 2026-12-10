FROM python:3.12-slim
LABEL org.opencontainers.image.authors="Zayd Kassimi"
LABEL org.opencontainers.image.version="1.0"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home appuser
USER appuser
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
