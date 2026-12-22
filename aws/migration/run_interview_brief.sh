#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
# Only include source files, even with Docker's legacy builder.
context=$(mktemp -d)
clue= interview= redis= network=
cleanup() {
    set +e
    for id in "$clue" "$interview" "$redis"; do
        [[ -n "$id" ]] || continue
        if [[ $1 != 0 ]]; then docker logs --tail 30 "$id" >&2; fi
        docker rm -fv "$id" >&2
    done
    if [[ -n ${network:-} ]]; then docker network rm "$network" >&2; fi
    rm -r "$context"
}
trap 'cleanup $?' EXIT
mkdir -p "$context/agents/cluemeister"
cp agents/base_agent.py "$context/agents/"
cp agents/cluemeister/{requirements.txt,*.py} "$context/agents/cluemeister/"
docker build -f agents/cluemeister/Dockerfile -t intellisar-migration:cluemeister "$context" >&2

network=$(docker network create --internal "brief-$(basename "$context")")
redis=$(docker run -d --network "$network" --network-alias redis redis:7-alpine)
for i in {1..30}; do
    if docker exec "$redis" redis-cli ping | grep -q PONG; then break; fi
    sleep 1
done
docker exec "$redis" redis-cli ping | grep -q PONG

common=(--network "$network" -e REDIS_URL=redis://redis:6379 -e GOOGLE_API_KEY=)
interview=$(docker run -d "${common[@]}" -e INTERVIEW_PG_MODE=off intellisar-migration:interview)
clue=$(docker run -d "${common[@]}" -e EXPORT_VISUALIZATIONS=false \
    -e CLUEMEISTER_PROCESS_STREAM_UPDATES=false intellisar-migration:cluemeister)
docker run --rm -i "${common[@]}" intellisar-migration:interview python -u - \
    < aws/migration/smoke_interview_brief.py
