# Maintain Knowledge Wiki

Eine portable Boilerplate mit Agent-Skill für persistente, agentengepflegte
Markdown-Wissensdatenbanken nach Open Knowledge Format (OKF) v0.3.
Der Skill unterstützt auch bestehende OKF-v0.2-Wikis.

Der Agent arbeitet Wissen aus Projektgesprächen automatisch in thematische
Markdown-Dateien ein. Im Wiki findest du eine knappe Übersicht und Links zu
den Details. Entscheidungen und ihre Änderungen bleiben nachvollziehbar.

**Skill-Version 0.7.4**

## Funktionsumfang

- Wiederverwendbarer Agent-Skill mit deterministischen Skripten zur
  Initialisierung und Prüfung
- Projekt-Boilerplate mit Agentenanweisungen, Wiki-Regeln und
  initialer OKF-Verzeichnisstruktur
- Quellenverwaltung mit Hashes und expliziten Verarbeitungszuständen
- Themenbezogene Wissenssammlung mit Inhaltsverzeichnissen, Ideen, Entwürfen,
  offenen Fragen und fachlichen Details aus mehreren Gesprächen
- Automatische, dauerhafte Erfassung von Projektentscheidungen und späteren
  Korrekturen ohne zusätzlichen Speicherauftrag
- Konventionen für Provenienz, Verifikation, Lebenszyklus, Indizes und Links
- Schutz vor unbeabsichtigtem Überschreiben von Projektdateien oder Löschen von
  Quellen ohne nachgewiesene semantische Abdeckung
- Schreibschutz für Agentenkonfigurationen und vergleichbare persistente
  Steuerdateien bei gewöhnlicher Wiki-Arbeit

## Skill installieren

Installiere den Ordner `skill/maintain-knowledge-wiki/` mit dem Skill-Installer
deines Agenten oder kopiere ihn vollständig in dessen Skill-Verzeichnis.
Der Agent braucht Zugriff auf das Zielprojekt und Python ab 3.9. Für den Linter
und die Migration installiere `ruamel.yaml>=0.18.16,<0.19` in deiner
Python-Umgebung oder starte den jeweiligen Befehl mit `uv run --script`.
Eine installierte Kopie kannst du durch einen neueren Stand des Ordners ersetzen.

### Codex

Nutze in Codex den eingebauten Skill-Installer.

```text
Nutze $skill-installer, um den Skill aus diesem Repository zu installieren:
https://github.com/DataJockey13/maintain-knowledge-wiki/tree/main/skill/maintain-knowledge-wiki
```

### Claude Code

