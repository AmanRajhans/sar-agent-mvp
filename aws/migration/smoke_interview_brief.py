"""One fictional turn on an empty, isolated Redis instance."""
import json
import os
import time
import uuid

from shared import RedisBus, parse_message_from_stream, wrap_envelope

bus = RedisBus(os.environ["REDIS_URL"])
client = bus.client


def wait_for(description, check):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(0.2)
    raise TimeoutError(f"Missing {description}")


def publish(stream, payload):
    bus.publish(wrap_envelope(payload=payload, source_name="migration-verifier",
                              source_version="1.0", target_stream=stream))


def receive(stream, source, expected):
    def find():
        for _, raw in client.xrange(stream):
            msg = parse_message_from_stream({k.decode(): v.decode() for k, v in raw.items()})
            if (msg and msg.envelope.source_agent.name == source
                    and all(msg.payload.get(k) == v for k, v in expected.items())):
                return msg.payload
    return wait_for(f"{stream} matching {expected}", find)


def ready(stream):
    return client.exists(stream) and client.xinfo_groups(stream)


for channel in ("interview.in.raw", "interview.analysis.raw", "clue.query.raw"):
    wait_for(f"consumer on {channel}", lambda: ready(channel))

session = "fictional-" + uuid.uuid4().hex
ids = {"session_id": session, "turn_id": "turn-1", "task_id": uuid.uuid4().hex}
original = {**ids, "transcript_text": (
    "I definitely saw Alex near Pine Trail at 3pm. I clearly saw the red jacket and blue backpack."
)}
publish("interview.in.raw", original)
result = receive("interview.analysis.raw", "interview-agent", ids)
assert result["status"] == "success" and result["analysis"]["total_sections"] == 2

key = f"cluemeister:session:{session}:payloads"
entry = {"agent": "interview", "stream": "interview.analysis.raw", "data": result}
wait_for(key, lambda: any(json.loads(row) == entry for row in client.lrange(key, 0, -1)))

query = {"session_id": session, "request_id": uuid.uuid4().hex}
publish("clue.query.raw", query)
response = receive("cluemeister.analysis.raw", "cluemeister-agent",
                   {**query, "type": "on_demand_analysis"})
assert response["status"] == "complete" and response["brief"]["headline"]
assert "Alex" in response["brief"]["llm_summary"]
nodes = response.pop("clue_map")["nodes"]
sources = [src for node in nodes if node["label"] == "Alex" for src in node["sources"]
           if src["agent"] == "interview" and src["session_id"] == session
           and src["turn_id"] == ids["turn_id"]]
assert sources, "No Alex fact linked to this interview turn"
assert response["verification"] == {"status": "unavailable", "claims": [],
                                    "summary": {"reason": "Probability KG verification disabled"}}
assert not client.xlen("system.dead_letter")
print(json.dumps({
    "mode": "Fictional input, Interview heuristics, deterministic briefing. Unvalidated.",
    "interview.in.raw": original,
    "interview.analysis.raw": result,
    "buffer": {"key": key, "exact_payload_match": True, "turn_id": result["turn_id"]},
    "clue.query.raw": query,
    "cluemeister.analysis.raw (without clue_map)": response,
    "clue_map excerpt (Alex sources)": sources,
}, indent=2, ensure_ascii=False))
