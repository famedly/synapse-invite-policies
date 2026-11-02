# synapse-user-policies Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn `synapse-invite-policies` into `synapse-user-policies`: a Synapse module that grants actions per `user_type` (fail-closed) and enforces room guardrails for everyone, traced to requirements with Duvet.

**Architecture:** One package `synapse_user_policies` with a pure config parser (`config.py`) and the module class (`user_policies.py`) that registers spam-checker and third-party-rules callbacks. Unit tests (stdlib `unittest.IsolatedAsyncioTestCase`, mocked `ModuleApi`) cover the logic; Complement (Go, black-box against a real Synapse in Docker) covers every AK. Duvet ties code (`#=`/`##`) and tests (`//=`/`//#`, `#=`/`##`) to the vendored German requirements.

**Tech Stack:** Python ≥3.10, matrix-synapse 1.155.0 (test-only), uv, Go + `github.com/matrix-org/complement`, Docker, Duvet (`~/.cargo/bin/duvet`).

**Spec:** `~/Git/ehex/docs/de/requirements/user-policies.md` (authoritative, cited verbatim) and `~/Git/ehex/docs/de/design.md` §5.1. English reading copies under `~/Git/ehex/docs/en/`.

## Global Constraints

- Runtime dependencies: none besides Synapse and the stdlib (FM-POL-20). `pyproject.toml` `dependencies = []`.
- Package `synapse_user_policies`, class `synapse_user_policies.UserPolicies`, PyPI name `synapse-user-policies`. The old package `synapse_invite_policies` and its option `block_all_outgoing_invites` are removed (never published; CHANGELOG notes it).
- Config keys exactly: `allow` (map action → list of user types), `always_allowed_state_events` (list of event types), `alias_pattern` (str or null), `max_default_members_per_room` (int ≥ 1). Actions exactly: `create_room`, `invite`, `invite_3pid`, `create_room_alias`, `publish_room`, `send_state_event`, `join_uninvited_room`. User type `default` = `user_type` None.
- Defaults (FM-POL-5): `create_room`, `invite`, `invite_3pid`, `send_state_event`, `join_uninvited_room` → `["bot"]`; `create_room_alias`, `publish_room` → `[]`; `always_allowed_state_events: []`; `alias_pattern: null`; `max_default_members_per_room: 1`. A user-supplied `allow` replaces only the actions it names.
- Rejections: spam-checker callbacks return `Codes.FORBIDDEN`; `on_create_room` raises `SynapseError(403, ..., Codes.FORBIDDEN)`; `check_event_allowed` returns `(False, None)`.
- Duvet citations quote the German requirement text verbatim. Python implementation: `#= docs/de/requirements/user-policies.md#<anchor>` + `## <quote>`; Python tests add `#= type=test`; Go tests use `//=`, `//= type=test`, `//#`.
- Requirements are vendored at identical paths: `docs/de/requirements/user-policies.md` and `scripts/requirements/generated/user-policies/*.toml`, copied from `~/Git/ehex` by `scripts/sync-requirements.sh`.
- Docs for humans exist in German and English (README.md English, README.de.md German).

## Review Focus

1. A user whose `get_userinfo_by_id` returns None (deleted, unknown, remote) must be denied every gated action, not allowed — test in Task 3.
2. `createRoom` with preset `private_chat` and no explicit `m.room.guest_access` must end up with `guest_access: forbidden`, not `can_join` — test in Task 4.
3. `alias_pattern` set while `create_room_alias` allows bot: a non-matching alias must be denied, a matching one allowed — test in Task 3.
4. Counting members for FM-POL-11 must count both `invite` and `join`, ignore `leave`/`ban`, and ignore bots — test in Task 5.
5. A user-supplied `allow` with only `invite: [bot, default]` must keep the defaults for all other actions — test in Task 2.

---

### Task 1: Rename, tooling, vendored requirements

**Files:**
- Delete: `synapse_invite_policies/`, `tests/test_simple.py`
- Create: `synapse_user_policies/__init__.py` (exports `UserPolicies`), `synapse_user_policies/user_policies.py` (empty class stub with `parse_config` returning `{}`), `tests/__init__.py`, `tests/test_smoke.py`
- Create: `scripts/sync-requirements.sh`, `.duvet/config.toml`, vendored `docs/de/requirements/user-policies.md`, `scripts/requirements/generated/user-policies/*.toml`
- Modify: `pyproject.toml` (name, description, `dependencies = []`, test deps via `[dependency-groups] dev = ["matrix-synapse==1.155.0"]`), `.github/workflows/python.yml` (uv instead of hatch; `uv run --python 3.12 python -m unittest`), `CHANGELOG.md`, `README.md`

