# event type -> predicate that is true when the content violates FM-POL-10.
_STATE_RULES = {
    "m.room.join_rules": lambda c: c.get("join_rule") != "invite",
    "m.room.history_visibility": lambda c: c.get("history_visibility")
    == "world_readable",
    "m.room.guest_access": lambda c: c.get("guest_access") == "can_join",
}


##= docs/de/requirements/user-policies.md#fm-pol-10
## Die Join-Rule eines Raums ist immer invite.
##= docs/de/requirements/user-policies.md#fm-pol-10
## Die History-Visibility eines Raums ist nie world_readable.
##= docs/de/requirements/user-policies.md#fm-pol-10
## Der Guest-Access eines Raums ist nie can_join.
def state_event_violation(event_type: str, content: dict) -> bool:
    rule = _STATE_RULES.get(event_type)
    return bool(rule and rule(content))


##= docs/de/requirements/user-policies.md#fm-pol-10
## Jeder Raum ist ab seiner Erstellung verschlüsselt.
##= docs/de/requirements/user-policies.md#fm-pol-10
## Das Modul lehnt jede Erstellung eines Raums und jedes Event ab, das eine dieser Bedingungen verletzen würde.
def check_create_room(request_content: dict) -> str | None:
    """Return a rejection reason, or None. Mutates request_content: forces guest_access forbidden."""
    if (
        request_content.get("visibility") == "public"
        or request_content.get("preset") == "public_chat"
    ):
        return "Public rooms are not allowed"
    initial_state = request_content.setdefault("initial_state", [])
    types = set()
    for entry in initial_state:
        # Only the empty state_key matters for these room-level types.
        if entry.get("state_key", "") != "":
            continue
        types.add(entry.get("type"))
        if state_event_violation(entry.get("type"), entry.get("content", {})):
            return f"{entry['type']} violates the room guardrails"
    if "m.room.encryption" not in types:
        return "Rooms must be encrypted from creation"
    if "m.room.guest_access" not in types:
        # Explicit initial_state overrides the preset (private_chat would give can_join).
        initial_state.append(
            {
                "type": "m.room.guest_access",
                "state_key": "",
                "content": {"guest_access": "forbidden"},
            }
        )
    return None
