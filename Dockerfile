FROM python:3.11-slim

WORKDIR /app

# System dependencies for OpenCV & Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-seed MITAOE Alandi campus reports and sample images
RUN python seed_data.py

ENV PORT=7860
EXPOSE 7860

CMD ["python", "app.py"]
