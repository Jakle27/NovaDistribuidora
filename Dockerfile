FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app ./app
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]
