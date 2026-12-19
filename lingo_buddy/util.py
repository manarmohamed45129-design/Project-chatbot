"""
CONCEPT: message content isn't always a plain string.

"Thinking" models (e.g. Gemini) can return `AIMessage.content` as a LIST of
blocks: [{"type": "text", "text": "..."}, {"type": "thought_signature", ...}].
Leave the full message in state (the model needs those blocks next turn), but
when SHOWING a reply to a human, extract only the text parts.
"""


def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)