**Interfaces:**
- Produces: test command `uv run --python 3.12 python -m unittest discover -s tests -v`; Duvet command `duvet report`.

- [ ] **Step 1:** `git mv` the package to `synapse_user_policies`, drop old code/tests, write `tests/test_smoke.py::test_import` asserting `from synapse_user_policies import UserPolicies` works.
- [ ] **Step 2:** Run the test command. Expected: 1 test OK.
- [ ] **Step 3:** Write `scripts/sync-requirements.sh EHEX_DIR` (copies the two paths above, fails if `EHEX_DIR/scripts/requirements/generate.py --check` fails) and run it with `~/Git/ehex`.
- [ ] **Step 4:** Write `.duvet/config.toml`: `[[source]] pattern="synapse_user_policies/**/*.py"` with `comment-style = { meta = "#=", content = "##" }`; `[[source]] pattern="tests/**/*.py"` same style; `[[source]] pattern="complement/**/*.go"`; `[[specification]] source="docs/de/requirements/user-policies.md" format="markdown"`; `[[requirement]] pattern="scripts/requirements/generated/**/*.toml"`. Run `duvet report`. Expected: report lists the FM-POL clauses, all uncovered, no error.
- [ ] **Step 5:** Commit `chore: rename to synapse-user-policies, vendor requirements, duvet`.

### Task 2: Config parsing (FM-POL-2, FM-POL-5, FM-POL-6)

**Files:** Create `synapse_user_policies/config.py`, `tests/test_config.py`.

**Interfaces:**
- Produces: `ACTIONS: tuple[str, ...]`; `@dataclass(frozen=True) class Config: allow: Mapping[str, frozenset[str]]; always_allowed_state_events: frozenset[str]; alias_pattern: re.Pattern | None; max_default_members_per_room: int`; `def parse_config(raw: dict) -> Config` raising `synapse.module_api.errors.ConfigError`; `def allowed(config: Config, action: str, user_type: str | None) -> bool` (None → `"default"`; unknown action → False).

- [ ] **Step 1:** Tests (each cites its clause with `#=`/`##`/`#= type=test`): `test_defaults` (empty dict → defaults from Global Constraints); `test_partial_allow_keeps_other_defaults` (`{"allow": {"invite": ["bot","default"]}}` → invite allows both, create_room still only bot); `test_missing_action_forbidden_for_all` (`allowed(cfg, "unknown", "bot") is False`); `test_default_type_is_none` (`allowed(defaults, "create_room", None) is False`, `"bot"` True); `test_invalid_config_rejected` parametrised over: unknown top-level key, unknown action, non-list types, non-str type, `max_default_members_per_room: 0`, `alias_pattern: 5`, invalid regex → `ConfigError`.
- [ ] **Step 2:** Run → fail (module missing).
- [ ] **Step 3:** Implement `parse_config`, `allowed` with Duvet citations for FM-POL-2 (§1–2), FM-POL-5, FM-POL-6.
- [ ] **Step 4:** Run → pass.
- [ ] **Step 5:** Commit `feat: config with fail-closed defaults`.

### Task 3: Rights callbacks (FM-POL-1, FM-POL-2, FM-POL-3, FM-POL-4)

**Files:** Modify `synapse_user_policies/user_policies.py`; create `tests/test_rights.py`.

**Interfaces:**
- Consumes: `Config`, `parse_config`, `allowed` (Task 2).
- Produces: `class UserPolicies(config: Config, api: ModuleApi)` with `parse_config = staticmethod(config.parse_config)`; `async def _user_type(self, user_id: str) -> tuple[bool, str | None]` (found, type) via `api.get_userinfo_by_id`; `async def _gate(self, action: str, user_id: str) -> Literal["NOT_SPAM"] | Codes`; callbacks `user_may_create_room(user_id, room_config)`, `user_may_invite(inviter, invitee, room_id)`, `user_may_send_3pid_invite(inviter, medium, address, room_id)`, `user_may_create_room_alias(user_id, room_alias)`, `user_may_publish_room(user_id, room_id)`, `user_may_send_state_event(user_id, room_id, event_type, state_key, content)`, `user_may_join_room(user_id, room_id, is_invited)` — all registered in `__init__` via `api.register_spam_checker_callbacks`.

