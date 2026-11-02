from typing import Literal, Optional

from synapse.module_api import NOT_SPAM, ModuleApi
from synapse.module_api.errors import Codes
from synapse.types import JsonDict, RoomAlias

from synapse_user_policies import config as cfg


class UserPolicies:
    parse_config = staticmethod(cfg.parse_config)

    def __init__(self, config: cfg.Config, api: ModuleApi):
        self._config = config
        self._api = api
        #= docs/de/requirements/user-policies.md#fm-pol-4
        ## Das Modul schränkt Login, Logout, das Ändern von Displayname und Avatar, das Annehmen einer Einladung, das Lesen und Senden von Nachrichten und den Austausch von E2EE-Schlüsseln nicht ein.
        # Deliberately not registered: check_username_for_spam, check_registration_for_spam,
        # check_event_for_spam, user_may_join_room for invited users (returns NOT_SPAM below),
        # and every login, profile, message and key callback.
        api.register_spam_checker_callbacks(
            user_may_create_room=self.user_may_create_room,
            user_may_invite=self.user_may_invite,
            user_may_send_3pid_invite=self.user_may_send_3pid_invite,
            user_may_create_room_alias=self.user_may_create_room_alias,
            user_may_publish_room=self.user_may_publish_room,
            user_may_send_state_event=self.user_may_send_state_event,
            user_may_join_room=self.user_may_join_room,
        )

    #= docs/de/requirements/user-policies.md#fm-pol-1
    ## Das Modul bestimmt die Rechte eines Nutzers ausschließlich über das Synapse-Feld user_type seines Accounts.
    #= docs/de/requirements/user-policies.md#fm-pol-1
    ## Ein Account ohne user_type gilt als Typ default.
    async def _user_type(self, user_id: str) -> tuple[bool, Optional[str]]:
        info = await self._api.get_userinfo_by_id(user_id)
        if info is None:
            return False, None
        return True, info.user_type

    #= docs/de/requirements/user-policies.md#fm-pol-2
    ## Kann das Modul den Nutzertyp eines Accounts nicht ermitteln, lehnt es die Aktion ab.
    #= docs/de/requirements/user-policies.md#fm-pol-2
    ## Lehnt das Modul eine Aktion ab, antwortet Synapse mit 403 und dem Fehlercode M_FORBIDDEN.
    async def _gate(self, action: str, user_id: str) -> Literal["NOT_SPAM"] | Codes:
        found, user_type = await self._user_type(user_id)
        # Codes.FORBIDDEN is M_FORBIDDEN, which Synapse answers with 403.
        if found and cfg.allowed(self._config, action, user_type):
            return NOT_SPAM
        return Codes.FORBIDDEN

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion create_room prüft das Modul beim Anlegen eines Raums und beim Upgrade eines Raums.
    async def user_may_create_room(self, user_id: str, room_config: JsonDict):
        return await self._gate("create_room", user_id)

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion invite prüft das Modul bei jeder lokalen Einladung, auch bei Einladungen im Feld invite von createRoom und über den State-Endpunkt mit m.room.member.
    async def user_may_invite(self, inviter: str, invitee: str, room_id: str):
        return await self._gate("invite", inviter)

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion invite_3pid prüft das Modul bei Einladungen über E-Mail-Adresse oder Telefonnummer.
    async def user_may_send_3pid_invite(self, inviter: str, medium: str, address: str, room_id: str):
        return await self._gate("invite_3pid", inviter)

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion create_room_alias prüft das Modul beim Anlegen eines Alias, auch über room_alias_name in createRoom.
    async def user_may_create_room_alias(self, user_id: str, room_alias: RoomAlias):
        verdict = await self._gate("create_room_alias", user_id)
        pattern = self._config.alias_pattern
        # Prefix match: patterns like ^#[a-z0-9]{24}: describe only the start of the alias.
        if verdict is NOT_SPAM and pattern and not pattern.match(room_alias.to_string()):
            return Codes.FORBIDDEN
        return verdict

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion publish_room prüft das Modul beim Veröffentlichen eines Raums im Raumverzeichnis.
    async def user_may_publish_room(self, user_id: str, room_id: str):
        return await self._gate("publish_room", user_id)

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion send_state_event prüft das Modul bei jedem PUT auf den State-Endpunkt eines Raums.
    async def user_may_send_state_event(
        self, user_id: str, room_id: str, event_type: str, state_key: str, content: JsonDict
    ):
        if event_type in self._config.always_allowed_state_events:
            return NOT_SPAM
        return await self._gate("send_state_event", user_id)

    #= docs/de/requirements/user-policies.md#fm-pol-3
    ## Die Aktion join_uninvited_room prüft das Modul bei jedem Beitritt zu einem Raum, in den der Nutzer nicht eingeladen ist.
    async def user_may_join_room(self, user_id: str, room_id: str, is_invited: bool):
        if is_invited:
            return NOT_SPAM
        return await self._gate("join_uninvited_room", user_id)
