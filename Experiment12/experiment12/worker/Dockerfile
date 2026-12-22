FROM python:3.12-slim
WORKDIR /pilot
COPY task.py firewall_rules.json ./
USER 65534
ENTRYPOINT ["python","-B","task.py"]
