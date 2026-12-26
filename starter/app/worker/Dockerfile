FROM python:latest
WORKDIR /srv
COPY . .
RUN pip install -r app/api/requirements.txt
CMD python -m app.worker.worker