- [ ] **Step 1:** Tests with `api = Mock(); api.get_userinfo_by_id = AsyncMock(...)` returning `Mock(user_type="bot")`, `Mock(user_type=None)` or `None`: for each of the seven callbacks one test "default denied → `Codes.FORBIDDEN`" and one "bot allowed → `NOT_SPAM`" (create_room_alias/publish_room: bot denied under defaults, allowed with `allow: {create_room_alias: [bot]}`); `test_unknown_user_denied` (userinfo None → FORBIDDEN for every callback); `test_join_when_invited_not_gated` (`is_invited=True`, default type → NOT_SPAM); `test_always_allowed_state_event` (`always_allowed_state_events: ["m.room.topic"]`, default → NOT_SPAM for that type, FORBIDDEN for `m.room.power_levels`); `test_alias_pattern` (bot allowed, pattern `^#[a-z0-9]{24}:` → matching alias NOT_SPAM, `#mueller-anna:x` FORBIDDEN); `test_registers_only_expected_callbacks` (asserts kwargs of `register_spam_checker_callbacks`).
- [ ] **Step 2:** Run → fail.
- [ ] **Step 3:** Implement. `user_may_invite` here only gates the inviter (Task 5 adds the member cap). Cite FM-POL-1, FM-POL-2 (§3–4), every FM-POL-3 paragraph at the callback that implements it; FM-POL-4 is cited at the class docstring-adjacent comment stating which callbacks are deliberately not registered.
- [ ] **Step 4:** Run → pass.
- [ ] **Step 5:** Commit `feat: gate actions by user_type`.

### Task 4: Room guardrails (FM-POL-10)

**Files:** Create `synapse_user_policies/guardrails.py`; modify `user_policies.py` (register third-party-rules callbacks); create `tests/test_guardrails.py`.

**Interfaces:**
- Produces: `def check_create_room(request_content: dict) -> str | None` (returns a reason when the request violates FM-POL-10, else None; also inserts `{"type": "m.room.guest_access", "state_key": "", "content": {"guest_access": "forbidden"}}` into `initial_state` when no guest_access entry exists — it mutates `request_content`); `def state_event_violation(event_type: str, content: dict) -> bool`; `UserPolicies.on_create_room(requester, request_content, is_requester_admin)` raising `SynapseError(403, reason, Codes.FORBIDDEN)`; `UserPolicies.check_event_allowed(event, state_events) -> tuple[bool, None]`.

Violations for `check_create_room`: `visibility == "public"`; `preset == "public_chat"`; `initial_state` join_rules with `join_rule != "invite"`; history_visibility `world_readable`; guest_access `can_join`; no `m.room.encryption` in `initial_state`. `state_event_violation`: same three state rules (only for state events, `state_key == ""`).

- [ ] **Step 1:** Tests: one per violation → reason not None; `test_private_chat_gets_guest_access_forbidden`; `test_valid_request_passes` (`preset private_chat` + encryption → None); `check_event_allowed` tests with `Mock(type=..., state_key="", content=..., is_state=lambda: True)` for join_rules public / history world_readable / guest can_join → `(False, None)`, a message event → `(True, None)`; `test_applies_to_admins` (`on_create_room(..., is_requester_admin=True)` still raises).
- [ ] **Step 2:** Run → fail. **Step 3:** Implement with FM-POL-10 citations (each paragraph). **Step 4:** Run → pass.
- [ ] **Step 5:** Commit `feat: room guardrails for every user type`.

### Task 5: At most N default members per room (FM-POL-11)

**Files:** Modify `user_policies.py` (`user_may_invite`); create `tests/test_member_cap.py`.

**Interfaces:**
- Consumes: `api.get_room_state(room_id, [("m.room.member", None)])` returning `{(type, state_key): event}`.
- Produces: `async def _default_member_count(self, room_id: str) -> int` (members with membership `invite` or `join` whose user type is default; unknown userinfo counts as default).

