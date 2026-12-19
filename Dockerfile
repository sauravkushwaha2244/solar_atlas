FROM python:3.12-slim
WORKDIR /app
COPY solar-atlas/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home app
COPY solar-atlas/ .
USER app
ENV HOST=0.0.0.0 PORT=3000 PYTHONDONTWRITEBYTECODE=1
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health', timeout=4)"
CMD ["python", "server.py"]
