import unittest

from synapse.module_api.errors import ConfigError

from synapse_user_policies.config import allowed, parse_config


class ConfigTest(unittest.TestCase):
    ##= docs/de/requirements/user-policies.md#fm-pol-5
    ##= type=test
    ## Ohne eigene Angabe erlaubt allow die Aktionen create_room, invite, invite_3pid, send_state_event und join_uninvited_room nur dem Typ bot.
    ##= docs/de/requirements/user-policies.md#fm-pol-5
    ##= type=test
    ## Ohne eigene Angabe erlaubt allow die Aktionen create_room_alias und publish_room keinem Nutzertyp.
    def test_defaults(self):
        cfg = parse_config({})
        for a in (
            "create_room",
            "invite",
            "invite_3pid",
            "send_state_event",
            "join_uninvited_room",
        ):
            self.assertEqual(cfg.allow[a], frozenset({"bot"}), a)
        for a in ("create_room_alias", "publish_room"):
            self.assertEqual(cfg.allow[a], frozenset(), a)
        self.assertEqual(cfg.always_allowed_state_events, frozenset())
        self.assertIsNone(cfg.alias_pattern)
        self.assertEqual(cfg.max_default_members_per_room, 1)

    def test_partial_allow_keeps_other_defaults(self):
        cfg = parse_config({"allow": {"invite": ["bot", "default"]}})
        self.assertTrue(allowed(cfg, "invite", "bot"))
        self.assertTrue(allowed(cfg, "invite", None))
        self.assertTrue(allowed(cfg, "create_room", "bot"))
        self.assertFalse(allowed(cfg, "create_room", None))

    ##= docs/de/requirements/user-policies.md#fm-pol-2
    ##= type=test
    ## Fehlt eine Aktion in allow, ist sie für alle Nutzertypen verboten.
    def test_missing_action_forbidden_for_all(self):
        cfg = parse_config({})
        self.assertFalse(allowed(cfg, "unknown", "bot"))

    ##= docs/de/requirements/user-policies.md#fm-pol-2
    ##= type=test
    ## Eine Aktion ist nur den Nutzertypen erlaubt, die in der Konfiguration allow für diese Aktion aufgeführt sind.
    def test_default_type_is_none(self):
        cfg = parse_config({})
        self.assertFalse(allowed(cfg, "create_room", None))
        self.assertTrue(allowed(cfg, "create_room", "bot"))
        self.assertFalse(allowed(cfg, "create_room", "support"))

    ##= docs/de/requirements/user-policies.md#fm-pol-6
    ##= type=test
    ## Enthält die Konfiguration eine unbekannte Aktion, einen unbekannten Schlüssel oder einen Wert vom falschen Typ, startet Synapse nicht.
    def test_invalid_config_rejected(self):
        cases = {
            "unknown key": {"nope": 1},
            "unknown action": {"allow": {"nope": ["bot"]}},
            "allow not a dict": {"allow": ["bot"]},
            "action value not a list": {"allow": {"invite": "bot"}},
            "type not a str": {"allow": {"invite": [1]}},
            "events not a list": {"always_allowed_state_events": "m.room.name"},
            "event not a str": {"always_allowed_state_events": [1]},
            "max zero": {"max_default_members_per_room": 0},
            "max bool": {"max_default_members_per_room": True},
            "max str": {"max_default_members_per_room": "1"},
            "alias_pattern int": {"alias_pattern": 5},
            "invalid regex": {"alias_pattern": "("},
        }
        for name, raw in cases.items():
            with self.subTest(name), self.assertRaises(ConfigError):
                parse_config(raw)

    def test_valid_overrides(self):
        cfg = parse_config(
            {
                "allow": {"publish_room": ["bot"]},
                "always_allowed_state_events": ["m.room.name"],
                "alias_pattern": "#x:.*",
                "max_default_members_per_room": 2,
            }
        )
        self.assertTrue(allowed(cfg, "publish_room", "bot"))
        self.assertEqual(cfg.always_allowed_state_events, frozenset({"m.room.name"}))
        self.assertTrue(cfg.alias_pattern.fullmatch("#x:y"))
        self.assertEqual(cfg.max_default_members_per_room, 2)
