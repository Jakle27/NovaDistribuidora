FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY scripts ./scripts
COPY evaluacion ./evaluacion
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
