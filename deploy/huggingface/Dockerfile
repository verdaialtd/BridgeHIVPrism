FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH PRISM_DATA=/home/user/data PRISM_SEED_DEMO_USERS=0 PRISM_ALLOW_REGISTRATION=0 PRISM_AUTOSEED=1
WORKDIR /home/user
RUN git clone --depth 1 https://github.com/verdaialtd/BridgeHIVPrism.git app
WORKDIR /home/user/app
RUN pip install --no-cache-dir -r requirements.txt
WORKDIR /home/user/app/backend
EXPOSE 7860
CMD ["gunicorn", "-w", "1", "-b", "0.0.0.0:7860", "--timeout", "300", "wsgi:app"]
