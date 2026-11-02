import unittest
from unittest.mock import AsyncMock, Mock

from synapse.module_api import NOT_SPAM
from synapse.module_api.errors import Codes
from synapse.types import RoomAlias

from synapse_user_policies import UserPolicies

ALIAS = RoomAlias.from_string("#x:example.org")

# name -> (kwargs, action key in allow)
CALLS = {
    "user_may_create_room": ({"room_config": {}}, "create_room"),
    "user_may_invite": ({"invitee": "@b:x", "room_id": "!r:x"}, "invite"),
    "user_may_send_3pid_invite": (
        {"medium": "email", "address": "a@b", "room_id": "!r:x"},
        "invite_3pid",
    ),
    "user_may_create_room_alias": ({"room_alias": ALIAS}, "create_room_alias"),
    "user_may_publish_room": ({"room_id": "!r:x"}, "publish_room"),
    "user_may_send_state_event": (
        {
            "room_id": "!r:x",
            "event_type": "m.room.name",
            "state_key": "",
            "content": {},
        },
        "send_state_event",
    ),
    "user_may_join_room": (
        {"room_id": "!r:x", "is_invited": False},
        "join_uninvited_room",
    ),
}
# The first positional parameter's name differs per callback.
FIRST = {"user_may_invite": "inviter", "user_may_send_3pid_invite": "inviter"}


def make(config=None, user_type="bot", found=True):
    api = Mock()
    api.get_userinfo_by_id = AsyncMock(
        return_value=Mock(user_type=user_type) if found else None
    )
    return UserPolicies(UserPolicies.parse_config(config or {}), api), api


async def call(mod, name, **override):
    kwargs, _ = CALLS[name]
    kwargs = {**kwargs, **override}
    return await getattr(mod, name)(**{FIRST.get(name, "user_id"): "@a:x"}, **kwargs)


class RightsTest(unittest.IsolatedAsyncioTestCase):
    ##= docs/de/requirements/user-policies.md#fm-pol-1
    ##= type=test
    ## Ein Account ohne user_type gilt als Typ default.
    ##= docs/de/requirements/user-policies.md#fm-pol-2
    ##= type=test
    ## Fehlt eine Aktion in allow, ist sie für alle Nutzertypen verboten.
    ##= docs/de/requirements/user-policies.md#fm-pol-2
    ##= type=test
    ## Lehnt das Modul eine Aktion ab, antwortet Synapse mit 403 und dem Fehlercode M_FORBIDDEN.
    async def test_default_denied(self):
        for name in CALLS:
            mod, _ = make(user_type=None)
            self.assertEqual(await call(mod, name), Codes.FORBIDDEN, name)

    ##= docs/de/requirements/user-policies.md#fm-pol-1
    ##= type=test
    ## Das Modul bestimmt die Rechte eines Nutzers ausschließlich über das Synapse-Feld user_type seines Accounts.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion create_room prüft das Modul beim Anlegen eines Raums und beim Upgrade eines Raums.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion invite prüft das Modul bei jeder lokalen Einladung, auch bei Einladungen im Feld invite von createRoom und über den State-Endpunkt mit m.room.member.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion invite_3pid prüft das Modul bei Einladungen über E-Mail-Adresse oder Telefonnummer.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion create_room_alias prüft das Modul beim Anlegen eines Alias, auch über room_alias_name in createRoom.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion publish_room prüft das Modul beim Veröffentlichen eines Raums im Raumverzeichnis.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion send_state_event prüft das Modul bei jedem PUT auf den State-Endpunkt eines Raums.
    ##= docs/de/requirements/user-policies.md#fm-pol-3
    ##= type=test
    ## Die Aktion join_uninvited_room prüft das Modul bei jedem Beitritt zu einem Raum, in den der Nutzer nicht eingeladen ist.
    async def test_bot_allowed(self):
        for name, (_, action) in CALLS.items():
            # create_room_alias and publish_room are denied to everyone by default.
            cfg = {"allow": {action: ["bot"]}}
            mod, _ = make(cfg)
            self.assertEqual(await call(mod, name), NOT_SPAM, name)

    ##= docs/de/requirements/user-policies.md#fm-pol-2
    ##= type=test
    ## Kann das Modul den Nutzertyp eines Accounts nicht ermitteln, lehnt es die Aktion ab.
    async def test_unknown_user_denied(self):
        # Even where the config would allow every type, including default.
        cfg = {"allow": {a: ["bot", "default"] for _, a in CALLS.values()}}
        for name in CALLS:
            mod, _ = make(cfg, found=False)
            self.assertEqual(await call(mod, name), Codes.FORBIDDEN, name)

    async def test_bot_denied_for_alias_and_publish_by_default(self):
        for name in ("user_may_create_room_alias", "user_may_publish_room"):
            mod, _ = make()
            self.assertEqual(await call(mod, name), Codes.FORBIDDEN, name)

    ##= docs/de/requirements/user-policies.md#fm-pol-4
    ##= type=test
    ## Das Modul schränkt Login, Logout, das Ändern von Displayname und Avatar, das Annehmen einer Einladung, das Lesen und Senden von Nachrichten und den Austausch von E2EE-Schlüsseln nicht ein.
    async def test_join_when_invited_not_gated(self):
        mod, _ = make(user_type=None)
        self.assertEqual(
            await call(mod, "user_may_join_room", is_invited=True), NOT_SPAM
        )

    async def test_always_allowed_state_event(self):
        mod, _ = make({"always_allowed_state_events": ["m.room.topic"]}, user_type=None)
        self.assertEqual(
            await call(mod, "user_may_send_state_event", event_type="m.room.topic"),
            NOT_SPAM,
        )
        self.assertEqual(
            await call(
                mod, "user_may_send_state_event", event_type="m.room.power_levels"
            ),
            Codes.FORBIDDEN,
        )

    async def test_alias_pattern(self):
        mod, _ = make(
            {
                "allow": {"create_room_alias": ["bot"]},
                "alias_pattern": "^#[a-z0-9]{24}:",
            }
        )
        good = RoomAlias.from_string("#" + "a1" * 12 + ":example.org")
        bad = RoomAlias.from_string("#mueller-anna:x")
        self.assertEqual(
            await call(mod, "user_may_create_room_alias", room_alias=good), NOT_SPAM
        )
        self.assertEqual(
            await call(mod, "user_may_create_room_alias", room_alias=bad),
            Codes.FORBIDDEN,
        )

    async def test_registers_only_expected_callbacks(self):
        _, api = make()
        api.register_spam_checker_callbacks.assert_called_once()
        self.assertEqual(
            set(api.register_spam_checker_callbacks.call_args.kwargs), set(CALLS)
        )