`user_may_invite` order: gate inviter (Task 3); if the invitee is not a bot and `_default_member_count(room_id) >= max_default_members_per_room` → FORBIDDEN.

- [ ] **Step 1:** Tests: room with one joined default + bot inviting a second default → FORBIDDEN; same with the first only invited → FORBIDDEN; first `leave` → NOT_SPAM; bot inviting a second bot → NOT_SPAM; `max_default_members_per_room: 2` allows the second.
- [ ] **Step 2–4:** fail → implement with FM-POL-11 citations → pass.
- [ ] **Step 5:** Commit `feat: cap default-type members per room`.

### Task 6: Complement harness

**Files:** Create `complement/Dockerfile`, `complement/user_policies.yaml`, `complement/go.mod`, `complement/main_test.go`, `complement/helpers_test.go`, `complement/run.sh`.

**Interfaces:**
- Produces: image `localhost/complement-synapse-user-policies` built `FROM ghcr.io/element-hq/synapse/complement-synapse@<digest>` (pin the digest of `:latest` at build time in `run.sh`), `pip install --no-deps /module`, config copied to `/conf/homeserver.d/user_policies.yaml` (module with default config). Go helpers: `newDefaultUser(t, d) *client.CSAPI`, `newBot(t, d) *client.CSAPI` (registers, then an admin sets `user_type: "bot"` via `PUT /_synapse/admin/v2/users/{id}`), `newAdmin(t, d)`, `botCreateRoom(t, bot, extra map[string]any) string` (preset private_chat + `m.room.encryption` initial state).
- `run.sh`: builds the image, then `COMPLEMENT_BASE_IMAGE=localhost/complement-synapse-user-policies go test ./... -count=1`.

- [ ] **Step 1:** Write harness plus `TestBotCanCreateRoom` (AK-FM-POL-2.2) and `TestDefaultCannotCreateRoom` (AK-FM-POL-2.1), cited with `//=` / `//= type=test` / `//#`.
- [ ] **Step 2:** Run `complement/run.sh`. Expected: both PASS. If the module is not loaded the second fails — that is the check that the harness actually exercises the module.
- [ ] **Step 3:** Commit `test: complement harness`.

### Task 7: Complement tests for every AK

**Files:** Create `complement/rights_test.go`, `complement/guardrails_test.go`, `complement/member_cap_test.go`.

- [ ] **Step 1:** One Go test per AK, named after it, each citing its AK THEN/AND clauses: AK-FM-POL-3.1 … 3.7, 4.1, 4.2, 5.1 (direct `PUT /directory/room/{alias}` and `room_alias_name` in createRoom; then `GET /directory/room/{alias}` → 404), 10.1, 10.2, 10.3 (each of join_rules public, history world_readable, guest can_join → non-2xx and state unchanged), 11.1, 11.2. Also `TestAdminBypassIsDocumented`: an admin can create a room despite the module — asserts current Synapse behaviour so a change becomes visible (no requirement citation).
- [ ] **Step 2:** Run `complement/run.sh`. Expected: all PASS.
- [ ] **Step 3:** Commit `test: complement coverage for all acceptance criteria`.

### Task 8: Coverage gate, FM-POL-20, docs, CI

**Files:** Create `tests/test_no_dependencies.py`, `README.de.md`, `.duvet/snapshot.txt`; modify `README.md`, `CHANGELOG.md`, `.github/workflows/python.yml` (add `duvet report --ci` job and a Complement job running `complement/run.sh`).

- [ ] **Step 1:** `test_no_dependencies` (cites FM-POL-20): parse every module file with `ast`, assert every top-level import is stdlib (`sys.stdlib_module_names`) or starts with `synapse`; assert `pyproject.toml` `dependencies == []`.
- [ ] **Step 2:** Run unit tests → pass. Run `duvet report`; open the report and confirm every FM-POL clause has an implementation citation and a test citation (AK clauses: test citation). Fix gaps. Commit the snapshot.
- [ ] **Step 3:** README (en) and README.de.md (de): purpose, configuration reference with defaults, the admin-bypass warning (bots must never be server admins), delivery via ConfigMap/PYTHONPATH or pip, how to run unit, Complement and Duvet checks.
- [ ] **Step 4:** Commit `docs: readme de/en, duvet snapshot, ci`.
