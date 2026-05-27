# Используем минималистичный стабильный образ Python
FROM python:3.11-slim

# Указываем рабочую папку в контейнере
WORKDIR /app

# Отключаем буферизацию логов, чтобы принты (print) сразу выводились в консоль Docker
ENV PYTHONUNBUFFERED=1

# Копируем файл зависимостей и ставим библиотеку
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем все файлы проекта (наш код и тесты)
COPY . .
