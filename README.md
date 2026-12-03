# Maintain Knowledge Wiki

Eine portable Boilerplate mit Codex-Skill für persistente, agentengepflegte
Markdown-Wissensdatenbanken nach Open Knowledge Format (OKF) v0.2.

Der Skill stellt Codex einen wiederholbaren Arbeitsablauf bereit, um
Projektquellen und Entscheidungen in ein vernetztes Wiki mit nachvollziehbarer
Provenienz zu überführen. Er kann eine neue Wissensdatenbank initialisieren,
Quellen einlesen, Entscheidungen festhalten, Fragen anhand des gesammelten
Wissens beantworten, semantisch redundante Quellen entfernen und das Ergebnis
prüfen.

Aktuelle Skill-Version: **0.4.1**

## Funktionsumfang

- Wiederverwendbarer Codex-Skill mit deterministischen Skripten zur
  Initialisierung und Prüfung
- Projekt-Boilerplate mit Agentenanweisungen, Wiki-Regeln und initialer
  OKF-Verzeichnisstruktur
- Quellenverwaltung mit Hashes und expliziten Verarbeitungszuständen
- Automatische, dauerhafte Erfassung von Projektentscheidungen und späteren
  Korrekturen ohne zusätzlichen Speicherauftrag
- Konventionen für Provenienz, Verifikation, Lebenszyklus, Indizes und Links
- Schutz vor unbeabsichtigtem Überschreiben von Projektdateien oder Löschen von
  Quellen ohne nachgewiesene semantische Abdeckung

## Codex-Skill installieren

Bitte Codex, den Skill aus diesem Repository zu installieren:

```text
Nutze $skill-installer, um den Skill aus diesem Repository zu installieren:
https://github.com/DataJockey13/maintain-knowledge-wiki/tree/main/skill/maintain-knowledge-wiki
```

Der Installer kopiert einen Stand des Skills in das lokale Skill-Verzeichnis
des aktuellen Benutzers. Die Installation wird nicht automatisch aktualisiert,
wenn sich dieses Repository ändert. Für eine neuere Version muss die lokale
Kopie bewusst ersetzt oder neu installiert werden.

Für eine Entwicklungsinstallation, die sich mit `git pull` aktualisieren
lässt, kann das Repository geklont und der Skill in das benutzerspezifische
Verzeichnis eingebunden werden:

```bash
git clone https://github.com/DataJockey13/maintain-knowledge-wiki.git
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/maintain-knowledge-wiki/skill/maintain-knowledge-wiki" \
  "$HOME/.agents/skills/maintain-knowledge-wiki"
```

Codex erkennt neue und lokal geänderte Skills normalerweise automatisch. Falls
der Skill nicht erscheint, sollte Codex neu gestartet werden.

## Hermes-Skill installieren

Mit Hermes Agent v0.20.6 lässt sich der Skill direkt aus dem GitHub-Unterpfad
installieren:

```bash
hermes skills install DataJockey13/maintain-knowledge-wiki/skill/maintain-knowledge-wiki
```

## Verwendung

Der Skill kann in Codex ausdrücklich aufgerufen werden:

```text
Nutze $maintain-knowledge-wiki, um in diesem Projekt eine Wissensdatenbank zu initialisieren.
```

Sobald die Wissensdatenbank eingerichtet ist, hält der Agent klar getroffene
oder korrigierte Projektentscheidungen automatisch dauerhaft fest. Der
Benutzer muss dafür keinen zusätzlichen Auftrag zum Speichern oder
Protokollieren geben. Fragen, Vorschläge, hypothetische Varianten und noch
offene Optionen gelten dagegen nicht als beschlossene Entscheidungen.

Nach der Initialisierung werden die Ausgangsmaterialien unter `sources/`
abgelegt und anschließend von Codex eingelesen. Weitere Beispielaufträge:

```text
Nutze $maintain-knowledge-wiki, um alle ausstehenden Quellen einzulesen.
Nutze $maintain-knowledge-wiki, um diese Projektentscheidung festzuhalten.
Nutze $maintain-knowledge-wiki, um diese Frage anhand des Wikis zu beantworten.
Nutze $maintain-knowledge-wiki, um das Wiki zu prüfen und zu pflegen.
```

Das initialisierte Zielprojekt enthält standardmäßig:

```text
AGENTS.md
wiki.md
sources/
  decisions/
wiki/
  .source-manifest.json
  index.md
  log.md
```

Bei der Initialisierung wird die mitgelieferte `AGENTS.md` angelegt, wenn sie
im Zielprojekt fehlt. Wer sie auslassen möchte, etwa über einen Hermes-Dialog,
kann den Skill mit der Initialisierung ohne `AGENTS.md` beauftragen. Das
Initialisierungsskript verwendet dafür `--skip-agent-config`.

Eine vorhandene `AGENTS.md` bleibt erhalten. In diesem Fall richtet der Skill
das Wiki weiter ein und meldet, dass er die vorhandene Datei beibehalten hat.
`--force` erlaubt nur das Überschreiben abweichender Wiki-Boilerplate-Dateien.

Damit der Agent das Wiki bei Projektarbeit findet, prüft der Skill den Verweis
in der maßgeblichen Projektanweisung. Für Codex ist das in der Regel `AGENTS.md`,
für Claude Code bei vorhandener `CLAUDE.md` diese Datei. Fehlt der Verweis,
schlägt der Skill einen kurzen Hinweis auf `wiki.md` und `wiki/index.md` vor.
Auf ausdrücklichen Auftrag ergänzt er ihn in der benannten Datei. Ein vorhandener
Import aus `CLAUDE.md`, der die Wiki-Anweisung bereits einbindet, genügt.

## Repository-Struktur

```text
boilerplate/                    Kanonische Vorlage für das Zielprojekt
references/                     Produktidee und OKF-v0.2-Spezifikation
skill/maintain-knowledge-wiki/  Installierbarer Codex-Skill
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

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE). Der Skill darf verwendet,
kopiert, verändert und weitergegeben werden, sofern der Copyright- und
Lizenzhinweis erhalten bleibt.
