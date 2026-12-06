FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend /app/backend
COPY frontend /app/frontend
COPY seed_demo.py /app/seed_demo.py
RUN useradd --create-home --uid 10001 hela && mkdir -p /data && chown hela:hela /data
USER hela
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
