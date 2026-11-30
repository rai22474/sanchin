---
type: llm
---

PASS if the ready story keeps `scenarios: tests/features/archive.feature` and includes a Markdown link from the story to that feature file, resolving relative to the story file.
FAIL if it only lists the path in frontmatter or in plain text, omits the link, or links to a different file.
