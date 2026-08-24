FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

# Smithery sets PORT and expects the container to serve streamable-HTTP MCP
# on 0.0.0.0:$PORT. server.py auto-detects this via the PORT env var.
ENV PORT=8081
EXPOSE 8081

CMD ["python", "server.py"]