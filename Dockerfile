FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 --create-home app
COPY manage.py ./
COPY django_docker_sample ./django_docker_sample
COPY challenge ./challenge
COPY scripts/render_start.sh scripts/render_bootstrap.py ./scripts/
RUN DJANGO_TEST=1 DB_ENGINE=sqlite python manage.py collectstatic --noinput && chmod -R a+rX /app/staticfiles && mkdir -p /private-media && chown -R app:app /private-media
USER app
EXPOSE 8000
CMD ["gunicorn","django_docker_sample.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--timeout","45","--access-logfile","-","--error-logfile","-"]
