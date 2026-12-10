FROM python:3.12-slim

WORKDIR /tests

# Install curl for simple health checks if needed
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default command runs pytest and writes JUnit XML report to /reports/report.xml
CMD ["pytest", "-v", "--junitxml=/reports/report.xml", "test_app.py"]
