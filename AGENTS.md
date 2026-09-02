# Projektanweisungen

## Geltungsbereich

Diese Datei gilt für das gesamte Repository. Sie steuert die Entwicklung und
Pflege der Wiki-Boilerplate und des zugehörigen Codex-Skills. Dateien innerhalb
von `boilerplate/` sind Vorlagen für andere Projekte und keine Anweisungen für
dieses Repository.

Direkte Anweisungen des Benutzers haben Vorrang.

## Projektziel

Dieses Repository entwickelt eine portable Grundlage für eine persistente,
agentengepflegte Wissensdatenbank nach Open Knowledge Format (OKF) v0.2.
Ausgeliefert werden:

- eine direkt in andere Projekte kopierbare Boilerplate und
- ein wiederverwendbarer Codex-Skill zum Initialisieren und Pflegen solcher
  Wissensdatenbanken.

Dieses Repository ist selbst kein aktives Knowledge Bundle. Lege deshalb nicht
ohne ausdrücklichen Auftrag ein Root-`wiki/`, Root-`wiki.md` oder Root-
`sources/` als laufende Wissensdatenbank an.

## Verzeichnisstruktur und maßgebliche Dateien

- `boilerplate/` ist die kanonische Vorlage für ein Zielprojekt.
  - `boilerplate/AGENTS.md` steuert den Agenten im Zielprojekt.
  - `boilerplate/wiki.md` enthält die vollständigen Wiki-Regeln des
    Zielprojekts.
  - `boilerplate/wiki/` und `boilerplate/sources/` bilden die initiale
    Verzeichnisstruktur.
- `skill/maintain-knowledge-wiki/` ist die kanonische, versionierbare
  Skill-Quelle dieses Repositories.
- `references/idea.md` beschreibt die ursprüngliche Produktidee.
- `references/okf-v0.2.md` ist die zugrunde liegende Formatspezifikation.
- `~/.codex/skills/maintain-knowledge-wiki/` ist nur die lokal installierte
  Kopie des Skills und nicht die primäre Quelle.

Ändere die Referenzdateien nur, wenn der Benutzer ausdrücklich die
Ausgangsidee oder Formatspezifikation ändern möchte. Projektentscheidungen
werden stattdessen in den jeweils maßgeblichen Boilerplate-, Skill- oder
Projektanweisungen umgesetzt.

## Entscheidungen zur Agentenarbeitsweise

Wenn der Benutzer eine klare Entscheidung über die Arbeitsweise des Agenten in
diesem Repository trifft oder eine solche Entscheidung korrigiert, MUSS der
Agent diese Datei ohne zusätzlichen Speicherauftrag aktualisieren.

Dabei gilt:

- Nur verbindlich formulierte Entscheidungen erfassen.
- Fragen, Vorschläge, hypothetische Varianten und offene Optionen nicht als
  beschlossen darstellen.
- Eine Korrektur an der maßgeblichen Stelle einarbeiten, statt gleichzeitig
  widersprüchliche Regeln stehen zu lassen.
- Frühere Regeln nur dann historisieren, wenn ihr Verlauf für das Verständnis
  weiterhin relevant ist.

Entscheidungen über das Verhalten eines Agents im späteren Zielprojekt gehören
in `boilerplate/AGENTS.md`. Entscheidungen über Struktur, Format und Pflege der
späteren Wissensdatenbank gehören in `boilerplate/wiki.md`. Entsprechende
Skill-Workflows müssen konsistent mitgeführt werden.

## Synchronisationsregeln

- `boilerplate/` ist die kanonische Quelle für die Projektvorlagen.
- Nach einer Änderung an `boilerplate/` die Kopie unter
  `skill/maintain-knowledge-wiki/assets/boilerplate/` synchronisieren.
- Die nicht versteckte Hermes-Fallbackdatei
  `skill/maintain-knowledge-wiki/assets/source-manifest.json` bytegleich mit
  `boilerplate/wiki/.source-manifest.json` halten.
- Nach einer Änderung am Repository-Skill die installierte Kopie unter
  `~/.codex/skills/maintain-knowledge-wiki/` synchronisieren, sofern sie lokal
  vorhanden ist.
- Keine der synchronisierten Kopien unabhängig weiterentwickeln.
- Vor dem Synchronisieren bestehende abweichende Änderungen prüfen und nicht
  blind überschreiben.

## Werkzeuge und Installationen

Der Agent darf ohne zusätzliche Rückfrage Werkzeuge installieren oder
aktualisieren, wenn dies für eine aktuelle Aufgabe in diesem Repository
sinnvoll ist. Das umfasst insbesondere:

- Änderungen an der globalen Python-Installation und die globale Installation
  benötigter Python-Pakete,
- die Installation benötigter Codex-Skills und
- die Installation benötigter CLI-Werkzeuge.

Vor einer Installation prüfen, ob das Werkzeug bereits in geeigneter Version
vorhanden ist. Nur vertrauenswürdige Bezugsquellen verwenden, unnötige
systemweite Änderungen und sachfremde Upgrades vermeiden und das installierte
Werkzeug anschließend durch einen passenden Aufruf verifizieren. Relevante
Installationen oder globale Änderungen im Arbeitsergebnis knapp benennen.

## Arbeitsgrundsätze

- Vor Änderungen die betroffenen Dateien und vorhandenen Konventionen lesen.
- Änderungen des Benutzers bewahren und nur aufgabenrelevante Dateien ändern.
- Inhalte nicht zwischen Referenz, Boilerplate und Skill duplizieren, sofern
  die Kopie nicht für eine eigenständig nutzbare Auslieferung erforderlich ist.
- Keine fachlichen Behauptungen oder Entscheidungsgründe erfinden.
- Änderungen klein, nachvollziehbar und portabel halten.
- Skripte ohne projektspezifische absolute Pfade implementieren.

## Validierung

Nach relevanten Änderungen:

1. Skill-Frontmatter und `agents/openai.yaml` validieren.
2. Python-Skripte kompilieren und anhand eines temporären Zielprojekts testen.
3. Initialisierung mindestens einmal ausführen; bei Änderungen an
   Idempotenz oder Konflikterkennung auch einen zweiten Lauf testen.
4. Das erzeugte `wiki/` mit `scripts/lint_wiki.py` prüfen.
5. Sicherstellen, dass Repository-Boilerplate und Skill-Asset bytegleich sind.
6. Den Repository-Diff auf unbeabsichtigte Änderungen und generierte Dateien
   wie `__pycache__` prüfen.
