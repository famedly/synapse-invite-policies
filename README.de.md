# Synapse User Policies

[![PyPI - Version](https://img.shields.io/pypi/v/synapse-user-policies.svg)](https://pypi.org/project/synapse-user-policies)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/synapse-user-policies.svg)](https://pypi.org/project/synapse-user-policies)

English version: [README.md](README.md)

Ein Synapse-Modul, das einschränkt, welche Nutzertypen (Synapse-`user_type`, `default` wenn nicht gesetzt) welche Aktionen ausführen dürfen, und das für alle Raum-Leitplanken durchsetzt: Räume sind nur per Einladung beitretbar, nie weltweit lesbar, nie für Gäste offen und von Anfang an verschlüsselt.

## Warnung: Server-Admins

Synapse überspringt Spam-Checker-Callbacks für Server-Admins. Bots dürfen deshalb **nie** Server-Admins sein, sonst gelten die Aktions-Richtlinien nicht für sie. Das gilt auch für die Obergrenze `max_default_members_per_room` (geprüft in `user_may_invite`), die für Admins übersprungen wird. Die Raum-Leitplanken gelten auch für Admins.

## Warnung: Server Notices

Server Notices erzeugen unverschlüsselte Räume und sind daher mit den Leitplanken unvereinbar. Sie dürfen nicht aktiviert werden.

## Installation

Das Paket ist noch nicht auf PyPI veröffentlicht; bis dahin aus git installieren:

```console
pip install git+https://github.com/famedly/synapse-user-policies
```

oder das Verzeichnis `synapse_user_policies/` als einfache Dateien im `PYTHONPATH` von Synapse ausliefern (z. B. als Kubernetes-ConfigMap eingehängt). Das Modul hat keine Abhängigkeiten außer Synapse und der Standardbibliothek.

## Konfiguration

```yaml
modules:
  - module: synapse_user_policies.UserPolicies
    config:
      allow:
        # Standardwerte zur Orientierung. Wer `default` zu einer Aktion hinzufügt, öffnet sie wieder für Schwangere.
        create_room: [bot]
        invite: [bot]
        invite_3pid: [bot]
        send_state_event: [bot]
        join_uninvited_room: [bot]
        create_room_alias: []
        publish_room: []
      always_allowed_state_events: []
      alias_pattern: null
      max_default_members_per_room: 1
```

| Schlüssel | Standard | Bedeutung |
| --- | --- | --- |
| `allow` | siehe unten | Abbildung von Aktion auf die Liste der Nutzertypen, die sie ausführen dürfen. Nur die genannten Aktionen werden ersetzt, die übrigen behalten ihren Standard. Eine Aktion, die in der wirksamen Abbildung fehlt, ist für alle verboten. |
| `always_allowed_state_events` | `[]` | State-Event-Typen, die `send_state_event` immer erlaubt. |
| `alias_pattern` | `null` | Regulärer Ausdruck, dem Raum-Aliase entsprechen müssen, ab dem Anfang des Alias geprüft (`re.match`; gilt, wenn `create_room_alias` erlaubt ist); `null` heißt keine Einschränkung. |
| `max_default_members_per_room` | `1` | Maximale Zahl von Nutzern ohne Typ `bot` pro Raum (Ganzzahl >= 1). Gezählt wird jeder Nutzer mit beliebigem Typ außer `bot` (auch `support` und unbekannte Nutzer), der je eingeladen oder Mitglied war, auch nach Austritt oder Bann. Bots zählen nicht und werden durch die Obergrenze nie blockiert. |

Standard-`allow`:

| Aktion | Erlaubte Nutzertypen |
| --- | --- |
| `create_room` | `bot` |
| `invite` | `bot` |
| `invite_3pid` | `bot` |
| `send_state_event` | `bot` |
| `join_uninvited_room` | `bot` |
| `create_room_alias` | keine |
| `publish_room` | keine |

Der Nutzertyp `default` steht für Accounts ohne `user_type`. Unbekannte Aktionen, unbekannte Schlüssel oder Werte vom falschen Typ verhindern den Start von Synapse. Abgelehnte Aktionen antworten mit 403 `M_FORBIDDEN`; lässt sich der Nutzertyp nicht ermitteln, wird die Aktion abgelehnt.

## Raum-Leitplanken

Unabhängig vom Nutzertyp (auch für Bots): Die Join-Rule ist immer `invite`, die History-Visibility nie `world_readable`, der Guest-Access nie `can_join` (`private_chat`-Räume erhalten `forbidden`), und jeder Raum ist von Anfang an verschlüsselt. Verletzende Raum-Erstellungen und Events werden abgelehnt.

## Tests

```console
# Unit-Tests
uv run --python 3.12 python -m unittest discover -s tests -v

# Complement (benötigt Docker und Go)
complement/run.sh

# Anforderungsabdeckung (benötigt duvet 0.4.3: cargo install duvet --version 0.4.3 --locked)
duvet report        # schreibt .duvet/snapshot.txt
duvet report --ci   # schlägt fehl, wenn Zitate brechen oder die Abdeckung vom eingecheckten Snapshot abweicht
```

## Anforderungen

Die Anforderungen in `docs/de/requirements/` und `scripts/requirements/generated/` stammen aus dem zentralen Spezifikations-Repository (per `scripts/sync-requirements.sh` übernommen) und dürfen hier nicht bearbeitet werden.

## Lizenz

`synapse-user-policies` steht unter der
[AGPL-3.0](https://spdx.org/licenses/AGPL-3.0-only.html).
