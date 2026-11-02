# Synapse-Modul synapse-user-policies

> **Maßgebliche Fassung, wird wörtlich zitiert.** Englische Lesekopie: docs/en/requirements/user-policies.md, im selben Commit nachziehen. Format: docs/de/anforderungen.md.

Quelle: Konzept docs/de/design.md, Abschnitt 5.1. Stand 02.11.2026.

## Ziel

### US-POL-1

- Art: US
- Titel: Nur Bots handeln, Schwangere konsumieren
- Komponente: synapse-user-policies

Als Betreiber eines abgeschotteten Homeservers will ich, dass nur Bots Räume anlegen und einladen, damit keine Schwangere eine andere finden oder kontaktieren kann.

## Rechte nach Nutzertyp

### FM-POL-1

- Art: FA
- Titel: Nutzertyp als einzige Quelle der Rechte
- Komponente: synapse-user-policies
- Bezug: US-POL-1

Das Modul bestimmt die Rechte eines Nutzers ausschließlich über das Synapse-Feld user_type seines Accounts.

Ein Account ohne user_type gilt als Typ default.

Hinweis: Server-Admins prüft Synapse für einige Aktionen nicht über Module. Deshalb darf kein Bot Server-Admin sein (FM-ID-9, FM-ID-6).

### FM-POL-2

- Art: FA
- Titel: Fail-closed
- Komponente: synapse-user-policies
- Bezug: US-POL-1

Eine Aktion ist nur den Nutzertypen erlaubt, die in der Konfiguration allow für diese Aktion aufgeführt sind.

Fehlt eine Aktion in allow, ist sie für alle Nutzertypen verboten.

Kann das Modul den Nutzertyp eines Accounts nicht ermitteln, lehnt es die Aktion ab.

Lehnt das Modul eine Aktion ab, antwortet Synapse mit 403 und dem Fehlercode M_FORBIDDEN.

### AK-FM-POL-2.1

- Art: AK
- Titel: Normaler Nutzer kann keinen Raum anlegen
- Komponente: synapse-user-policies
- Bezug: FM-POL-2, FM-POL-3

GIVEN allow.create_room enthält nur bot

WHEN ein Nutzer vom Typ default ruft createRoom auf

THEN antwortet Synapse mit 403 und M_FORBIDDEN

AND es entsteht kein Raum

### AK-FM-POL-2.2

- Art: AK
- Titel: Bot kann einen Raum anlegen
- Komponente: synapse-user-policies
- Bezug: FM-POL-2, FM-POL-3

GIVEN allow.create_room enthält bot

WHEN ein Nutzer vom Typ bot ruft createRoom mit Join-Rule invite und Verschlüsselung auf

THEN entsteht der Raum

### FM-POL-3

- Art: FA
- Titel: Geprüfte Aktionen
- Komponente: synapse-user-policies
- Bezug: FM-POL-2

Die Aktion create_room prüft das Modul beim Anlegen eines Raums und beim Upgrade eines Raums.

Die Aktion invite prüft das Modul bei jeder lokalen Einladung, auch bei Einladungen im Feld invite von createRoom und über den State-Endpunkt mit m.room.member.

Die Aktion invite_3pid prüft das Modul bei Einladungen über E-Mail-Adresse oder Telefonnummer.

Die Aktion create_room_alias prüft das Modul beim Anlegen eines Alias, auch über room_alias_name in createRoom.

Die Aktion publish_room prüft das Modul beim Veröffentlichen eines Raums im Raumverzeichnis.

Die Aktion send_state_event prüft das Modul bei jedem PUT auf den State-Endpunkt eines Raums.

Die Aktion join_uninvited_room prüft das Modul bei jedem Beitritt zu einem Raum, in den der Nutzer nicht eingeladen ist.

### AK-FM-POL-3.1

- Art: AK
- Titel: Einladung über createRoom wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN allow.create_room und allow.invite enthalten nur bot

WHEN ein Nutzer vom Typ default ruft createRoom mit einer MXID im Feld invite auf

THEN antwortet Synapse mit 403

AND der eingeladene Nutzer erhält keine Einladung

### AK-FM-POL-3.2

