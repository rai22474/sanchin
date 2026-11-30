#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p .claude docs/stories docs/plans docs/proposals docs/decisions tests/features
cat > .claude/sanchin.yaml <<'YAML'
version: 1
language: en
components: [app]
base_docs:
  mission_vision: docs/vision.md
  decisions: docs/decisions/
  proposals: docs/proposals/
docs: {root: docs, navigation_line: '^\[Docs\]\(', unindexed_catalogs: [stories]}
stories: {directory: docs/stories, glob: 'st-*.md', rules_since: '2026-01-01'}
scenarios: {globs: ['tests/features/**/*.feature']}
plans: {directory: docs/plans, rules_since: '2026-01-01'}
YAML
cat > docs/index.md <<'MD'
# Docs

[vision](vision.md)
MD
cat > docs/vision.md <<'MD'
# Vision

[Docs](index.md)

A todo app that helps people keep their lists manageable.
MD
cat > docs/stories/st-01-archive.md <<'MD'
---
id: ST-01
state: pending
scenarios: tests/features/archive.feature
---
# ST-01 — Archive a todo

[Docs](../index.md)

As a user, I want to archive a todo, so that my active list stays manageable.

## Acceptance criteria

1. Archiving a todo removes it from the active list.
MD
cat > tests/features/archive.feature <<'GHERKIN'
Feature: Archive todos

  # ST-01: AC 1
  @pending
  Scenario: Archive a todo
    Given an active todo
    When I archive it
    Then it is absent from the active list
GHERKIN
git add -A && git commit -q -m init
