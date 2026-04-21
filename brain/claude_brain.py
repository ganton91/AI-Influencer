import random
import anthropic
from character.identity import SYSTEM_PROMPT, POST_TYPES, POST_TYPE_WEIGHTS, THEMES


AI_DETECTION_PHRASES = [
    "are you ai", "are you a bot", "are you real", "are you human",
    "is this ai", "is this a bot", "ai?", "bot?", "robot?",
    "you're a bot", "you're an ai", "this is ai", "chatgpt",
]


class ArisBrain:
    def __init__(self, memory=None):
        self.client = anthropic.Anthropic()
        self.memory = memory

    def _recent_posts_context(self) -> str:
        if not self.memory:
            return ""
        recent = self.memory.get_recent_posts(5)
        if not recent:
            return ""
        posts_text = "\n".join(f'- "{p["content"]}"' for p in recent)
        return f"\nYour recent posts (avoid repeating these ideas):\n{posts_text}\n"

    def generate_post(self) -> dict:
        post_type = random.choices(POST_TYPES, weights=POST_TYPE_WEIGHTS)[0]
        theme = random.choice(THEMES)
        context = self._recent_posts_context()

        prompt = f"""{context}
Write a single post as Aris.
Type: {post_type}
Theme: {theme}

Rules:
- Maximum 280 characters
- Stay completely in character
- No hashtags, no emojis unless deeply ironic
- Lowercase preferred
- Do not explain the post — just write it
- Output only the post text, nothing else"""

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=150,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        content = response.content[0].text.strip().strip('"')
        return {"content": content, "type": post_type, "theme": theme}

    def generate_reply(self, mention_text: str, author: str) -> str | None:
        context = self._recent_posts_context()

        is_asking_if_ai = any(phrase in mention_text.lower() for phrase in AI_DETECTION_PHRASES)

        if is_asking_if_ai:
            prompt = f"""Someone named @{author} asked: "{mention_text}"

They want to know if you are an AI. Answer honestly, in character.
Be brief. Don't be defensive or dramatic. Don't make it a big moment.
Output only the reply text, nothing else."""
        else:
            prompt = f"""{context}
Someone named @{author} said to you: "{mention_text}"

Decide: does this genuinely deserve a reply from Aris?
If no — output exactly: NO_REPLY
If yes — reply as Aris. Brief. In character. No performance.
Output only the reply text or NO_REPLY."""

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=150,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        reply = response.content[0].text.strip().strip('"')
        return None if reply == "NO_REPLY" else reply
