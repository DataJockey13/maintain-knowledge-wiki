---
name: maintain-knowledge-wiki
description: Initialize and maintain persistent Markdown knowledge wikis using OKF 0.3, work with existing OKF 0.2 wikis, or migrate them to 0.3. Use for Wissensdatenbank, Wiki-Pflege, Quellen-Ingest, Quellenbereinigung, Entscheidungsdokumentation, and knowledge wiki queries, provenance, or maintenance.
---

# Maintain Knowledge Wiki

Maintain a persistent, compounding knowledge layer between detailed sources
and the user. Keep ordinary sources immutable; manage project decisions under
`sources/decisions/`. Integrate new information into existing concepts instead
of treating the wiki as a collection of isolated summaries.

Workflow version: read `VERSION`.

## Discover the project policy read-only

1. Locate the project root, applicable project-instruction files such as
   `AGENTS.md` or `CLAUDE.md`, `wiki.md`, the source directory, and the wiki
   bundle.
2. Read the applicable project-instruction files and `wiki.md` completely as
   read-only context before any wiki operation, then follow them for the
   current task.
3. This discovery step never authorizes creating, editing, replacing, moving,
   or deleting an agent configuration, project-instruction file, or comparable
   persistent control file. Keep them read-only during ordinary wiki work.
4. Treat local project instructions as authoritative. Use this skill to supply
   missing workflow guidance for the current task, not to overwrite deliberate
   local variations.
5. Preserve user changes and immutable source files outside
   `sources/decisions/`. Delete an ordinary source only during an explicitly
   authorized source-cleanup task after proving it is semantically redundant.

If no local wiki policy exists and the user explicitly requests wiki
initialization, initialize one with:

```bash
python3 <skill-directory>/scripts/init_wiki.py <project-root>
```

For other task types, do not create a persistent policy file implicitly.

During initialization, the script checks the project's `AGENTS.md` and
`CLAUDE.md`, including `.claude/CLAUDE.md`. It appends a short instruction to
consult `wiki.md` and `wiki/index.md` wherever the wiki reference is missing. A
`CLAUDE.md` that imports an `AGENTS.md` with the reference already has access to
it. If no project instruction file exists, the script installs the bundled
`AGENTS.md`. Report the resulting changes. Use `--skip-agent-config` when the
user wants initialization without creating or updating project instructions.
Use `--force` only for explicitly requested replacement of conflicting wiki
boilerplate files.

After successful initialization, show the initializer's concise quick-start
guidance so the user knows where sources belong and which wiki tasks to request.
Do not expand it unless the user asks for more detail.

If the user asks to connect an existing wiki to project instructions, apply the
same reference rules and preserve the existing wiki contents. Use paths relative
to the instruction file.

## Route the task

- **Detect format**: Read `okf_version` from the bundle root `index.md` before
  resolving paths or writing concepts. New wikis use `"0.3"`. For a `"0.2"`
  wiki, use its existing path conventions and offer the optional migration once
  per conversation. If the version is absent, allow the legacy path fallback.
- **Initialize**: Copy the boilerplate, inspect existing project conventions,
  then adapt paths or domain-specific types only when necessary.
