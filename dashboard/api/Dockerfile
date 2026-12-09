FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd -m -u 1000 app && mkdir /data && chown app /data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api ./api
COPY pipeline/__init__.py pipeline/load.py ./pipeline/
COPY artifacts ./artifacts
USER app
EXPOSE 7860
CMD ["uvicorn", "api.app.main:app", "--host", "0.0.0.0", "--port", "7860"]
