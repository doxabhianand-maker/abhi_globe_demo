# Simple "hello" microservice image (stdlib only, no dependencies).
FROM registry.access.redhat.com/ubi9/python-311

WORKDIR /app

COPY app.py .

EXPOSE 8080

CMD ["python", "app.py"]
