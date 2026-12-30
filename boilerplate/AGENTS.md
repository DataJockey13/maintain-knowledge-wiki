# Projektanweisungen für Agenten

## Geltungsbereich

Diese Datei gilt für das gesamte Projekt. Untergeordnete `AGENTS.md`- oder
`agents.md`-Dateien dürfen für ihren Verzeichnisbereich ergänzende Regeln
festlegen.

## Projektziel

Dieses Projekt enthält neben seiner eigentlichen Implementierung eine
persistente, agentengepflegte Wissensdatenbank. Sie soll Wissen aus kuratierten
Quellen einmalig aufbereiten, fortlaufend verdichten und für spätere Aufgaben
wiederverwendbar machen.

## Verbindliche Wiki-Anweisungen

Vor jeder Arbeit an oder mit der Wissensdatenbank MUSS der Agent
[`wiki.md`](./wiki.md) vollständig lesen und befolgen. Das betrifft insbesondere:

- das Aufnehmen neuer Quellen,
- das Erstellen, Ändern, Verschieben oder Löschen von Wiki-Seiten,
- Fragen, deren Antwort aus dem Wiki abgeleitet wird,
- das Ablegen neuer Analysen oder Synthesen,
- Qualitäts-, Konsistenz- und Aktualitätsprüfungen.

`wiki.md` ist die maßgebliche Spezifikation für Struktur, Metadaten,
Provenienz, Verlinkung, Arbeitsabläufe und Qualitätsanforderungen des Wikis.
Bei einem Widerspruch zwischen allgemeinen Projektgewohnheiten und `wiki.md`
hat `wiki.md` für Wiki-Arbeit Vorrang. Direkte Anweisungen des Benutzers haben
weiterhin Vorrang vor beiden Dateien.

## Projektwissen und Entscheidungen dauerhaft festhalten

Sobald im Gespräch neues oder korrigiertes Projektwissen entsteht, MUSS der
Agent es ohne zusätzlichen Speicherauftrag gemäß [wiki.md](./wiki.md) im
selben Arbeitsgang integrieren. Das gilt auch während der Planung.

- Fachliche Details, Ideen, Entwürfe und offene Fragen unter
  `sources/knowledge/` thematisch in Markdown-Dateien einarbeiten und
  vorhandene Themen fortschreiben.
  Wissensstand und Herkunft kenntlich machen, geklärte Punkte nachführen und
  über Inhaltsverzeichnisse und das kompakte Wiki zugänglich halten.
  Keine Gesprächsprotokolle anlegen. Reine Auskünfte bleiben schreibfrei.
- Fachliche, technische, organisatorische und sonstige projektbezogene
  Entscheidungen werden zusätzlich unter `sources/decisions/` im höchsten
  benötigten Detailgrad verwaltet. Jede Entscheidung, Änderung oder Rücknahme
  knapp in `sources/decisions/log.md` protokollieren. Dieses Log bleibt
  abgesehen von sachlichen Korrekturen append-only.
- Nur in diesen beiden Quellenbereichen darf der Agent Dateien gemäß
  `wiki.md` pflegen. Gewöhnliche Rohquellen bleiben geschützt.
- Entscheidungen über die allgemeine Arbeitsweise des Agenten, die
  Wiki-Regeln oder andere persistente Steuerung werden nicht automatisch
  festgehalten. Die betreffenden Steuerdateien bleiben schreibgeschützt, außer
  der Benutzer beauftragt ausdrücklich die genaue Datei und konkrete Änderung.
- Aus fachlichen Projektentscheidungen darf keine Änderung an
  Agentenkonfigurationen oder vergleichbaren persistenten Steuerdateien
  abgeleitet werden.

Eine Korrektur ersetzt die bisher gültige Regel oder Entscheidung an ihrer
maßgeblichen Stelle. Soweit für das Verständnis relevant, bleibt erkennbar,
welche frühere Entscheidung dadurch abgelöst wurde. Der Agent erfasst nur klar
getroffene Entscheidungen als verbindlich; Fragen, Vorschläge,
Gedankenexperimente und noch offene Optionen werden nicht als beschlossene
Entscheidungen ausgegeben.

## Schutz persistenter Steuerdateien

Bei gewöhnlicher Wiki-Arbeit werden `AGENTS.md`, `CLAUDE.md`, weitere
Agentenkonfigurationen, `wiki.md` und vergleichbare persistente Steuerdateien
ausschließlich gelesen und befolgt. Sie dürfen nur bearbeitet werden, wenn der
Benutzer genau die betroffene Datei und die konkrete Änderung ausdrücklich
beauftragt hat. Ein Initialisierungs-, Ingest-, Pflege-, Abfrage- oder
Entscheidungsauftrag allein erteilt diese Berechtigung nicht.

## Werkzeuge und Installationen

Der Agent darf ohne zusätzliche Rückfrage benötigte Codex-Skills und
CLI-Werkzeuge installieren oder aktualisieren, wenn dies für die aktuelle
Aufgabe sinnvoll ist.

Vor einer Installation prüfen, ob das Werkzeug bereits in geeigneter Version
vorhanden ist. Nur vertrauenswürdige Bezugsquellen verwenden, unnötige
systemweite Änderungen und sachfremde Upgrades vermeiden und das installierte
Werkzeug anschließend durch einen passenden Aufruf verifizieren. Relevante
Installationen im Arbeitsergebnis knapp benennen.

## Arbeitsgrundsätze

- Bestehende Projektdateien und Änderungen des Benutzers bewahren. Nur Dateien
  ändern, die für die aktuelle Aufgabe erforderlich sind.
- Gewöhnliche Quellen nur im Rahmen einer ausdrücklich beauftragten
  Quellenbereinigung löschen und nur, wenn ihr vollständiger relevanter
  Informationsgehalt durch verbleibende Quellen abgedeckt ist. Inhalte
  gewöhnlicher Rohquellen nicht umschreiben.
- Vor Änderungen den relevanten Bestand lesen und vorhandene Konventionen
  fortführen.
- Quellen und daraus abgeleitetes Wissen klar voneinander trennen.
- Behauptungen nicht erfinden. Unsicherheit, Widersprüche und fehlende Belege
  sichtbar machen.
- Änderungen in kleinen, nachvollziehbaren Einheiten durchführen und mit
  angemessenen Prüfungen verifizieren.
- Keine externen Systeme verändern, keine Nachrichten versenden und keine
  neuen Quellen beschaffen, sofern dies nicht beauftragt oder für die Aufgabe
  ausdrücklich erlaubt wurde.