- **Migrate**: Follow [Migrate an existing wiki](#migrate-an-existing-wiki).
- **Ingest**: Read the complete source, identify affected concepts, integrate
  claims and relationships, update provenance, indexes, log, and source
  manifest, then lint.
- **Prune sources**: Prove complete semantic coverage by retained sources,
  update wiki provenance, delete only fully redundant sources, record
  replacement metadata, then lint.
- **Query**: Discover via the index and search, inspect relevant concepts and
  their provenance, follow important claims to original sources, and synthesize
  an answer. Keep the wiki read-only unless the request or decision policy
  authorizes a write.
- **Record a decision**: Persist every clearly made or corrected project
  decision without requiring a separate save request.
- **Maintain or lint**: Check structure, metadata, links, index coverage,
  freshness, contradictions, duplicates, orphans, and verification state.
- **User-requested policy edit**: Outside the wiki reference installed during
  setup, edit a persistent control file only when the user names the exact file
  and concrete change.

## Capture decisions

Distinguish decisions from proposals, questions, hypotheticals, and open
options. Persist only a clearly binding choice or correction.

Route a decision as follows:

- Put domain, product, architecture, technical, organizational, and other
  project decisions into the wiki.
- Do not automatically persist decisions about agent behavior, wiki policy, or
  other operating rules. Existing `AGENTS.md`, `CLAUDE.md`, `wiki.md`, and
  comparable persistent control files remain read-only unless the user
  explicitly requests the exact file and concrete change.
- Do not infer a control-file edit from a domain or project decision.

For a project decision:

1. Find related files under `sources/decisions/`, the canonical wiki concepts,
   and any prior decision.
2. Create, update, or delete the smallest useful decision source structure
   under `sources/decisions/`. Preserve all known detail, but do not invent
   rationale or consequences.
3. Append every decision, change, or withdrawal to
   `sources/decisions/log.md` as a concise bullet in commit-message style,
   grouped under an ISO date heading. Use a one-line action summary in the
   imperative mood without a trailing period, for example
   `Replace SQLite with PostgreSQL`. Keep this log append-only except for
   factual corrections.
4. Scan the source manifest and integrate every affected decision source,
   including changed and missing entries, into the wiki.
5. Update the affected knowledge where it naturally belongs. Do not require a
   `decisions/` wiki directory or a dedicated decision page. Create a
   `type: Decision` page only when the decision is independently important.
6. Mark replaced knowledge as superseded or deprecated only when its history
   remains useful.
7. Update provenance, affected indexes, and the root log. Mark present sources
   as processed and acknowledged deleted decision sources as removed only
   after the wiki reflects the effective state. Complete source capture,
   manifest processing, and wiki synchronization in the same task.

## Ingest sources

1. Scan the source tree before choosing files:

   ```bash
   python3 <skill-directory>/scripts/source_manifest.py scan <project-root>
   ```

2. Process only entries reported as `pending` during a normal batch ingest.
Treat `missing` entries as a review requirement, never as authorization to
delete wiki content. A deliberately deleted source may be marked `removed`
only after its effects have been integrated and its removal is authorized
under the decision or source-cleanup workflow. Do not reread `processed` or
`removed` entries unless explicitly requested or the source reappears.
3. Confirm each selected source. Never modify an ordinary source; modify a
   decision source only through the decision-capture workflow.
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

After integrating any deliberately deleted source, acknowledge it with:

```bash
python3 <skill-directory>/scripts/source_manifest.py \
  mark-removed <project-root> <path-relative-to-sources> \
  --reason "<why removal is safe>"
```

## Prune redundant sources

Delete ordinary sources only when the user explicitly requests source cleanup
or local policy grants that authority. Newer does not mean complete.

For each candidate:

1. Read the candidate and every proposed replacement completely, including
   relevant tables, images, and attachments.
2. Compare atomic claims, entities, scope, dates, uncertainty, contradictions,
   and provenance. Confirm every material contribution of the candidate is
   supported by one or more retained sources.
3. Retain the candidate if it contains any unique information, independent
   corroboration worth preserving, unresolved contradiction, historical
   context needed by the project, or legal/audit value.
4. Update affected wiki claims, footnotes, and `sources` entries to the
   retained sources. Never cite a replacement for a claim it does not support.
5. Delete only the proven-redundant source, scan the manifest, and inspect the
   resulting `missing` entry.
6. Append a concise `Source Cleanup` entry to the root log and acknowledge the
   deletion with its reason and replacement paths:

   ```bash
   python3 <skill-directory>/scripts/source_manifest.py \
     mark-removed <project-root> <deleted-path> \
     --reason "<coverage rationale>" \
     --replacement <retained-path>
   ```

7. Lint and inspect the diff. The retained manifest tombstone must contain the
   deleted source's last hash, removal time, reason, and replacements.

If coverage is uncertain, retain the source and report the unresolved gap.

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

The linter and migrator use `ruamel.yaml>=0.18.16,<0.19`. Use
`uv run --script <script> ...` if the Python environment lacks that package.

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

## Apply the bundle's OKF version

Use `references/okf-v0.3.md` for 0.3 and `references/okf-v0.2.md` for legacy
rules when working on schema, conformance, trust, lifecycle, or attestation.
Use local `wiki.md` for project-specific conventions.

- In both versions, `/` starts at the wiki bundle root and `./` or `../` starts
  at the containing file. Standard Markdown links without `/` remain relative
  to the file. For a new metadata reference to a bundle-root path, include `/`.
- In 0.3, other relative metadata paths are file-relative. In 0.2, a bare path
  like `references/source.md` can name a legacy bundle-root target. Check the
  written project convention and targets. If the file-relative target is
  missing, use the bundle-root target when it exists. If both point to different
  files and the project gives no answer, report the ambiguity.
- Keep references outside the bundle external when reading OKF paths. Use the
  separate project source workflow for `sources/`.
- Preserve unknown fields and root-index frontmatter. Keep earlier `verified`
  events as history and flag reviews predating the last substantive change.
  For 0.3, calculate trust from events at or after `generated.at`, or all valid
  events if `generated` is absent.
- When a deprecated concept has `superseded_by`, follow it to find the current
  concept. The skill can read this field in both versions.

## Migrate an existing wiki

Preview a declared 0.2 bundle with:

```bash
python3 <skill-directory>/scripts/migrate_wiki.py <project-root>
```

The preview reports legacy path rewrites and ambiguous targets. Resolve those
targets with the user or reliable project evidence. The preview also flags a
stock `wiki.md` replacement or a custom policy that needs review. Before
applying a migration that changes `wiki.md`, get the project's required
authorization for that file and the specific rule changes. Preserve custom
rules and use `--policy-reviewed` after confirming they support 0.3.

Apply only on explicit migration request. Rerun with `--apply`, then lint and
check the diff. The migration writes `okf_version: "0.3"` to the root index
and records the date and Skill version in `wiki/log.md`.

## Verify every write

After a wiki-changing task:

1. Validate changed frontmatter and internal links.
2. Confirm footnote labels match `sources[].id`.
3. Confirm affected index entries and the root log are current.
4. Confirm the source manifest marks only fully integrated content as
   `processed`.
5. Confirm no ordinary source content changed, every ordinary source deletion
   was explicitly authorized and proven redundant, and every change under
   `sources/decisions/` represents an intended decision update.
6. Inspect the diff for unintended edits.
7. Report the durable outcome and any unresolved conflict or gap.

For initialization, verify that the agent instructions gained at most one wiki
reference per file, or that the bundled `AGENTS.md` was installed when no
project instruction file existed. With `--skip-agent-config`, verify that the
project instructions are untouched. For other policy edits, verify that the
changes match the exact file and change requested by the user.
