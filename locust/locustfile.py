"""Same REST mix as k6/chat.js (post 1 : read 2) for a tool comparison. Websockets stay in k6.

    locust -f locust/locustfile.py --headless -u 60 -r 10 -t 3m --host http://localhost:8065
"""
import json
import os
import random
import time
from pathlib import Path

from locust import FastHttpUser, between, events, task

SEED = json.loads(Path(os.environ.get("SEED_FILE", Path(__file__).parent.parent / "seed" / "users.json")).read_text())
PASSWORD = os.environ.get("MM_USER_PASSWORD", "Loadtest-local-only1!")


class ChatUser(FastHttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.me = random.choice(SEED["users"])
        r = self.client.post("/api/v4/users/login", json={"login_id": self.me["username"], "password": PASSWORD}, name="login")
        # FastHttpSession has no session-wide headers: send the token with every request.
        self.auth = {"Authorization": "Bearer " + r.headers["Token"]}

    @task(1)
    def create_post(self):
        self.client.post("/api/v4/posts", name="create_post", headers=self.auth,
                         json={"channel_id": random.choice(self.me["channels"]), "message": f"lt:{int(time.time() * 1000)} locust"})

    @task(2)
    def read_channel(self):
        channel = random.choice(self.me["channels"])
        self.client.get(f"/api/v4/channels/{channel}/posts?page=0&per_page=60", name="get_posts", headers=self.auth)
        self.client.get(f"/api/v4/users/me/teams/{SEED['team_id']}/channels/members", name="unreads", headers=self.auth)


@events.quitting.add_listener
def slo(environment, **_):
    """Same SLOs as k6: fail the run (exit 1) on p95 > 300 ms or more than 1% errors."""
    stats = environment.stats
    broken = [n for n in ("create_post", "get_posts", "unreads")
              if (e := stats.entries.get((n, "POST" if n == "create_post" else "GET"))) and e.get_response_time_percentile(0.95) > 300]
    if stats.total.fail_ratio > 0.01 or broken:
        print(f"SLO broken: errors {stats.total.fail_ratio:.2%}, p95 over 300 ms: {broken}")
        environment.process_exit_code = 1
