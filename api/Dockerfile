FROM python:3.12-slim
WORKDIR /app
COPY sdk /app/sdk
COPY api/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && pip install -e /app/sdk
COPY api/main.py /app/main.py
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
