"""Seed Mattermost for load tests: one team, N public channels, M users, each user in K channels.

Idempotent: existing team, channels and users are reused. Usernames and passwords are test values.
Writes users.json (gitignored) for the load scripts. Run with an admin account created by mmctl.
"""
import json
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

URL = os.environ.get("MM_URL", "http://localhost:8065").rstrip("/") + "/api/v4"
ADMIN = os.environ.get("MM_ADMIN_USER", "sysadmin")
ADMIN_PASSWORD = os.environ.get("MM_ADMIN_PASSWORD", "Sysadmin-local-only1!")
USER_PASSWORD = os.environ.get("MM_USER_PASSWORD", "Loadtest-local-only1!")
USERS = int(os.environ.get("SEED_USERS", "240"))  # Team Edition without a license stops at 250 users
CHANNELS = int(os.environ.get("SEED_CHANNELS", "20"))
PER_USER = int(os.environ.get("SEED_CHANNELS_PER_USER", "5"))
POSTS = int(os.environ.get("SEED_POSTS_PER_CHANNEL", "200"))
OUT = os.environ.get("SEED_OUT", os.path.join(os.path.dirname(__file__), "users.json"))
random.seed(20261214)

s = requests.Session()


def call(method, path, ok=(200, 201), **kw):
    r = s.request(method, URL + path, timeout=30, **kw)
    if r.status_code not in ok:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:200]}")
    return r


def login(user, password):
    r = call("POST", "/users/login", json={"login_id": user, "password": password})
    return r.headers["Token"]


def main() -> int:
    s.headers["Authorization"] = "Bearer " + login(ADMIN, ADMIN_PASSWORD)
    team = s.get(URL + "/teams/name/loadtest", timeout=30)
    if team.status_code == 404:
        team = call("POST", "/teams", json={"name": "loadtest", "display_name": "Load test", "type": "O"})
    team_id = team.json()["id"]

    channels = []
    for i in range(CHANNELS):
        name = f"lt-channel-{i:02d}"
        r = s.get(f"{URL}/teams/{team_id}/channels/name/{name}", timeout=30)
        if r.status_code == 404:
            r = call("POST", "/channels", json={"team_id": team_id, "name": name, "display_name": f"Channel {i:02d}", "type": "O"})
        channels.append({"id": r.json()["id"], "name": name})

    def ensure_user(i):
        username = f"lt-user-{i:04d}"
        r = s.get(f"{URL}/users/username/{username}", timeout=30)
        if r.status_code == 404:
            r = call("POST", "/users", json={"username": username, "email": f"{username}@example.test", "password": USER_PASSWORD})
        return {"id": r.json()["id"], "username": username}

    with ThreadPoolExecutor(8) as pool:
        users = list(pool.map(ensure_user, range(USERS)))

    for start in range(0, len(users), 100):
        batch = [{"team_id": team_id, "user_id": u["id"]} for u in users[start:start + 100]]
        call("POST", f"/teams/{team_id}/members/batch", json=batch)

    def join(u):
        u["channels"] = [c["id"] for c in random.sample(channels, PER_USER)]
        for cid in u["channels"]:
            call("POST", f"/channels/{cid}/members", ok=(200, 201), json={"user_id": u["id"]})
        return u

    with ThreadPoolExecutor(8) as pool:
        users = list(pool.map(join, users))

    # History, so reads page through real data instead of empty channels.
    def fill(c):
        posts = call("GET", f"/channels/{c['id']}/posts?per_page=200").json().get("posts", {}).values()
        if any(p["type"] == "" for p in posts):  # system join messages do not count
            return 0
        for n in range(POSTS):
            call("POST", "/posts", json={"channel_id": c["id"], "message": f"seed message {n} in {c['name']}"})
        return POSTS

    with ThreadPoolExecutor(8) as pool:
        created = sum(pool.map(fill, channels))

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"team_id": team_id, "channels": channels, "users": users}, f)
    print(f"team loadtest, {len(channels)} channels, {len(users)} users, {created} new posts -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
