# HERR agent-host adapters

Version: 2.3.4 · Copy guidance

The HERR protocol is host-neutral. An adapter only makes the static instruction entry point and the
`herr-cycles` skill discoverable; it must not duplicate project gates, thresholds or state.

## Codex

1. Copy `AGENTS.md.template` to the repository root as `AGENTS.md`, or merge its HERR block into an
   existing file. Keep it short and point to the canonical files.
2. Copy `skills/herr-cycles/` to `.agents/skills/herr-cycles/`.
3. Restart Codex only if automatic skill discovery does not show `herr-cycles`.

Codex loads repo `AGENTS.md` as durable guidance and discovers repository skills from
`.agents/skills`. More-specific nested `AGENTS.md` files may add local rules but may not weaken the
root HERR hard stops.

## Claude Code

1. Copy `CLAUDE.md.template` to the repository root as `CLAUDE.md`, or merge its HERR block into an
   existing file.
2. Copy `skills/herr-cycles/` to `.claude/skills/herr-cycles/` when that project host supports
   project skills. If skill discovery is unavailable, the `CLAUDE.md` trigger routes directly to
   `00_HERR_IMPROVING_LOOP.md`.

## Other agents

Put the content of `AGENTS.md.template` in the host's durable repository-instruction surface. If
the host supports the open Agent Skills layout, install the skill in its documented project skill
directory. Otherwise route matching requests directly to `00_HERR_IMPROVING_LOOP.md`.

## Trigger collision rule

The bare phrase `eval cycles` invokes HERR only when this bundle is adopted and the request is
about project improvement. An explicit model-training, machine-learning evaluation, benchmark or
native test-run context keeps its native meaning. If both meanings are plausible and the choice
changes the work, ask one concise clarifying question before registering a HERR run.
