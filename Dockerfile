# Gunakan base image Python
FROM python:3.9-slim

# --- Instal Node.js menggunakan PPA NodeSource ---
# 1. Update dan instal 'curl' untuk mengunduh skrip setup
RUN apt-get update && apt-get install -y curl

# 2. Jalankan skrip setup Node.js versi 18.x (LTS)
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash -

# 3. Muat ulang daftar paket dan instal Node.js
RUN apt-get update && apt-get install -y nodejs

# Instal tweet-harvest secara global
RUN npm install -g tweet-harvest@latest

# Set variabel environment
ENV PYTHONUNBUFFERED True

# Set direktori kerja
WORKDIR /app

# Salin dan instal dependensi Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin sisa file proyek
COPY . .

# Perintah untuk menjalankan aplikasi
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--timeout", "120", "app:app"]