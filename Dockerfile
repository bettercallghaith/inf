FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app/ ./app/

# Expose port 4999
EXPOSE 4999

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "4999"]
