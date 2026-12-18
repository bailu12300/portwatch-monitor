FROM python:3.11-slim-bookworm

WORKDIR /app

COPY app/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app/app.py ./app.py
COPY app/static ./static

ENV PORT=8445
EXPOSE 8445

CMD ["sh", "-c", "gunicorn app:app -w 1 -k gthread --threads 8 -b 0.0.0.0:${PORT} --timeout 120 --access-logfile -"]
