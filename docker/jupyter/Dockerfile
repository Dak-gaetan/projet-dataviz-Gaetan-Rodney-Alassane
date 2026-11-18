FROM python:3.12-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

ENV PYTHONUNBUFFERED=1
WORKDIR /home/jovyan/work
EXPOSE 8888 4040
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--no-browser", "--allow-root"]