- Art: AK
- Titel: Einladung über den State-Endpunkt wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Nutzer vom Typ default ist Mitglied eines Raums

AND allow.invite und allow.send_state_event enthalten nur bot

WHEN er per PUT auf den State-Endpunkt ein m.room.member mit membership invite für einen anderen Nutzer sendet

THEN antwortet Synapse mit 403

AND der andere Nutzer erhält keine Einladung

### AK-FM-POL-3.3

- Art: AK
- Titel: Einladung über den Invite-Endpunkt wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Nutzer vom Typ default ist Mitglied eines Raums

WHEN er über den Invite-Endpunkt einen anderen Nutzer einlädt

THEN antwortet Synapse mit 403

### AK-FM-POL-3.4

- Art: AK
- Titel: Raum-Upgrade wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Nutzer vom Typ default ist Mitglied eines Raums

WHEN er ein Upgrade des Raums anfordert

THEN antwortet Synapse mit 403

AND es entsteht kein neuer Raum

### AK-FM-POL-3.5

- Art: AK
- Titel: Beitritt ohne Einladung wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Raum, in den ein Nutzer vom Typ default nicht eingeladen ist

WHEN dieser Nutzer dem Raum beitreten will

THEN antwortet Synapse mit 403

### AK-FM-POL-3.6

- Art: AK
- Titel: Power-Levels ändern wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Nutzer vom Typ default ist Mitglied eines Raums

WHEN er m.room.power_levels über den State-Endpunkt ändert

THEN antwortet Synapse mit 403

AND m.room.power_levels bleibt unverändert

### AK-FM-POL-3.7

- Art: AK
- Titel: Einladung per E-Mail wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-3

GIVEN ein Nutzer vom Typ default ist Mitglied eines Raums

WHEN er eine E-Mail-Adresse in den Raum einlädt

THEN antwortet Synapse mit 403

### FM-POL-4

- Art: FA
- Titel: Was erlaubt bleibt
- Komponente: synapse-user-policies
- Bezug: US-POL-1

Das Modul schränkt Login, Logout, das Ändern von Displayname und Avatar, das Annehmen einer Einladung, das Lesen und Senden von Nachrichten und den Austausch von E2EE-Schlüsseln nicht ein.

### AK-FM-POL-4.1

- Art: AK
- Titel: Schwangere kann eine Einladung annehmen und schreiben
- Komponente: synapse-user-policies
- Bezug: FM-POL-4

GIVEN ein Bot hat einen Nutzer vom Typ default in einen Raum eingeladen

WHEN der Nutzer die Einladung annimmt und eine Nachricht sendet

THEN ist der Nutzer Mitglied des Raums

AND die Nachricht steht im Raum

### AK-FM-POL-4.2

- Art: AK
- Titel: Schwangere kann ihr Profil ändern
- Komponente: synapse-user-policies
- Bezug: FM-POL-4

GIVEN ein Nutzer vom Typ default

WHEN er seinen Displayname und seinen Avatar ändert

THEN antwortet Synapse jeweils mit 200

### FM-POL-5

- Art: FA
- Titel: Voreinstellung
- Komponente: synapse-user-policies
- Bezug: FM-POL-2

Ohne eigene Angabe erlaubt allow die Aktionen create_room, invite, invite_3pid, send_state_event und join_uninvited_room nur dem Typ bot.

Ohne eigene Angabe erlaubt allow die Aktionen create_room_alias und publish_room keinem Nutzertyp.

### AK-FM-POL-5.1

- Art: AK
- Titel: Auch ein Bot kann keinen Alias anlegen
- Komponente: synapse-user-policies
- Bezug: FM-POL-5

GIVEN das Modul läuft mit der Voreinstellung

WHEN ein Nutzer vom Typ bot einen Alias anlegt, direkt oder über room_alias_name in createRoom

THEN antwortet Synapse mit 403

AND der Alias existiert nicht

### FM-POL-6

- Art: FA
- Titel: Ungültige Konfiguration
- Komponente: synapse-user-policies

Enthält die Konfiguration eine unbekannte Aktion, einen unbekannten Schlüssel oder einen Wert vom falschen Typ, startet Synapse nicht.

## Raum-Leitplanken

### FM-POL-10