Kopiere den Skill in das persönliche Skill-Verzeichnis. Projektbezogene
Installationen liegen im Zielprojekt unter `.claude/skills/`.
[Claude-Code-Dokumentation](https://code.claude.com/docs/en/skills)

```bash
git clone https://github.com/DataJockey13/maintain-knowledge-wiki.git
mkdir -p "$HOME/.claude/skills"
cp -R maintain-knowledge-wiki/skill/maintain-knowledge-wiki "$HOME/.claude/skills/"
```

### Hermes Agent

Der Skill-Installer kann den Ordner direkt aus dem GitHub-Repository laden.
[Hermes-Dokumentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)

```bash
hermes skills install DataJockey13/maintain-knowledge-wiki/skill/maintain-knowledge-wiki
```

### Entwicklungsinstallation

Für die Arbeit am Skill kannst du den geklonten Skill-Ordner in einem
Skill-Verzeichnis verlinken, sofern dein Agent symbolische Links unterstützt.
`git pull` aktualisiert dann den verlinkten Arbeitsstand.

## Verwendung

Öffne das Zielprojekt mit deinem Agenten und bitte ihn, mit dem Skill
`maintain-knowledge-wiki` eine Wissensdatenbank zu initialisieren. Der genaue
Aufruf hängt vom Agenten ab.

### Beispiele für den Aufruf

**Codex**

```text
Nutze $maintain-knowledge-wiki, um in diesem Projekt eine Wissensdatenbank zu initialisieren.
```

**Claude Code**

```text
/maintain-knowledge-wiki Initialisiere eine Wissensdatenbank in diesem Projekt.
```

**Hermes Agent**

```text
/maintain-knowledge-wiki Initialisiere eine Wissensdatenbank in diesem Projekt.
```

### Mit dem Wiki arbeiten

In einem eingerichteten Projekt mit den aktuellen Regeln pflegt der Agent
das Wissen während der Gespräche ohne zusätzlichen Speicherauftrag.

| Wo du nachschlägst | Was du dort findest |
|---|---|
| `wiki/index.md` | Überblick, Zusammenhänge und Links zu den Einzelheiten |
| `sources/knowledge/index.md` | Fachliche Details nach Themen, einschließlich Ideen, Entwürfen, offenen Fragen und verworfenen Varianten |
| `sources/decisions/` | Was du entschieden oder geändert hast, mit Gründen, Geltungsbereich und Folgen |
| `sources/decisions/log.md` | Kurzes chronologisches Entscheidungsprotokoll |

Wenn du einen Export als Idee beschreibst, hält der Agent die Einzelheiten
und offenen Fragen beim Thema Export fest. Legst du später das Format fest,
arbeitet er es dort ein und dokumentiert den Beschluss zusätzlich unter
`sources/decisions/`. Eine ungeklärte Aufbewahrungsfrist bleibt offen.
Der Agent gleicht das Ergebnis mit dem Gespräch ab und aktualisiert Wiki,
Verweise und Manifest im selben Arbeitsgang.

Reine Auskünfte ändern keine Projektdateien. Der Skill archiviert keine Chats.
Die automatische Pflege erledigt der jeweils arbeitende Agent anhand des
verfügbaren Gesprächskontexts. Die Skripte prüfen Dateien und Verweise.
Ob alle fachlichen Details erfasst wurden, erfordert einen inhaltlichen
Abgleich.

Lege nach der Initialisierung die Ausgangsmaterialien unter `sources/` ab.
Die folgenden Aufträge kannst du deinem Agenten unabhängig von der
Aufrufsyntax geben.

```text
Lies mit maintain-knowledge-wiki alle ausstehenden Quellen ein.
Halte diese Projektentscheidung im Wiki fest.
Beantworte diese Frage anhand des Wikis und nenne die verwendeten Seiten.
Prüfe das Wiki auf veraltete Inhalte und defekte Links.
```

Das initialisierte Zielprojekt enthält standardmäßig:

```text
wiki.md
sources/
  knowledge/
    index.md
  decisions/
wiki/
  .source-manifest.json
  index.md
  log.md
```

Bei der Initialisierung prüft der Skill vorhandene `AGENTS.md` und `CLAUDE.md`,
auch unter `.claude/CLAUDE.md`. Fehlt der Wiki-Hinweis, ergänzt er automatisch
einen kurzen Abschnitt mit Links zu `wiki.md` und `wiki/index.md`. Bestehende
Anweisungen bleiben erhalten. Importiert `CLAUDE.md` bereits eine `AGENTS.md`
mit Wiki-Hinweis, genügt dieser Verweis für Claude Code.

Gibt es keine dieser Projektanweisungen, installiert der Skill die mitgelieferte
`AGENTS.md`. Mit `--skip-agent-config` lässt er das Anlegen und Ergänzen von
Projektanweisungen aus. `--force` erlaubt nur das Überschreiben abweichender
Wiki-Boilerplate-Dateien. Bestehende Quelldateien wie ein bereits bearbeiteter
Wissensindex bleiben geschützt.

## Einmaliges Migrationsangebot

Beim ersten Zugriff auf ein bestehendes Wiki in einem Chat prüft der Skill
das OKF-Format, die Projektregeln und den Wissensindex. Er bietet dir jeden
noch ausstehenden Schritt **einmal pro Projekt** an. Wenn beides fehlt,
fasst er die Schritte in einer Frage zusammen.

| Aktueller Stand | Migrationsangebot |
|---|---|
| OKF 0.2 und ältere Wissensverwaltung | Zuerst OKF 0.3, danach Skill 0.7 mit Wissensrekonstruktion |
| OKF 0.3 und ältere Wissensverwaltung | Skill 0.7 mit Wissensrekonstruktion |
| OKF 0.2 und bereits Skill 0.7 | Nur OKF 0.3, ohne Chat-Zugriff |
| OKF 0.3 und Skill 0.7 | Keines |

Bei einer älteren Standardvorlage kann die Frage so aussehen.

> Soll ich die Pfade und `wiki.md` auf OKF 0.3 umstellen, danach für Skill
> 0.7 in `wiki.md` und `AGENTS.md` die automatische Pflege von Gesprächswissen,
> Ideen und offenen Fragen unter `sources/knowledge/` erlauben und das Wissen
> aus zugänglichen Projektchats, Wiki und Entscheidungen zusammenführen?

Ein „Ja“ zu diesem konkreten Angebot genügt. Bis dahin bearbeitet der Agent
deine Aufgabe nach den bisherigen Regeln. Bei eigenen Regeln prüft er, welche
Dateien tatsächlich eine Anpassung benötigen. Patch-Updates und ältere
Verarbeitungsstände einzelner Quellen lösen allein kein Angebot aus.

Wenn du ablehnst oder die Frage offenlässt, kannst du die Migration später
jederzeit selbst starten. Der Skill merkt sich das Angebot lokal im
Benutzerkonto. Dafür legt er eine leere Datei mit einem Hash als Namen unter
`$XDG_STATE_HOME/maintain-knowledge-wiki/offers/` im Unterordner für das
jeweilige Ziel an. Ein gemeinsames Angebot zählt für beide Schritte.
Frühere Hinweise auf Skill 0.7 lassen das neue OKF-Angebot offen.
Ohne gesetztes `XDG_STATE_HOME` verwendet er `~/.local/state/` als Basis.
Verknüpfte Git-Arbeitskopien desselben Projekts teilen sich den Hinweis.
Auf einem anderen Rechner oder nach dem Löschen des lokalen Vermerks kann
die Frage erneut erscheinen. Darf der Skill keinen Vermerk anlegen, entfällt
die automatische Nachfrage.

Die Prüfung selbst ändert keine Dateien und liest keine Chats. Du kannst
sie auch separat ausführen, ohne das Angebot als gezeigt zu markieren.

```bash
python3 -B <skill-verzeichnis>/scripts/check_migration.py <projektverzeichnis>
```

## Bestehendes Projekt auf OKF 0.3 und Skill 0.7 umstellen

> Aktualisiere mein Wiki auf die neueste Version und migriere mein Projekt.

Ab Skill 0.7.4 startet dieser Auftrag die vollständige Migration.
Der Agent überspringt technische Schritte, die bereits erledigt sind.

1. **OKF 0.3** – Der Agent prüft und konvertiert die bisherigen OKF-0.2-Pfade
   und aktualisiert die Formatangabe im Wiki-Index.
2. **Skill 0.7** – Er richtet die thematische Wissensverwaltung mit
   `sources/knowledge/` und den Verweisen im Wiki ein.
3. **Vorhandenes Wissen** – Er gleicht zugängliche aktive und archivierte
   Projektchats mit Wiki, Entscheidungen und vorhandenen Themenseiten ab.
   Du musst die Chats weder einzeln benennen noch vorher exportieren.

Falls für geschützte Regeldateien noch eine Freigabe fehlt, fragt der Agent
für die betroffenen Dateien und Änderungen gemeinsam nach. Ein reines
Update des installierten Skills ändert keine Projekte.

Für eine **Vorschau** genügt die Bitte „Prüfe mit
`$maintain-knowledge-wiki` die Migration auf Skill 0.7, ohne Dateien zu ändern.“

Für die **Umstellung inklusive vorhandener Inhalte** kannst du in einem
Projekt mit `AGENTS.md` und `wiki.md` diesen Auftrag verwenden.

> Migriere dieses Projekt mit `$maintain-knowledge-wiki` auf die aktuelle
> Version. Stelle die Formatregeln in `wiki.md` auf OKF 0.3 um.
> Ergänze in `wiki.md` und `AGENTS.md` die automatische Pflege von
> Gesprächswissen einschließlich Ideen, Entwürfen und offenen Fragen unter
> `sources/knowledge/`. Erhalte die übrigen Projektregeln.

### Wie der Agent vorhandenes Wissen rekonstruiert

Der Agent gleicht die Gespräche mit dem Wiki, den Entscheidungen samt
Verlauf und den vorhandenen Themenseiten ab. Er sucht auch nach Themen,
die im Wiki bisher fehlen. Bei einem „Genau so“ prüft er, welchem Vorschlag
du zugestimmt hast und ob du später einzelne Punkte korrigiert hast.
So bleiben etwa Ausnahmen erhalten, wenn du nur eine Frist geändert hast.

Der Agent arbeitet Details mit Herkunftsangaben in `sources/knowledge/` ein,
ohne Gesprächsprotokolle abzulegen. Ideen, Entwürfe und offene Fragen bleiben
als solche erkennbar. Er ergänzt fehlende belegte Beschlüsse in
`sources/decisions/`, vermeidet doppelte Einträge und verlinkt die Details
im kompakten Wiki.

Wie weit der Agent zurückgehen kann, hängt vom Zugriff auf die
Gesprächshistorie ab. Er nutzt auch vorhandene Chatquellen im Projekt.
Fehlt der Zugriff, arbeitet er mit dem verfügbaren Material weiter.
Anschließend nennt er die geprüften Gespräche, verbleibende Widersprüche
und Lücken sowie bei Bedarf den Einstieg für die Fortsetzung.

Dasselbe Verfahren gilt, wenn du bei der Initialisierung schon vorhandenes
Projektwissen einarbeiten lässt. Auch in einem bereits auf 0.7 umgestellten
Projekt kannst du die inhaltliche Migration nachholen oder wiederholen.

> Rekonstruiere mit `$maintain-knowledge-wiki` das vorhandene Projektwissen
> für V5. Lass die Steuerdateien unverändert.

Mit „ohne Chats“ beschränkst du die Übernahme auf die übrigen Quellen.
Bei „nur die Struktur einrichten“ und in der Vorschau liest der Agent keine
alten Gespräche. Du kannst die Übernahme auch auf ein Thema, eine Version
oder einen Zeitraum eingrenzen.

### Technische Umstellung per Kommandozeile

Das Python-Skript richtet die Struktur ein. Den Zugriff auf Projektchats und
den inhaltlichen Abgleich übernimmt der Agent. Die schreibfreie Vorschau
zeigt die betroffenen Dateien und benötigten Optionen.

```bash
python3 -B <skill-verzeichnis>/scripts/migrate_knowledge.py <projektverzeichnis>
```

Bei unveränderten Vorlagen aus 0.5.0 oder 0.6.x kannst du beide
Regeldateien für die erforderlichen Schritte freigeben.

```bash
python3 -B <skill-verzeichnis>/scripts/migrate_knowledge.py <projektverzeichnis> \
  --apply --update-wiki-md --update-agents-md
```

- Verwende nur die für das Projekt erforderlichen Optionen. Ohne die
  benötigten Freigaben bricht `--apply` vor der ersten Änderung ab.
- Die technische Migration prüft beide Schritte vorab und führt sie unter
  einer gemeinsamen Sperre aus. Bei einem Schreibfehler nimmt das Skript
  eigene Änderungen beider Schritte zurück. Mit `--keep-okf` kannst du
  ausdrücklich beim bisherigen Format bleiben.
- Eigene Regeln bleiben erhalten. Prüfe beispielsweise eine angepasste
  `AGENTS.md` auf widersprüchliche Schreibregeln und passe sie bei Bedarf
  gezielt an. Bestätige die Kompatibilität mit Zielformat und
  Wissensverwaltung danach mit `--reviewed AGENTS.md`.
  Wiederhole die Option für jede weitere geprüfte Datei, etwa `CLAUDE.md`.
- Das Skript ergänzt den Wissensindex und den Link im bestehenden Wiki,
  vermerkt die Umstellung im Wiki-Log und registriert einen neu angelegten
  leeren Index im Manifest. Vorhandene Themen, Entscheidungen und deren
  Verarbeitungsstände bleiben erhalten. Ein erneuter Lauf ist möglich.
- Prüfe anschließend den Diff und führe `lint_wiki.py <projektverzeichnis>/wiki`
  aus. Die inhaltliche Übernahme übernimmt der Agent anhand des Auftrags oben.

## Sicherheitsmodell seit 0.5.0

Projektanweisungen und `wiki.md` werden vollständig gelesen und für die
aktuelle Aufgabe befolgt, bleiben während gewöhnlicher Wiki-Arbeit aber
schreibgeschützt. Der Agent pflegt `sources/knowledge/` und
`sources/decisions/` nach den Projektregeln. Gewöhnliche Rohquellen bleiben
unverändert. Aus neuem Projektwissen wird
keine Änderung an `AGENTS.md`, `CLAUDE.md`, anderen Agentenkonfigurationen oder
vergleichbaren persistenten Steuerdateien abgeleitet. Für Änderungen außerhalb
der Initialisierung ist ein ausdrücklicher Benutzerauftrag nötig, der die genaue
Datei und konkrete Änderung benennt.

Zur beauftragten Initialisierung gehört der kurze Wiki-Hinweis in vorhandenen
Projektanweisungen oder das Anlegen der mitgelieferten `AGENTS.md`.

## Nur das Wiki-Format von OKF 0.2 auf 0.3 umstellen

Für eine reine Formatmigration bleibt die bisherige Wissensverwaltung
erhalten. Die Vorschau liest die Formatversion aus `wiki/index.md`.

```bash
python3 -B <skill-verzeichnis>/scripts/migrate_wiki.py <projektverzeichnis>
```

Bei einem 0.2-Pfad wie `references/quelle.md` in den Metadaten hat das
vorhandene Ziel ab `wiki/` Vorrang. Die Migration ergänzt in diesem Fall den
führenden `/`. Die Vorschau zeigt diese Änderungen und meldet fehlende Ziele.
Prüfe die Liste und führe den Befehl mit `--apply` aus, wenn du migrieren
möchtest. Die alte Standardvorlage von `wiki.md` erhält die Formatregeln für
OKF 0.3. Eigene Regeln in `wiki.md` prüfst du zuerst auf Kompatibilität mit
OKF 0.3 und gibst anschließend `--policy-reviewed` an.
Die Migration trägt `0.3` im Root-Index ein und schreibt Datum und
Skill-Version in das Wiki-Log.

## Repository-Struktur

```text
boilerplate/                    Kanonische Vorlage für das Zielprojekt
references/                     Produktidee und OKF-Spezifikationen
skill/maintain-knowledge-wiki/  Installierbarer Agent-Skill
```

`boilerplate/` ist die kanonische Vorlage. Die synchronisierte Kopie unter
`skill/maintain-knowledge-wiki/assets/boilerplate/` macht den installierten
Skill eigenständig nutzbar.

Dieses Repository entwickelt die Boilerplate und den Skill. Es ist selbst
keine aktive Wissensdatenbank.

## Entwicklung und Prüfung

Bei Änderungen an Boilerplate oder Skill:

1. Die kanonische Boilerplate und das verpackte Skill-Asset bytegleich halten.
2. Das Frontmatter von `SKILL.md` und `agents/openai.yaml` validieren.
3. Die Python-Skripte kompilieren und in einem temporären Zielprojekt testen.
4. Initialisierung, Quellenmanifest und Wiki-Prüfung ausführen.
5. Den abschließenden Git-Diff auf unbeabsichtigte oder generierte Dateien
   prüfen.

Die projektspezifischen Beitrags- und Synchronisationsregeln stehen in
[`AGENTS.md`](AGENTS.md).

## Lizenzen und Quellen

- **Skill und Boilerplate.** Die eigenen Projektbestandteile stehen unter der
  MIT-Lizenz. Der Lizenztext liegt im Repository und im installierbaren Skill.
  [MIT-Lizenz im Repository](LICENSE) · [MIT-Lizenz im Skill](skill/maintain-knowledge-wiki/references/LICENSE-MIT.txt)
- **Open Knowledge Format v0.3.** Die Spezifikation stammt aus dem eigenständigen
  OKF-Repository und wird unter Apache-2.0 mitgeliefert. [Originalspezifikation](https://github.com/open-knowledge-format/open-knowledge-format/blob/527e81aff55992be21507e97004286789126f88c/SPEC.md) · [Apache-2.0-Lizenztext](skill/maintain-knowledge-wiki/references/LICENSE-OKF.md)
- **Open Knowledge Format v0.2.** Die mitgelieferte Spezifikation stammt aus
  Googles Knowledge Catalog und steht unter Apache-2.0. Das Repository und der
  installierbare Skill enthalten den vollständigen Lizenztext. Die hiesige
  Fassung entfernt vereinzelte Leerzeichen am Zeilenende. [Originalspezifikation](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/3fcbb9f828c2f23d109c855ee403c3a4c81f3a96/okf/SPEC.md) · [Apache-2.0-Lizenztext](skill/maintain-knowledge-wiki/references/LICENSE-OKF.md)
- **LLM Wiki von Andrej Karpathy.** Der Gist ist die Inspiration für das
  Projekt. Im Original ist für den Text keine ausdrückliche Lizenz angegeben.
  [Lokale Referenz](references/idea.md) · [Original-Gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
