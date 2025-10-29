FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    pandoc \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy application code first
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r webapp/requirements.txt

# Create necessary directories
RUN mkdir -p uploads output webapp/backend/uploads webapp/backend/output

# Expose port (Render will override with $PORT)
EXPOSE 8080

# Start the web application using uvicorn
CMD uvicorn webapp.backend.main:app --host 0.0.0.0 --port ${PORT:-8080}
