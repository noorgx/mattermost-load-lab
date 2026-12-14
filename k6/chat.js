// Mattermost chat load: REST posting and reading plus websocket listeners measuring delivery latency.
//   k6 run -e PROFILE=smoke|load|stress|soak k6/chat.js
// The SLOs below are the pass/fail contract; k6 exits 99 when one is broken.
import http from 'k6/http';
import { check, fail } from 'k6';
import { SharedArray } from 'k6/data';
import { Counter, Rate, Trend } from 'k6/metrics';
import { WebSocket } from 'k6/websockets';
import { setTimeout } from 'k6/timers';
import exec from 'k6/execution';

const BASE = __ENV.MM_URL || 'http://localhost:8065';
const WS_BASE = BASE.replace(/^http/, 'ws');
const PASSWORD = __ENV.MM_USER_PASSWORD || 'Loadtest-local-only1!';
const PROFILE = __ENV.PROFILE || 'smoke';
const seed = JSON.parse(open(__ENV.SEED_FILE || '../seed/users.json'));
const users = new SharedArray('users', () => seed.users);

const delivery = new Trend('ws_delivery_ms', true);
const wsConnectFailed = new Rate('ws_connect_failed');
const delivered = new Counter('ws_messages_delivered');

// Arrival rates are per second. Listeners are concurrent connected users.
const PROFILES = {
  smoke: { listeners: 10, post: 2, read: 4, duration: '1m' },
  ci: { listeners: 50, post: 10, read: 20, duration: '2m' },
  load: { listeners: 200, post: 30, read: 60, duration: '5m' },
  stress: { listeners: 240, stages: [10, 30, 60, 90, 120, 160], stageTime: '1m' },
  probe: { listeners: 200, post: 60, read: 120, duration: '2m' },
  soak: { listeners: 150, post: 20, read: 40, duration: __ENV.SOAK_DURATION || '30m' },
};
const p = PROFILES[PROFILE];

function rateScenario(exec, rate) {
  if (p.stages) {
    return {
      executor: 'ramping-arrival-rate', exec, startRate: 1, timeUnit: '1s', preAllocatedVUs: 50, maxVUs: 600,
      stages: p.stages.map((r) => ({ target: Math.round(r * rate), duration: p.stageTime })),
      startTime: '20s',
    };
  }
  return { executor: 'constant-arrival-rate', exec, rate: p[exec === 'post' ? 'post' : 'read'], timeUnit: '1s',
    duration: p.duration, preAllocatedVUs: 50, maxVUs: 600, startTime: '20s' };
}

const totalSeconds = p.stages ? p.stages.length * 60 + 30 : null;
export const options = {
  setupTimeout: '5m',
  scenarios: {
    listeners: {
      executor: 'constant-vus', exec: 'listen', vus: p.listeners,
      duration: p.stages ? `${totalSeconds}s` : `${parseDuration(p.duration) + 30}s`,
    },
    post: rateScenario('post', 1),
    read: rateScenario('read', 2),
  },
  thresholds: {
    // SLOs (docs/slo.md)
    'http_req_failed{scenario:post}': ['rate<0.01'],
    'http_req_failed{scenario:read}': ['rate<0.01'],
    'http_req_duration{name:create_post}': ['p(95)<300', 'p(99)<800'],
    'http_req_duration{name:get_posts}': ['p(95)<300'],
    'http_req_duration{name:unreads}': ['p(95)<300'],
    ws_delivery_ms: ['p(95)<500'],
    ws_connect_failed: ['rate<0.01'],
    // stress runs past the SLO on purpose; abort only when the system is clearly failing
    ...(p.stages ? Object.fromEntries(p.stages.flatMap((_, i) => [
      [`http_req_duration{name:create_post,stage:s${i + 1}}`, ['p(95)<1000000']],
      [`http_req_duration{name:get_posts,stage:s${i + 1}}`, ['p(95)<1000000']],
    ])) : {}),
    ...(p.stages ? { http_req_failed: [{ threshold: 'rate<0.2', abortOnFail: true, delayAbortEval: '30s' }] } : {}),
  },
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

function parseDuration(d) {
  const m = /^(\d+)([sm])$/.exec(d);
  return m[2] === 'm' ? Number(m[1]) * 60 : Number(m[1]);
}

export function setup() {
  // Log every test user in once (bcrypt is expensive) and share the session tokens.
  const tokens = [];
  for (let i = 0; i < users.length; i += 25) {
    const batch = users.slice(i, i + 25).map((u) => ['POST', `${BASE}/api/v4/users/login`,
      JSON.stringify({ login_id: u.username, password: PASSWORD }), { headers: { 'Content-Type': 'application/json' }, tags: { name: 'login' } }]);
    for (const r of http.batch(batch)) {
      if (r.status !== 200) fail(`login failed: ${r.status} ${r.body}`);
      tokens.push(r.headers.Token);
    }
  }
  return { tokens };
}

// Stress runs tag every request with its stage (s1..s6), so the summary shows where the SLO breaks.
function tags(name) {
  if (!p.stages) return { name };
  const elapsed = (Date.now() - exec.scenario.startTime) / 1000;
  return { name, stage: `s${Math.min(p.stages.length, Math.floor(elapsed / 60) + 1)}` };
}

function who(data) {
  const i = Math.floor(Math.random() * users.length);
  return { user: users[i], auth: { headers: { Authorization: `Bearer ${data.tokens[i]}`, 'Content-Type': 'application/json' } } };
}

function pick(a) {
  return a[Math.floor(Math.random() * a.length)];
}

export function post(data) {
  const { user, auth } = who(data);
  const body = JSON.stringify({ channel_id: pick(user.channels), message: `lt:${Date.now()} load message from ${user.username}` });
  const r = http.post(`${BASE}/api/v4/posts`, body, { ...auth, tags: tags('create_post') });
  check(r, { 'post 201': (x) => x.status === 201 });
}

export function read(data) {
  const { user, auth } = who(data);
  const channel = pick(user.channels);
  const posts = http.get(`${BASE}/api/v4/channels/${channel}/posts?page=0&per_page=60`, { ...auth, tags: tags('get_posts') });
  check(posts, { 'posts 200': (x) => x.status === 200 });
  const unread = http.get(`${BASE}/api/v4/users/me/teams/${seed.team_id}/channels/members`, { ...auth, tags: tags('unreads') });
  check(unread, { 'unreads 200': (x) => x.status === 200 });
  http.post(`${BASE}/api/v4/channels/members/me/view`, JSON.stringify({ channel_id: channel }), { ...auth, tags: tags('view_channel') });
}

export function listen(data) {
  // One connected client per VU (users spread by VU id), held 60 s, then reconnect like a real client.
  const i = (__VU - 1) % users.length;
  const ws = new WebSocket(`${WS_BASE}/api/v4/websocket`);
  let opened = false;
  ws.onopen = () => {
    opened = true;
    ws.send(JSON.stringify({ seq: 1, action: 'authentication_challenge', data: { token: data.tokens[i] } }));
    setTimeout(() => ws.close(), 60000);
  };
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.event !== 'posted') return;
    const m = /^lt:(\d+) /.exec(JSON.parse(msg.data.post).message);
    if (m) {
      delivery.add(Date.now() - Number(m[1]));
      delivered.add(1);
    }
  };
  ws.onerror = () => {
    if (!opened) wsConnectFailed.add(true);
  };
  ws.onclose = () => {
    if (opened) wsConnectFailed.add(false);
  };
}
