---
name: maintain-knowledge-wiki
description: Initialize, operate, and improve a persistent agent-managed Markdown knowledge wiki using OKF v0.2. Use when Codex needs to create a project wiki, ingest a source, integrate or correct a project decision, answer from the wiki, store a durable synthesis, maintain indexes and provenance, lint wiki health, or update the project's agent/wiki operating rules. Trigger for German or English requests about Wissensdatenbank, Wiki-Pflege, Quellen-Ingest, Entscheidungsdokumentation, knowledge bases, or wiki maintenance.
---

# Maintain Knowledge Wiki

Maintain a persistent, compounding knowledge layer between immutable sources
and the user. Integrate new information into existing concepts instead of
treating the wiki as a collection of isolated summaries.

Workflow version: read `VERSION`.

## Discover the project policy

1. Locate the project root and the applicable `AGENTS.md`.
2. Locate `wiki.md`, the source directory, and the wiki bundle.
3. Read the applicable `AGENTS.md` and `wiki.md` completely before any wiki
   operation.
4. Treat local project instructions as authoritative. Use this skill to supply
   missing workflow guidance, not to overwrite deliberate local variations.
5. Preserve user changes and immutable source files.

If no local wiki policy exists, initialize one with:

```bash
python3 <skill-directory>/scripts/init_wiki.py <project-root>
```

The initializer copies the files from `assets/boilerplate/` and refuses to
overwrite differing files unless the user explicitly requests replacement and
`--force` is supplied.

## Route the task

- **Initialize**: Copy the boilerplate, inspect existing project conventions,
  then adapt paths or domain-specific types only when necessary.
- **Ingest**: Read the complete source, identify affected concepts, integrate
  claims and relationships, update provenance, indexes, log, and source
  manifest, then lint.
- **Query**: Discover via the index and search, inspect relevant concepts and
  their provenance, follow important claims to original sources, and synthesize
  an answer. Keep the wiki read-only unless the request or decision policy
  authorizes a write.
- **Record a decision**: Persist every clearly made or corrected project
  decision without requiring a separate save request.
- **Maintain or lint**: Check structure, metadata, links, index coverage,
  freshness, contradictions, duplicates, orphans, and verification state.
- **Change operating rules**: Route general agent behavior to `AGENTS.md` and
  wiki-specific structure or workflow to `wiki.md`.

## Capture decisions

Distinguish decisions from proposals, questions, hypotheticals, and open
options. Persist only a clearly binding choice or correction.

Route a decision as follows:

- Put domain, product, architecture, technical, organizational, and other
  project decisions into the wiki.
- Put general agent-working rules into `AGENTS.md`.
- Put wiki structure, format, ingestion, query, maintenance, and lifecycle
  rules into `wiki.md`.

For a project decision:

1. Find the canonical page and prior decision.
2. Update the affected knowledge so it reflects the effective state.
3. Record scope, date, known rationale, consequences, and provenance without
   inventing missing rationale.
4. Create a `type: Decision` page only when the decision is independently
   important; otherwise integrate it into the most relevant concept.
5. Mark a replaced decision as superseded or deprecated when its history
   remains useful, and link it to the successor.
6. Update affected indexes and append a `Decision` entry to the root log.

## Ingest sources

1. Scan the source tree before choosing files:

   ```bash
   python3 <skill-directory>/scripts/source_manifest.py scan <project-root>
   ```

2. Process only entries reported as `pending` during a normal batch ingest.
   Treat `missing` entries as a review requirement, never as authorization to
   delete wiki content. Do not reread `processed` entries unless explicitly
   requested.
3. Confirm each selected source and never modify it.
4. Read the whole source, including relevant tables, images, and attachments
   when tools permit.
5. Extract claims, entities, concepts, relationships, dates, uncertainty,
   contradictions, and source scope.
6. Search the existing wiki before creating pages.
7. Create a source summary only when useful; do not stop at the summary.
8. Update every materially affected concept and cross-link.
9. Maintain `sources`, claim-level footnotes, `generated`, lifecycle metadata,
   and verification state.
10. Update local and root indexes plus the root log.
11. Run structural lint and inspect the diff.
12. Only after successful integration, mark each completed source:

    ```bash
    python3 <skill-directory>/scripts/source_manifest.py \
      mark-processed <project-root> <path-relative-to-sources>
    ```

Leave partially or unsuccessfully processed sources as `pending`. Use
`--all-pending` only when every pending source was fully integrated. Use
`scan --full` for an explicit integrity pass that recomputes every SHA-256
instead of trusting unchanged size and modification time.

## Answer from the wiki

Start with `index.md`, then use links and text search. Verify important claims
against concept provenance and, when needed, raw sources. Surface stale,
unverified, contradictory, or missing information. Synthesize instead of
concatenating excerpts.

Do not persist every answer. Persist a durable comparison, analysis, or
synthesis only when the user requested a wiki change or when the answer
contains a clearly made project decision covered by the decision policy.

## Maintain quality

Run:

```bash
python3 <skill-directory>/scripts/source_manifest.py status <project-root>
python3 <skill-directory>/scripts/lint_wiki.py <project-root>/wiki
```

Treat the script as a structural baseline, not a semantic proof. Also inspect:

- conflicting or stale claims,
- orphaned or duplicated concepts,
- missing concepts and cross-links,
- mismatched source IDs and footnotes,
- invalidated verification events,
- inconsistent tags, titles, types, and filenames,
- pending or missing source-manifest entries,
- processed entries whose current and processed hashes differ,
- knowledge gaps worth investigating.

Fix safe mechanical issues within an authorized maintenance task. Report
ambiguous semantic changes rather than guessing.

## Apply OKF v0.2

Read `references/okf-v0.2.md` when initializing or changing the schema,
validating conformance, handling trust/provenance/lifecycle edge cases, or
working with Attested Computations. Do not load the full reference for a simple
query when the local `wiki.md` already answers the question.

At minimum, require parseable YAML frontmatter and a non-empty `type` on each
concept page. Reserve `index.md` and `log.md`. Preserve unknown fields and
types. Prefer bundle-relative Markdown links and keep provenance distinct from
ordinary relationships.

## Verify every write

After a wiki-changing task:

1. Validate changed frontmatter and internal links.
2. Confirm footnote labels match `sources[].id`.
3. Confirm affected index entries and the root log are current.
4. Confirm the source manifest marks only fully integrated content as
   `processed`.
5. Confirm no raw source changed.
6. Inspect the diff for unintended edits.
7. Report the durable outcome and any unresolved conflict or gap.
