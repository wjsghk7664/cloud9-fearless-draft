FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY fearless_draft ./fearless_draft

RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

ENV HOST=0.0.0.0
ENV PORT=8787
EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8787\")}/api/health')"

CMD ["python", "-m", "fearless_draft.server"]
