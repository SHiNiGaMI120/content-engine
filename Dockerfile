FROM python:3.11-slim
RUN apt-get update && apt-get install -y ffmpeg fonts-noto-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
ENV ENGINE_DATA=/data
CMD ["python","bot.py"]
