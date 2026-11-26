FROM python:3.12-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Le bundle S3A est volumineux. Le vérifier avant de démarrer les notebooks.
RUN set -eu; \
    sdk=aws-java-sdk-bundle-1.12.262.jar; \
    jars="$(python -c 'from pathlib import Path; import pyspark; print(Path(pyspark.__file__).with_name("jars"))')"; \
    curl --fail --silent --show-error --location --retry 4 --retry-all-errors --connect-timeout 20 --max-time 300 \
        "https://repo.maven.apache.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.262/$sdk" \
        --output "$jars/$sdk"; \
    printf '%s  %s\n' '873fe7cf495126619997bec21c44de5d992544aea7e632fdc77adb1a0915bae5' "$jars/$sdk" | sha256sum -c -

ENV PYTHONUNBUFFERED=1
WORKDIR /home/jovyan/work
EXPOSE 8888 4040
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--no-browser", "--allow-root"]
