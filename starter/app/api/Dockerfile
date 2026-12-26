FROM python:latest
WORKDIR /srv
COPY . .
RUN pip install -r app/api/requirements.txt
ENV PAYMENT_WEBHOOK_SECRET=openfield-pay-2026
EXPOSE 8000
CMD uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
