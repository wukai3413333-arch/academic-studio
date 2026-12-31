FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY templates templates
ENV DATABASE_PATH=/data/studio.sqlite3
RUN mkdir -p /data
EXPOSE 8000
CMD ["waitress-serve","--listen=0.0.0.0:8000","app:app"]
