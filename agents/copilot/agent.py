"""Conversation loop for the copilot: build messages, call the LLM, run requested tools, stop with a final answer.
Save every turn to nbfc.interactions or nbfc.copilot_sessions."""

def run(session_id: str, user_message: str) -> str:
    raise NotImplementedError
