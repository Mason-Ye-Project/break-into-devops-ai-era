FROM python:latest
ADD https://example.invalid/bootstrap.sh /tmp/bootstrap.sh
RUN curl -fsSL https://example.invalid/install.sh | sh
USER root
CMD ["python", "-m", "northstar_lab"]
