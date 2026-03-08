FROM python:3.15-rc-trixie

WORKDIR /app

RUN pip install --no-cache-dir redis kubernetes

COPY orchestrator.py .
COPY data.csv .

CMD ["python", "orchestrator.py"]
