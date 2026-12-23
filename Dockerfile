FROM python:3.13-slim
WORKDIR /project
RUN pip install --no-cache-dir prometheus_client==0.27.0
COPY app/ app/
CMD ["python", "app/server.py"]
