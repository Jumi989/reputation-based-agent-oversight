FROM python:3.12-slim

WORKDIR /app

COPY agent.py .
COPY firewall_rules.json .

USER 10001:10001

CMD ["python", "-B", "agent.py"]