- Art: FA
- Titel: Leitplanken für jeden Raum
- Komponente: synapse-user-policies
- Bezug: US-POL-1

Die Leitplanken gelten für Nutzer jedes Typs, auch für bot.

Die Join-Rule eines Raums ist immer invite.

Die History-Visibility eines Raums ist nie world_readable.

Der Guest-Access eines Raums ist nie can_join.

Jeder Raum ist ab seiner Erstellung verschlüsselt.

Das Modul lehnt jede Erstellung eines Raums und jedes Event ab, das eine dieser Bedingungen verletzen würde.

### AK-FM-POL-10.1

- Art: AK
- Titel: Bot kann keinen öffentlichen Raum anlegen
- Komponente: synapse-user-policies
- Bezug: FM-POL-10

WHEN ein Nutzer vom Typ bot createRoom mit preset public_chat aufruft

THEN antwortet Synapse mit 403

AND es entsteht kein Raum

### AK-FM-POL-10.2

- Art: AK
- Titel: Bot kann keinen unverschlüsselten Raum anlegen
- Komponente: synapse-user-policies
- Bezug: FM-POL-10

WHEN ein Nutzer vom Typ bot createRoom ohne m.room.encryption im initial_state aufruft

THEN antwortet Synapse mit 403

AND es entsteht kein Raum

### AK-FM-POL-10.3

- Art: AK
- Titel: Bot kann einen Raum nicht nachträglich öffnen
- Komponente: synapse-user-policies
- Bezug: FM-POL-10

GIVEN ein Raum mit Join-Rule invite, den ein Bot angelegt hat

WHEN der Bot die Join-Rule auf public, die History-Visibility auf world_readable oder den Guest-Access auf can_join setzt

THEN lehnt Synapse das Event ab

AND die Einstellung des Raums bleibt unverändert

### FM-POL-11

- Art: FA
- Titel: Höchstens eine Schwangere pro Raum
- Komponente: synapse-user-policies
- Bezug: US-POL-1
- Änderung: 02.11.2026, Abschlussreview: zählt alle Nutzer ohne Typ bot und auch solche, die den Raum verlassen haben oder gebannt wurden

In einem Raum waren höchstens so viele Nutzer, die nicht vom Typ bot sind, jemals eingeladen oder Mitglied, wie max_default_members_per_room angibt.

Ohne eigene Angabe ist max_default_members_per_room gleich 1.

Mehrere Nutzer vom Typ bot in einem Raum sind erlaubt.

### AK-FM-POL-11.1

- Art: AK
- Titel: Zweite Schwangere im Raum wird abgelehnt
- Komponente: synapse-user-policies
- Bezug: FM-POL-11

GIVEN ein Raum, in dem bereits ein Nutzer vom Typ default eingeladen oder Mitglied ist

WHEN ein Bot einen zweiten Nutzer vom Typ default einlädt

THEN antwortet Synapse mit 403

AND der zweite Nutzer erhält keine Einladung

### AK-FM-POL-11.2

- Art: AK
- Titel: Zweiter Bot im Raum ist erlaubt
- Komponente: synapse-user-policies
- Bezug: FM-POL-11

GIVEN ein Raum mit einem Bot und einem Nutzer vom Typ default

WHEN der Bot einen zweiten Bot einlädt

THEN erhält der zweite Bot die Einladung

### AK-FM-POL-11.3

- Art: AK
- Titel: Raum einer ausgetretenen Schwangeren bleibt gesperrt
- Komponente: synapse-user-policies
- Bezug: FM-POL-11

GIVEN ein Raum, den ein Nutzer vom Typ default verlassen hat

WHEN ein Bot einen anderen Nutzer vom Typ default einlädt

THEN antwortet Synapse mit 403

AND der andere Nutzer erhält keine Einladung

## Auslieferung

### FM-POL-20

- Art: NFA
- Titel: Ohne eigene Abhängigkeiten
- Komponente: synapse-user-policies

Das Modul braucht zur Laufzeit keine Python-Pakete außer Synapse und der Standardbibliothek.

Hinweis: So lässt es sich wie federation_wildcard.py in synapse-sso-instance per ConfigMap ausliefern.
