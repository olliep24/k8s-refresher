FROM python:3.15-rc-trixie

WORKDIR /app

RUN pip install --no-cache-dir redis

COPY worker.py .

CMD ["python", "worker.py"]
