# TOUR FIRE — production image (ไม่มี dependency ภายนอก ใช้ Python มาตรฐานล้วน)
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 TF_DATA_DIR=/data PORT=8000 REFRESH_INTERVAL=600
WORKDIR /app
COPY pipeline.py server.py store.py build.py tourfire.py sources.json ./
COPY tools ./tools
COPY sources ./sources
COPY src ./src
RUN python build.py && mkdir -p /data && useradd -r -u 10001 app && chown -R app /data /app
USER app
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=240s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=4).status==200 else 1)"
CMD ["python", "server.py"]
