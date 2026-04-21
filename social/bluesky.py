import os
from datetime import datetime, timezone
from atproto import Client, models
from dotenv import load_dotenv

load_dotenv()


class BlueskySocial:
    def __init__(self):
        self.client = Client()
        self._logged_in = False

    def _ensure_login(self):
        if not self._logged_in:
            handle = os.getenv("BLUESKY_HANDLE")
            password = os.getenv("BLUESKY_PASSWORD")
            if not handle or not password:
                raise ValueError("BLUESKY_HANDLE and BLUESKY_PASSWORD must be set in .env")
            self.client.login(handle, password)
            self._logged_in = True

    def post(self, text: str) -> dict:
        self._ensure_login()
        response = self.client.send_post(text=text)
        return {"uri": response.uri, "cid": response.cid}

    def reply(self, text: str, parent_uri: str, parent_cid: str) -> dict:
        self._ensure_login()
        strong_ref = models.ComAtprotoRepoStrongRef.Main(uri=parent_uri, cid=parent_cid)
        reply_ref = models.AppBskyFeedPost.ReplyRef(root=strong_ref, parent=strong_ref)
        response = self.client.send_post(text=text, reply_to=reply_ref)
        return {"uri": response.uri, "cid": response.cid}

    def get_mentions(self) -> list:
        self._ensure_login()
        notifs_response = self.client.app.bsky.notification.list_notifications()
        mentions = []

        for notif in notifs_response.notifications:
            if notif.reason == "mention" and not notif.is_read:
                text = getattr(notif.record, "text", "")
                mentions.append({
                    "uri": notif.uri,
                    "cid": notif.cid,
                    "author": notif.author.handle,
                    "text": text,
                })

        if mentions:
            seen_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            self.client.app.bsky.notification.update_seen({"seen_at": seen_at})

        return mentions
