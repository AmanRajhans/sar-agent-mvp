FROM python:3.10-slim

WORKDIR /workspace

RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

ARG SHARED_REF=bfdf517ae193c461465c36de86ed67fc2cae36fa
RUN pip install --no-cache-dir git+https://github.com/RandomCyberCoder/Agentic-MVP-Shared.git@${SHARED_REF}

COPY agents/cluemeister/requirements.txt ./agents/cluemeister/requirements.txt
RUN pip install --no-cache-dir -r ./agents/cluemeister/requirements.txt

COPY agents/cluemeister/*.py ./agents/cluemeister/
COPY agents/base_agent.py ./agents/base_agent.py

ENV CLUEMEISTER_DISABLE_PROBABILITY_KG=true
ENV PYTHONPATH=/workspace
ENV REDIS_URL=redis://redis:6379

WORKDIR /workspace/agents/cluemeister

CMD ["python", "main.py"]
