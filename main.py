import sys
from dotenv import load_dotenv

load_dotenv()

from memory.store import Memory
from brain.claude_brain import ArisBrain
from social.bluesky import BlueskySocial
from scheduler.autonomous import AutonomousScheduler


def preview():
    memory = Memory()
    brain = ArisBrain(memory)
    post = brain.generate_post()
    print(f"\n--- Aris would post ---")
    print(f"\n  {post['content']}")
    print(f"\n[{post['type']} / {post['theme']}]")
    print(f"[{len(post['content'])} chars]\n")


def post_once():
    memory = Memory()
    brain = ArisBrain(memory)
    social = BlueskySocial()

    post_data = brain.generate_post()
    print(f"\nPosting: {post_data['content']}\n")
    result = social.post(post_data["content"])
    memory.save_post(
        content=post_data["content"],
        post_type=post_data["type"],
        theme=post_data["theme"],
        platform_uri=result["uri"],
        platform_cid=result["cid"],
    )
    print(f"Done. URI: {result['uri']}")


def run():
    memory = Memory()
    brain = ArisBrain(memory)
    social = BlueskySocial()
    scheduler = AutonomousScheduler(brain, memory, social)
    scheduler.start()


def history():
    memory = Memory()
    posts = memory.get_recent_posts(20)
    if not posts:
        print("No posts yet.")
        return
    print(f"\n--- Aris's last {len(posts)} posts ---")
    for p in posts:
        print(f"\n  [{p['posted_at']}]  {p['theme']}")
        print(f"  {p['content']}")
    print()


def check_mentions():
    memory = Memory()
    brain = ArisBrain(memory)
    social = BlueskySocial()

    mentions = social.get_mentions()
    if not mentions:
        print("No new mentions.")
        return

    print(f"\n{len(mentions)} new mention(s):")
    for m in mentions:
        memory.save_interaction(
            platform_uri=m["uri"],
            platform_cid=m["cid"],
            interaction_type="mention",
            author=m["author"],
            content=m["text"],
        )

    unresponded = memory.get_unresponded_mentions()
    for interaction in unresponded:
        reply_text = brain.generate_reply(
            mention_text=interaction["content"],
            author=interaction["author"],
        )
        if reply_text:
            social.reply(
                text=reply_text,
                parent_uri=interaction["platform_uri"],
                parent_cid=interaction["platform_cid"],
            )
            print(f'  → replied to @{interaction["author"]}: {reply_text}')
        else:
            print(f'  → skipped @{interaction["author"]} (no reply needed)')
        memory.mark_responded(interaction["platform_uri"])


COMMANDS = {
    "preview":  (preview,        "Generate a post without publishing"),
    "post":     (post_once,      "Generate and publish one post now"),
    "run":      (run,            "Start autonomous mode (posts on schedule)"),
    "history":  (history,        "Show recent posts"),
    "mentions": (check_mentions, "Check and respond to mentions"),
}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"

    if cmd not in COMMANDS:
        print(f"\nUsage: python main.py [{' | '.join(COMMANDS)}]")
        for name, (_, desc) in COMMANDS.items():
            print(f"  {name:<12} {desc}")
        sys.exit(1)

    COMMANDS[cmd][0]()
