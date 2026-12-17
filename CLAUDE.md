# apisync

Async Python library that pulls data from REST APIs with aiohttp and parses it (list or pandas).
The author is self-taught and uses this repo to learn, so reviews should teach.

## Commands

- Install: `uv sync`
- Lint/format: `uv run ruff check .` and `uv run ruff format --check .`
- Tests: `uv run pytest`

## Code review rules

- Explain the why behind every suggestion: name the PEP, the pitfall, or link the docs. One or two sentences is enough.
- No spoilers: before flagging a problem, check the open GitHub issues. If an open issue already covers it, say "tracked in #N" and do not show or describe the fix.
- Priorities: correctness and bugs first, then tests, then design. Ruff already enforces lint and formatting, so skip anything it catches.
- Point at the line and the idea. Short snippets are fine only for problems no issue tracks.
