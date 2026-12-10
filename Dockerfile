FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PRISM_DATA=/data PRISM_HOST=0.0.0.0 PRISM_PORT=8080
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY docs ./docs
VOLUME /data
EXPOSE 8080
WORKDIR /app/backend
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/api/health')"
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8080", "--timeout", "300", "wsgi:app"]
