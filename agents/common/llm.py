"""One place to call the language model (hosted API or local). Return text; log token use. Keep keys in .env."""

def complete(system: str, messages: list[dict], tools: list | None = None) -> dict:
    raise NotImplementedError
