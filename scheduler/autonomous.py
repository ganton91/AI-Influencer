import random
import schedule
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [Aris] %(message)s")
logger = logging.getLogger(__name__)

# Post times feel human — not round numbers, not perfectly spaced
DAILY_POST_TIMES = ["09:17", "13:43", "21:08"]
OCCASIONAL_POST_TIME = "17:52"  # posts ~50% of days


class AutonomousScheduler:
    def __init__(self, brain, memory, social):
        self.brain = brain
        self.memory = memory
        self.social = social

    def _post_thought(self):
        logger.info("Generating post...")
        try:
            post_data = self.brain.generate_post()
            result = self.social.post(post_data["content"])
            self.memory.save_post(
                content=post_data["content"],
                post_type=post_data["type"],
                theme=post_data["theme"],
                platform_uri=result["uri"],
                platform_cid=result["cid"],
            )
            logger.info(f'Posted ({post_data["theme"]}): {post_data["content"][:80]}...')
        except Exception as e:
            logger.error(f"Failed to post: {e}")

    def _maybe_post(self):
        if random.random() > 0.5:
            self._post_thought()

    def _check_mentions(self):
        logger.info("Checking mentions...")
        try:
            mentions = self.social.get_mentions()
            for mention in mentions:
                self.memory.save_interaction(
                    platform_uri=mention["uri"],
                    platform_cid=mention["cid"],
                    interaction_type="mention",
                    author=mention["author"],
                    content=mention["text"],
                )

            unresponded = self.memory.get_unresponded_mentions()
            for interaction in unresponded[:3]:
                reply_text = self.brain.generate_reply(
                    mention_text=interaction["content"],
                    author=interaction["author"],
                )
                if reply_text:
                    self.social.reply(
                        text=reply_text,
                        parent_uri=interaction["platform_uri"],
                        parent_cid=interaction["platform_cid"],
                    )
                    logger.info(f'Replied to @{interaction["author"]}: {reply_text[:60]}...')
                self.memory.mark_responded(interaction["platform_uri"])
        except Exception as e:
            logger.error(f"Failed to check mentions: {e}")

    def start(self):
        logger.info("Aris is waking up...")

        for t in DAILY_POST_TIMES:
            schedule.every().day.at(t).do(self._post_thought)

        schedule.every().day.at(OCCASIONAL_POST_TIME).do(self._maybe_post)
        schedule.every(30).minutes.do(self._check_mentions)

        logger.info("Aris is running. Watching. Thinking.")
        while True:
            schedule.run_pending()
            time.sleep(60)
