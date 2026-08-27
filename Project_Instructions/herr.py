#!/usr/bin/env python3
"""HERR schema-2 ledger validator and atomic run/cycle lifecycle CLI.

The standard library is sufficient. All mutating commands cooperate through an exclusive lock and
validate the complete candidate ledger before appending one immutable event.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator


BUNDLE_VERSION = "2.3.4"
# Events record the bundle version that wrote them, so history stays attributable. Validation
# accepts every version this runtime can read rather than only the current one: pinning by equality
# would invalidate every ledger written under an earlier bundle the moment the version moved, which
# would make any release destroy the history it is supposed to carry forward. An unlisted version is
# still rejected — this widens what is readable, never what is unchecked.
READABLE_BUNDLE_VERSIONS = frozenset({"2.0.0", "2.1.0", "2.2.0", "2.3.0", "2.3.1", "2.3.2", "2.3.3", "2.3.4"})
SCHEMA_VERSION = 2
RUN_RE = re.compile(r"^RUN-\d{8}T\d{6}Z-[0-9a-f]{8}$")
CYCLE_RE = re.compile(r"^EVAL-(\d{4,})$")
EVENT_RE = re.compile(r"^EVT-[0-9a-f]{32}$")
TERM_RE = re.compile(r"^TERM-[A-Z0-9][A-Z0-9_-]*$")
GAP_RE = re.compile(r"^GAP-[A-Z0-9][A-Z0-9_-]*$")
GATE_RE = re.compile(r"^GATE-[A-Z0-9][A-Z0-9_-]*$")
TRIP_RE = re.compile(r"^TRIP-[A-Z0-9][A-Z0-9_-]*$")
LEDGER_RE = re.compile(r"^LEDGER-[A-Za-z0-9._-]+$")
PLACEHOLDER_RE = re.compile(r"\[([^\]\n]+)\](?!\()")
# A bracket opened directly after one of these is a subscript, not an unfilled template field.
SUBSCRIPT_PREFIX_RE = re.compile(r"[\w\]]")

OUTCOMES = {
    "improved", "baseline-established", "gap-closed", "no-change", "worsened", "unmeasurable",
    "blocked",
}
# Outcomes that report progress without a meaningful target movement. Neither counts toward
# exhaustion or lever parking: `baseline-established` measures a term for the first time, and
# `gap-closed` closes a diagnosed gap through a lever with no numeric target. Counting either would
# stop a run that is working.
NON_EXHAUSTING_OUTCOMES = {"baseline-established", "gap-closed"}
# scoreDeltas entries identify their heuristic with either key. `heuristicId` is the preferred
# spelling, symmetric with termDeltas[].termId; `heuristic` is the original and stays valid so that
# ledgers written under bundle 2.0.0 keep validating.
HEURISTIC_KEYS = {"heuristicId", "heuristic"}
DISPOSITIONS = {"accepted", "reverted", "retained-with-justification", "pending-owner"}
CORRECTABLE_FIELDS = {
    "evidence", "measurement", "dispositionReason", "changeSet", "report", "reason", "predecessor"
}
STOP_CONDITIONS = {
    "goal-met", "scope-complete", "exhaustion", "all-levers-parked", "gate-wall", "owner-gate",
    "degradation", "resource-budget", "budget-exhausted", "adoption-error", "abandoned",
}
# Outcomes that leave work unresolved. A run containing one has not completed its scope, whatever
# else it achieved.
UNRESOLVED_OUTCOMES = {"worsened", "blocked", "unmeasurable"}
# Outcomes that represent forward movement. A run whose outcomes contain none of these finished
# nothing, whatever else it did, and cannot describe itself as scope-complete.
PROGRESS_OUTCOMES = {"improved", "gap-closed", "baseline-established"}
# Outcomes counted toward exhaustion. Kept as a named set so the exhaustion rule and the
# scope-complete rule cannot drift apart: a run that exhausted its evidence is never complete.
EXHAUSTING_OUTCOMES = {"no-change", "unmeasurable"}

ALLOWED_FIELDS = {
    "meta": {"type", "schemaVersion", "eventId", "at", "bundleVersion", "ledgerId", "createdAt", "predecessor"},
    "run-started": {"type", "schemaVersion", "eventId", "at", "runId", "actor", "requestedBudget", "leaseSeconds", "bundleVersion", "baseRevision"},
    "registered": {"type", "schemaVersion", "eventId", "at", "runId", "cycleId", "actor", "leaseUntil", "targetId", "gapId", "severity", "lever", "prediction", "falsifier", "gates", "tripwires", "evidence", "checkpoint"},
    "outcome": {"type", "schemaVersion", "eventId", "at", "runId", "cycleId", "actor", "outcome", "measurement", "predictionHeld", "gateResults", "tripwireResults", "termDeltas", "scoreDeltas", "changeDisposition", "dispositionReason", "evidence", "changeSet"},
    "cycle-abandoned": {"type", "schemaVersion", "eventId", "at", "runId", "cycleId", "actor", "reason", "changeDisposition"},
    "run-closed": {"type", "schemaVersion", "eventId", "at", "runId", "actor", "stopCondition", "cyclesRegistered", "cyclesCompleted", "report"},
    "correction": {"type", "schemaVersion", "eventId", "at", "actor", "correctsEventId", "reason", "replacement"},
}
ALLOWED_FIELDS["registered"] = ALLOWED_FIELDS["registered"] | {"acceptedTripwireCost"}
# Fields an event may carry but need not. Everything else in ALLOWED_FIELDS is required, so an
# optional field must be listed here or every event written before it existed becomes invalid.
OPTIONAL_FIELDS = {"registered": {"acceptedTripwireCost"}}
REQUIRED_FIELDS = {
    kind: set(fields) - OPTIONAL_FIELDS.get(kind, set()) for kind, fields in ALLOWED_FIELDS.items()
}


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime | None = None) -> str:
    return (value or now()).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_time(value: Any, label: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str):
        errors.append(f"{label} must be an ISO-8601 string")
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{label} is not a valid ISO-8601 timestamp")
        return None
    if parsed.tzinfo is None:
        errors.append(f"{label} must include a timezone")
        return None
    return parsed.astimezone(timezone.utc)


def event_id() -> str:
    return f"EVT-{uuid.uuid4().hex}"


def require_string(row: dict[str, Any], key: str, label: str, errors: list[str]) -> None:
    if not isinstance(row.get(key), str) or not row[key].strip():
        errors.append(f"{label}.{key} must be a non-empty string")


def require_id(row: dict[str, Any], key: str, pattern: re.Pattern[str], label: str, errors: list[str]) -> None:
    value = row.get(key)
    if not isinstance(value, str) or not pattern.fullmatch(value):
        errors.append(f"{label}.{key} has invalid stable ID {value!r}")


def validate_row_shape(row: Any, line: int, errors: list[str]) -> None:
    label = f"line {line}"
    if not isinstance(row, dict):
        errors.append(f"{label} must be a JSON object")
        return
    kind = row.get("type")
    if not isinstance(kind, str) or kind not in ALLOWED_FIELDS:
        errors.append(f"{label}.type is not an allowed event type: {kind!r}")
        return
    missing = sorted(REQUIRED_FIELDS[kind] - row.keys())
    extra = sorted(row.keys() - ALLOWED_FIELDS[kind])
    if missing:
        errors.append(f"{label} {kind} missing fields: {', '.join(missing)}")
    if extra:
        errors.append(f"{label} {kind} has unknown fields: {', '.join(extra)}")
    if row.get("schemaVersion") != SCHEMA_VERSION:
        errors.append(f"{label}.schemaVersion must be {SCHEMA_VERSION}")
    require_id(row, "eventId", EVENT_RE, label, errors)
    parse_time(row.get("at"), f"{label}.at", errors)

    if kind == "meta":
        if row.get("bundleVersion") not in READABLE_BUNDLE_VERSIONS:
            errors.append(f"{label}.bundleVersion {row.get('bundleVersion')!r} is not readable by bundle {BUNDLE_VERSION}; readable: {', '.join(sorted(READABLE_BUNDLE_VERSIONS))}")
        require_id(row, "ledgerId", LEDGER_RE, label, errors)
        try:
            datetime.strptime(str(row.get("createdAt", "")), "%Y-%m-%d")
        except ValueError:
            errors.append(f"{label}.createdAt must use YYYY-MM-DD")
        if row.get("predecessor") is not None and not isinstance(row.get("predecessor"), str):
            errors.append(f"{label}.predecessor must be a string or null")
        return

    require_string(row, "actor", label, errors)
    if kind in {"run-started", "registered", "outcome", "cycle-abandoned", "run-closed"}:
        require_id(row, "runId", RUN_RE, label, errors)
    if kind in {"registered", "outcome", "cycle-abandoned"}:
        require_id(row, "cycleId", CYCLE_RE, label, errors)

    if kind == "run-started":
        budget = row.get("requestedBudget")
        lease = row.get("leaseSeconds")
        if not isinstance(budget, int) or isinstance(budget, bool) or not 0 <= budget <= 10_000:
            errors.append(f"{label}.requestedBudget must be an integer from 0 to 10000")
        if not isinstance(lease, int) or isinstance(lease, bool) or not 60 <= lease <= 86_400:
            errors.append(f"{label}.leaseSeconds must be an integer from 60 to 86400")
        if row.get("bundleVersion") not in READABLE_BUNDLE_VERSIONS:
            errors.append(f"{label}.bundleVersion {row.get('bundleVersion')!r} is not readable by bundle {BUNDLE_VERSION}; readable: {', '.join(sorted(READABLE_BUNDLE_VERSIONS))}")
        require_string(row, "baseRevision", label, errors)

    elif kind == "registered":
        parse_time(row.get("leaseUntil"), f"{label}.leaseUntil", errors)
        require_id(row, "targetId", TERM_RE, label, errors)
        require_id(row, "gapId", GAP_RE, label, errors)
        if row.get("severity") not in {"Critical", "High", "Medium", "Low"}:
            errors.append(f"{label}.severity is invalid")
        require_string(row, "lever", label, errors)
        prediction = row.get("prediction")
        if not isinstance(prediction, dict) or set(prediction) != {"direction", "magnitude"}:
            errors.append(f"{label}.prediction must contain only direction and magnitude")
        elif prediction.get("direction") not in {"increase", "decrease", "hold"} or not isinstance(prediction.get("magnitude"), str) or not prediction["magnitude"].strip():
            errors.append(f"{label}.prediction is invalid")
        falsifier = row.get("falsifier")
        required_falsifier = {"measure", "wrongWhen", "minimumMeaningfulChange", "uncertainty"}
        if not isinstance(falsifier, dict) or set(falsifier) != required_falsifier or any(not isinstance(falsifier.get(k), str) or not falsifier[k].strip() for k in required_falsifier):
            errors.append(f"{label}.falsifier must contain four non-empty canonical fields")
        for key, pattern in (("gates", GATE_RE), ("tripwires", TRIP_RE)):
            values = row.get(key)
            if not isinstance(values, list) or any(not isinstance(v, str) or not pattern.fullmatch(v) for v in values):
                errors.append(f"{label}.{key} must be an array of stable IDs")
            elif not values:
                errors.append(f"{label}.{key} must contain at least one applicable ID")
            elif len(values) != len(set(values)):
                errors.append(f"{label}.{key} contains duplicate IDs")
        expected = f"HERR_Cycles/cycles/{row.get('cycleId')}.md"
        if row.get("evidence") != expected:
            errors.append(f"{label}.evidence must be {expected!r}")
        require_string(row, "checkpoint", label, errors)
        _validate_accepted_cost(row, label, errors)

    elif kind == "outcome":
        if row.get("outcome") not in OUTCOMES:
            errors.append(f"{label}.outcome is invalid")
        require_string(row, "measurement", label, errors)
        if row.get("predictionHeld") not in {"yes", "no", "confounded", "not-applicable"}:
            errors.append(f"{label}.predictionHeld is invalid")
        if row.get("changeDisposition") not in DISPOSITIONS:
            errors.append(f"{label}.changeDisposition is invalid")
        require_string(row, "dispositionReason", label, errors)
        require_string(row, "changeSet", label, errors)
        expected = f"HERR_Cycles/cycles/{row.get('cycleId')}.md"
        if row.get("evidence") != expected:
            errors.append(f"{label}.evidence must be {expected!r}")
        _validate_results(row, label, errors)

    elif kind == "cycle-abandoned":
        require_string(row, "reason", label, errors)
        if row.get("changeDisposition") not in DISPOSITIONS - {"accepted"}:
            errors.append(f"{label}.changeDisposition cannot accept an abandoned cycle")

    elif kind == "run-closed":
        if row.get("stopCondition") not in STOP_CONDITIONS:
            errors.append(f"{label}.stopCondition is invalid")
        for key in ("cyclesRegistered", "cyclesCompleted"):
            if not isinstance(row.get(key), int) or isinstance(row.get(key), bool) or row[key] < 0:
                errors.append(f"{label}.{key} must be a non-negative integer")
        expected = f"HERR_Cycles/runs/{row.get('runId')}.md"
        if row.get("report") != expected:
            errors.append(f"{label}.report must be {expected!r}")

    elif kind == "correction":
        require_id(row, "correctsEventId", EVENT_RE, label, errors)
        require_string(row, "reason", label, errors)
        replacement = row.get("replacement")
        if not isinstance(replacement, dict) or set(replacement) != {"field", "value"}:
            errors.append(f"{label}.replacement must contain only field and value")
        elif replacement.get("field") not in CORRECTABLE_FIELDS:
            errors.append(f"{label}.replacement.field is not a documentary field")
        elif not isinstance(replacement.get("value"), str) or not replacement["value"].strip():
            errors.append(f"{label}.replacement.value must be a non-empty string")


def accepted_cost_ids(reg: dict[str, Any]) -> set[str]:
    """Tripwires this registration declared it would degrade, before the first remedy edit.

    Returns an empty set for any shape that is not a list. A malformed declaration is reported by
    the registration-shape check; this function must not crash on it, and must not let it suppress
    the undeclared-worsened-tripwire rule — an unreadable declaration declares nothing.
    """
    entries = reg.get("acceptedTripwireCost")
    if not isinstance(entries, list):
        return set()
    return {
        item.get("tripwireId")
        for item in entries
        if isinstance(item, dict) and isinstance(item.get("tripwireId"), str)
    }


def _validate_accepted_cost(row: dict[str, Any], label: str, errors: list[str]) -> None:
    """A declared tripwire cost is a promise made before the outcome is known.

    It lets a cycle report a positive outcome while a registered invariant degrades, but only for a
    degradation it named in advance, with a reason and a gap carrying the remaining work. It cannot
    cover every registered tripwire: at least one must stay a live guard, or the tripwire registry
    means nothing for that cycle.
    """
    entries = row.get("acceptedTripwireCost")
    if entries is None:
        return
    if not isinstance(entries, list) or not entries:
        errors.append(f"{label}.acceptedTripwireCost must be a non-empty array when present")
        return
    registered = [value for value in row.get("tripwires", []) if isinstance(value, str)]
    required = {"tripwireId", "reason", "compensatingGapId"}
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        item = f"{label}.acceptedTripwireCost[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{item} must be a JSON object")
            continue
        if set(entry) != required:
            errors.append(_field_error(item, set(entry), required))
            continue
        identifier = entry.get("tripwireId")
        if not isinstance(identifier, str) or not TRIP_RE.fullmatch(identifier):
            errors.append(f"{item}.tripwireId is invalid")
        elif identifier not in registered:
            errors.append(f"{item}.tripwireId {identifier} is not a registered tripwire of this cycle")
        elif identifier in seen:
            errors.append(f"{item}.tripwireId is duplicated")
        else:
            seen.add(identifier)
        require_id(entry, "compensatingGapId", GAP_RE, item, errors)
        require_string(entry, "reason", item, errors)
    if registered and seen >= set(registered):
        errors.append(
            f"{label}.acceptedTripwireCost cannot cover every registered tripwire; at least one must stay a live guard"
        )


def _field_error(item: str, present: set[str], required: set[str]) -> str:
    unexpected = sorted(present - required)
    missing = sorted(required - present)
    detail = "; ".join(
        part for part in (
            f"unexpected {', '.join(unexpected)}" if unexpected else "",
            f"missing {', '.join(missing)}" if missing else "",
        ) if part
    )
    return f"{item} has invalid fields: {detail}" if detail else f"{item} has invalid fields"


def _validate_results(row: dict[str, Any], label: str, errors: list[str]) -> None:
    specs = (
        ("gateResults", "gateId", GATE_RE, {"passed", "failed", "not-run"}),
        ("tripwireResults", "tripwireId", TRIP_RE, {"improved", "unchanged", "worsened", "unmeasurable"}),
    )
    for key, id_key, pattern, states in specs:
        values = row.get(key)
        if not isinstance(values, list):
            errors.append(f"{label}.{key} must be an array")
            continue
        seen: set[str] = set()
        for index, value in enumerate(values):
            item = f"{label}.{key}[{index}]"
            if not isinstance(value, dict):
                errors.append(f"{item} must be a JSON object")
                continue
            if set(value) != {id_key, "result", "evidence"}:
                errors.append(_field_error(item, set(value), {id_key, "result", "evidence"}))
                continue
            ident = value.get(id_key)
            if not isinstance(ident, str) or not pattern.fullmatch(ident):
                errors.append(f"{item}.{id_key} is invalid")
            elif ident in seen:
                errors.append(f"{item}.{id_key} is duplicated")
            else:
                seen.add(ident)
            if value.get("result") not in states:
                errors.append(f"{item}.result is invalid")
            if not isinstance(value.get("evidence"), str) or not value["evidence"].strip():
                errors.append(f"{item}.evidence must be non-empty")

    deltas = row.get("termDeltas")
    if not isinstance(deltas, list):
        errors.append(f"{label}.termDeltas must be an array")
    else:
        seen_terms: set[str] = set()
        for index, value in enumerate(deltas):
            item = f"{label}.termDeltas[{index}]"
            required = {"termId", "before", "after", "delta", "unit", "meaningful", "uncertainty"}
            if not isinstance(value, dict):
                errors.append(f"{item} must be a JSON object")
                continue
            if set(value) != required:
                errors.append(_field_error(item, set(value), required))
                continue
            term = value.get("termId")
            if not isinstance(term, str) or not TERM_RE.fullmatch(term):
                errors.append(f"{item}.termId is invalid")
            elif term in seen_terms:
                errors.append(f"{item}.termId is duplicated")
            else:
                seen_terms.add(term)
            if not isinstance(value.get("meaningful"), bool):
                errors.append(f"{item}.meaningful must be boolean")
            for key in ("unit", "uncertainty"):
                if not isinstance(value.get(key), str) or not value[key].strip():
                    errors.append(f"{item}.{key} must be a non-empty string")

    score_deltas = row.get("scoreDeltas")
    if not isinstance(score_deltas, list):
        errors.append(f"{label}.scoreDeltas must be an array")
    else:
        seen_heuristics: set[str] = set()
        for index, value in enumerate(score_deltas):
            item = f"{label}.scoreDeltas[{index}]"
            if not isinstance(value, dict):
                errors.append(f"{item} must be a JSON object")
                continue
            if HEURISTIC_KEYS <= set(value):
                errors.append(f"{item} must carry exactly one of heuristicId or heuristic, not both")
                continue
            id_key = "heuristic" if "heuristic" in value else "heuristicId"
            required = {id_key, "before", "after", "evidence"}
            if set(value) != required:
                errors.append(_field_error(item, set(value), required))
                continue
            heuristic = value.get(id_key)
            if not isinstance(heuristic, str) or not heuristic.strip():
                errors.append(f"{item}.{id_key} must be a non-empty string")
            elif heuristic in seen_heuristics:
                errors.append(f"{item}.{id_key} is duplicated")
            else:
                seen_heuristics.add(heuristic)
            if not isinstance(value.get("evidence"), str) or not value["evidence"].strip():
                errors.append(f"{item}.evidence must be a non-empty string")


def validate_rows(rows: list[Any], *, check_stale: bool = True) -> list[str]:
    errors: list[str] = []
    if not rows:
        return ["ledger is empty"]
    for index, row in enumerate(rows, 1):
        validate_row_shape(row, index, errors)
    if not isinstance(rows[0], dict) or rows[0].get("type") != "meta":
        errors.append("line 1 must be the meta event")
    if sum(isinstance(row, dict) and row.get("type") == "meta" for row in rows) != 1:
        errors.append("ledger must contain exactly one meta event")

    events: dict[str, int] = {}
    runs: dict[str, dict[str, Any]] = {}
    cycles: dict[str, dict[str, Any]] = {}
    last_cycle_number = 0
    previous_at: datetime | None = None

    for line, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            continue
        kind = row.get("type")
        if not isinstance(kind, str):
            continue
        eid = row.get("eventId")
        if isinstance(eid, str):
            if eid in events:
                errors.append(f"line {line}.eventId duplicates line {events[eid]}")
            else:
                events[eid] = line
        at = parse_time(row.get("at"), f"line {line}.at", [])
        if at and previous_at and at < previous_at:
            errors.append(f"line {line}.at is earlier than the preceding event")
        if at:
            previous_at = at

        if kind == "run-started":
            run_id = row.get("runId")
            if not isinstance(run_id, str):
                continue
            if run_id in runs:
                errors.append(f"line {line} starts duplicate run {run_id}")
            elif any(not state.get("closed") for state in runs.values()):
                errors.append(f"line {line} starts a run while another run is open")
            else:
                runs[run_id] = {"start": row, "line": line, "registered": [], "outcomes": [], "abandoned": [], "closed": None}
        elif kind in {"registered", "outcome", "cycle-abandoned", "run-closed"}:
            run_id = row.get("runId")
            if not isinstance(run_id, str):
                continue
            run = runs.get(run_id)
            if not run:
                errors.append(f"line {line} references run {run_id!r} before run-started")
                continue
            if run.get("closed"):
                errors.append(f"line {line} adds {kind} after run {run_id} was closed")
                continue
            if kind == "registered":
                cycle_id = row.get("cycleId")
                if not isinstance(cycle_id, str):
                    continue
                match = CYCLE_RE.fullmatch(str(cycle_id))
                number = int(match.group(1)) if match else 0
                if number <= last_cycle_number:
                    errors.append(f"line {line} cycle ID is not globally monotonic")
                last_cycle_number = max(last_cycle_number, number)
                if cycle_id in cycles:
                    errors.append(f"line {line} duplicates registration for {cycle_id}")
                elif any(not c.get("terminal") for c in cycles.values()):
                    errors.append(f"line {line} registers a cycle while another cycle is open")
                else:
                    cycles[cycle_id] = {"registration": row, "line": line, "terminal": None}
                    run["registered"].append(cycle_id)
                    budget = run["start"].get("requestedBudget")
                    if isinstance(budget, int) and not isinstance(budget, bool) and len(run["registered"]) > budget:
                        errors.append(f"line {line} exceeds run {run_id}'s requested cycle budget")
                    registered_at = parse_time(row.get("at"), f"line {line}.at", [])
                    lease_until = parse_time(row.get("leaseUntil"), f"line {line}.leaseUntil", [])
                    if registered_at and lease_until:
                        if lease_until <= registered_at:
                            errors.append(f"line {line}.leaseUntil must be later than registration")
                        lease_seconds = run["start"].get("leaseSeconds")
                        allowed = registered_at + timedelta(seconds=lease_seconds + 5) if isinstance(lease_seconds, int) and not isinstance(lease_seconds, bool) else None
                        if allowed and lease_until > allowed:
                            errors.append(f"line {line}.leaseUntil exceeds the run lease duration")
            elif kind in {"outcome", "cycle-abandoned"}:
                cycle_id = row.get("cycleId")
                if not isinstance(cycle_id, str):
                    continue
                cycle = cycles.get(cycle_id)
                if not cycle:
                    errors.append(f"line {line} closes {cycle_id!r} before registration")
                    continue
                if cycle["registration"].get("runId") != run_id:
                    errors.append(f"line {line} runId does not match {cycle_id}'s registration")
                if cycle.get("terminal"):
                    errors.append(f"line {line} gives {cycle_id} more than one terminal event")
                    continue
                cycle["terminal"] = row
                run["outcomes" if kind == "outcome" else "abandoned"].append(cycle_id)
                if kind == "outcome":
                    _validate_outcome_semantics(cycle["registration"], row, line, errors)
            else:
                open_cycles = [cid for cid in run["registered"] if not cycles[cid].get("terminal")]
                if open_cycles:
                    errors.append(f"line {line} closes run with open cycles: {', '.join(open_cycles)}")
                if row.get("cyclesRegistered") != len(run["registered"]):
                    errors.append(f"line {line}.cyclesRegistered does not match ledger state")
                if row.get("cyclesCompleted") != len(run["outcomes"]):
                    errors.append(f"line {line}.cyclesCompleted does not match outcome count")
                budget = run["start"].get("requestedBudget")
                if isinstance(budget, int) and not isinstance(budget, bool) and len(run["registered"]) > budget:
                    errors.append(f"line {line} run exceeded requested cycle budget")
                outcome_values = [cycles[cid]["terminal"].get("outcome") for cid in run["outcomes"]]
                stop = row.get("stopCondition")
                counted = [value for value in outcome_values if value not in NON_EXHAUSTING_OUTCOMES]
                exhausted = len(counted) >= 3 and all(value in EXHAUSTING_OUTCOMES for value in counted[-3:])
                if stop == "exhaustion" and not exhausted:
                    errors.append(f"line {line} claims exhaustion without three qualifying outcomes")
                if stop == "budget-exhausted" and isinstance(budget, int) and len(run["registered"]) != budget:
                    errors.append(f"line {line} claims budget-exhausted before consuming the cycle budget")
                if stop == "scope-complete":
                    # The run finished the work it registered, below its ceiling, with nothing left
                    # open. Every condition is checkable, so the label cannot be the one a run
                    # reaches for when no other fits.
                    if not run["registered"]:
                        errors.append(f"line {line} claims scope-complete for a run that registered no cycle")
                    if isinstance(budget, int) and not isinstance(budget, bool) and len(run["registered"]) >= budget:
                        errors.append(f"line {line} claims scope-complete after consuming the cycle budget; that is budget-exhausted")
                    if run["abandoned"]:
                        errors.append(f"line {line} claims scope-complete with abandoned cycles: {', '.join(run['abandoned'])}")
                    unresolved = [
                        cid for cid in run["outcomes"]
                        if cycles[cid]["terminal"].get("outcome") in UNRESOLVED_OUTCOMES
                    ]
                    if unresolved:
                        errors.append(f"line {line} claims scope-complete with unresolved cycles: {', '.join(unresolved)}")
                    if exhausted:
                        errors.append(f"line {line} claims scope-complete for a run that meets the exhaustion condition; a run that ran out of evidence did not finish its work")
                    if not any(value in PROGRESS_OUTCOMES for value in outcome_values):
                        errors.append(f"line {line} claims scope-complete without a single improved, gap-closed or baseline-established outcome")
                    awaiting = [
                        cid for cid in run["outcomes"]
                        if cycles[cid]["terminal"].get("changeDisposition") == "pending-owner"
                    ]
                    if awaiting:
                        errors.append(f"line {line} claims scope-complete while cycles await an owner decision: {', '.join(awaiting)}")
                if stop == "degradation" and (not outcome_values or outcome_values[-1] != "worsened"):
                    errors.append(f"line {line} claims degradation without a final worsened outcome")
                run["closed"] = row
        elif kind == "correction":
            target = row.get("correctsEventId")
            if not isinstance(target, str) or target not in events:
                errors.append(f"line {line} correction must reference an earlier event")
            else:
                target_row = rows[events[target] - 1]
                field = row.get("replacement", {}).get("field") if isinstance(row.get("replacement"), dict) else None
                if isinstance(target_row, dict) and field not in target_row:
                    errors.append(f"line {line} correction field {field!r} does not exist on the target event")

    if check_stale:
        current = now()
        for cycle_id, cycle in cycles.items():
            if cycle.get("terminal"):
                continue
            lease = parse_time(cycle["registration"].get("leaseUntil"), f"{cycle_id}.leaseUntil", [])
            if lease and lease < current:
                errors.append(f"{cycle_id} is open with an expired lease; resume or abandon it")
    return errors


def _validate_outcome_semantics(reg: dict[str, Any], out: dict[str, Any], line: int, errors: list[str]) -> None:
    label = f"line {line}"
    gate_ids = [item.get("gateId") for item in out.get("gateResults", []) if isinstance(item, dict)]
    trip_ids = [item.get("tripwireId") for item in out.get("tripwireResults", []) if isinstance(item, dict)]
    if set(gate_ids) != set(reg.get("gates", [])):
        errors.append(f"{label}.gateResults must cover exactly the registered gates")
    if set(trip_ids) != set(reg.get("tripwires", [])):
        errors.append(f"{label}.tripwireResults must cover exactly the registered tripwires")
    result = out.get("outcome")
    accepted = accepted_cost_ids(reg)
    undeclared_worsened = [
        item.get("tripwireId") for item in out.get("tripwireResults", [])
        if isinstance(item, dict) and item.get("result") == "worsened"
        and item.get("tripwireId") not in accepted
    ]
    if result in {"improved", "baseline-established", "gap-closed", "no-change"}:
        if any(item.get("result") != "passed" for item in out.get("gateResults", []) if isinstance(item, dict)):
            errors.append(f"{label} positive/null outcome requires every registered gate to pass")
        if undeclared_worsened:
            errors.append(
                f"{label} cannot report {result} with a worsened tripwire that the registration did not "
                f"declare as an accepted cost: {', '.join(str(value) for value in undeclared_worsened)}"
            )
    if result in {"worsened", "blocked"} and out.get("changeDisposition") == "accepted":
        errors.append(f"{label} cannot accept changes from a {result} cycle")

    target = reg.get("targetId")
    target_deltas = [item for item in out.get("termDeltas", []) if isinstance(item, dict) and item.get("termId") == target]
    if result in {"improved", "baseline-established", "gap-closed", "no-change", "worsened"} and len(target_deltas) != 1:
        errors.append(f"{label}.termDeltas must contain exactly one delta for target {target}")
    if target_deltas:
        meaningful = target_deltas[0].get("meaningful")
        if result == "improved" and meaningful is not True:
            errors.append(f"{label} improved outcome requires a meaningful target delta")
        if result == "improved" and out.get("predictionHeld") != "yes":
            errors.append(f"{label} improved outcome requires predictionHeld=yes")
        if result == "no-change" and meaningful is not False:
            errors.append(f"{label} no-change outcome requires a non-meaningful target delta")
        if result == "gap-closed":
            # gap-closed reports a diagnosed gap closed by a lever with no numeric target. The
            # validator cannot confirm the closure — that evidence is prose in the cycle record and
            # the scorecard — so it rules out only the states in which the claim cannot be true.
            if meaningful is not False:
                errors.append(f"{label} gap-closed requires a non-meaningful target delta; a meaningful movement is improved")
            if out.get("predictionHeld") not in {"yes", "not-applicable"}:
                errors.append(f"{label} gap-closed requires predictionHeld=yes or not-applicable")
            if out.get("changeDisposition") not in {"accepted", "retained-with-justification"}:
                errors.append(f"{label} gap-closed requires the change to be retained; a reverted or owner-pending change did not close a gap")
        if result == "baseline-established" and target_deltas[0].get("before") not in {None, "unscored", "unmeasured"}:
            errors.append(f"{label} baseline-established requires an unmeasured before value")
        if result == "baseline-established" and meaningful is not False:
            errors.append(f"{label} baseline-established cannot claim meaningful movement")
        if result == "baseline-established" and out.get("predictionHeld") != "not-applicable":
            errors.append(f"{label} baseline-established requires predictionHeld=not-applicable")
        if result == "worsened" and meaningful is not True and not undeclared_worsened:
            errors.append(
                f"{label} worsened outcome requires a meaningful target degradation or an undeclared "
                f"tripwire degradation; a cost declared at registration is not one"
            )


def read_ledger(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    if not path.is_file():
        return [], [f"missing ledger: {path}"]
    rows: list[dict[str, Any]] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number} invalid JSON: {exc}")
            continue
        if not isinstance(value, dict):
            errors.append(f"line {number} must be a JSON object")
            continue
        rows.append(value)
    return rows, errors


def validate_ledger_file(path: Path, *, check_stale: bool = True) -> list[str]:
    rows, errors = read_ledger(path)
    if not errors:
        errors.extend(validate_rows(rows, check_stale=check_stale))
    return errors


def root_paths(project_root: Path) -> tuple[Path, Path, Path]:
    herr_dir = project_root / "HERR_Cycles"
    return herr_dir / "cycle-ledger.jsonl", herr_dir / ".ledger.lock", herr_dir / ".ledger-transaction.json"


@contextmanager
def ledger_lock(lock_path: Path, timeout: float = 10.0) -> Iterator[None]:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    payload = json.dumps({"pid": os.getpid(), "createdAt": iso()})
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise RuntimeError(f"ledger lock is held: {lock_path}; use recover --clear-stale-lock only after verifying its owner")
            time.sleep(0.1)
    try:
        yield
    finally:
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    temp = path.with_name(path.name + f".{os.getpid()}.tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def atomic_text(path: Path, value: str) -> None:
    temp = path.with_name(path.name + f".{os.getpid()}.tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(value)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def unresolved_placeholders(text: str) -> list[str]:
    """Template fields still to be filled, in document order.

    Two exemptions, both there because the checker was rejecting measured evidence and teaching
    authors to reword results rather than record them.

    A bracketed run containing no letter is evidence: an array index quoted from a validator
    message, a numeric range, a date, a footnote marker.

    A bracket opened directly after a word character or a closing bracket is a subscript, not a
    field: `fx["line"]["confluence_sources"]` quoted in a gap row is code, and the second bracket of
    a chained subscript follows `]` rather than a word character. A template field is always opened
    after a space, a pipe or the start of a line; none of the 378 bracketed fields in the
    distributable templates is exempted by either rule, which is what keeps the guard's reach.
    """
    values: list[str] = []
    for match in PLACEHOLDER_RE.finditer(text):
        value = match.group(1).strip()
        if value.lower() in {"x", ""} or not any(character.isalpha() for character in value):
            continue
        if match.start() and SUBSCRIPT_PREFIX_RE.match(text[match.start() - 1]):
            continue
        values.append(value)
    return values


def completed_markdown_errors(path: Path, required_values: tuple[str, ...]) -> list[str]:
    if not path.is_file():
        return [f"missing required completed record: {path}"]
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"record is not UTF-8: {path}: {exc}"]
    errors: list[str] = []
    first_heading = next((line.strip() for line in content.splitlines() if line.strip()), "")
    if "TEMPLATE" in first_heading.upper():
        errors.append(f"record still identifies itself as a template: {path}")
    placeholders = unresolved_placeholders(content)
    if placeholders:
        preview = ", ".join(repr(value) for value in placeholders[:5])
        errors.append(f"record has unresolved placeholders: {path}: {preview}{' ...' if len(placeholders) > 5 else ''}")
    for value in required_values:
        if value not in content:
            errors.append(f"record does not contain required value {value!r}: {path}")
    return errors


def abandonment_record_errors(path: Path, args: argparse.Namespace) -> list[str]:
    """What an abandoned cycle's record must carry, which is not what a closed one must carry.

    A cycle abandoned before the first remedy edit has nothing to record, and that is the commonest
    reason to abandon. Requiring the completed-record check there made abandonment impossible for the
    case it exists to serve: an adopting project hit exactly this and closed a cycle as no-change
    instead, recording work that was never done (cycle EVAL-0031).

    What abandonment always needs is an intact trail: a readable record naming the run and the cycle.
    What it needs additionally, when changes were kept, is the full account. A disposition of
    retained-with-justification means something survives in the tree, and something that survives
    unexplained is the state this method exists to prevent.
    """
    if args.disposition == "retained-with-justification":
        return completed_markdown_errors(path, (args.run_id, args.cycle_id, "abandoned", args.disposition))
    if not path.is_file():
        return [f"missing required record: {path}"]
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"record is not UTF-8: {path}: {exc}"]
    return [f"record does not contain required value {value!r}: {path}"
            for value in (args.run_id, args.cycle_id) if value not in content]


def append_event(path: Path, event: dict[str, Any], *, check_stale: bool = False) -> None:
    rows, parse_errors = read_ledger(path)
    candidate = rows + [event]
    errors = parse_errors + validate_rows(candidate, check_stale=check_stale)
    if errors:
        raise ValueError("candidate ledger is invalid:\n- " + "\n- ".join(errors))
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def find_run(rows: list[dict[str, Any]], run_id: str) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("runId") == run_id]


def git_revision(project_root: Path) -> str:
    result = subprocess.run(["git", "-C", str(project_root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5, check=False)
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else "unavailable-no-git-revision"


def command_validate(args: argparse.Namespace) -> int:
    ledger, _, _ = root_paths(args.root)
    errors = validate_ledger_file(ledger, check_stale=not args.allow_expired_lease)
    if errors:
        print("HERR ledger validation: FAIL")
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"HERR ledger validation: PASS ({ledger})")
    return 0


def command_init_ledger(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    (ledger.parent / "cycles").mkdir(parents=True, exist_ok=True)
    (ledger.parent / "runs").mkdir(parents=True, exist_ok=True)
    with ledger_lock(lock):
        if ledger.exists():
            raise ValueError(f"refusing to overwrite existing ledger: {ledger}")
        timestamp = now()
        meta = {
            "type":"meta", "schemaVersion":2, "eventId":event_id(), "at":iso(timestamp),
            "bundleVersion":BUNDLE_VERSION, "ledgerId":f"LEDGER-{uuid.uuid4().hex}",
            "createdAt":timestamp.date().isoformat(), "predecessor":args.predecessor,
        }
        with ledger.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(meta, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    print(meta["ledgerId"])
    return 0


def command_start_run(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    with ledger_lock(lock):
        rows, errors = read_ledger(ledger)
        errors += validate_rows(rows)
        if errors:
            raise ValueError("existing ledger is invalid:\n- " + "\n- ".join(errors))
        run_id = f"RUN-{now().strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
        event = {"type":"run-started","schemaVersion":2,"eventId":event_id(),"at":iso(),"runId":run_id,"actor":args.actor,"requestedBudget":args.budget,"leaseSeconds":args.lease_seconds,"bundleVersion":BUNDLE_VERSION,"baseRevision":args.base_revision or git_revision(args.root)}
        append_event(ledger, event)
    print(run_id)
    return 0


def cycle_template(project_root: Path, event: dict[str, Any]) -> str:
    source = project_root / "Project_Instructions" / "10_HERR_EVAL_CYCLE_TEMPLATE.md"
    text = source.read_text(encoding="utf-8")
    replacements = {"[RUN-ID]":event["runId"], "[EVAL-NNNN]":event["cycleId"], "[ISO-8601 timestamp]":event["at"], "[TERM-ID]":event["targetId"], "[GAP-ID]":event["gapId"]}
    for old, new in replacements.items():
        text = text.replace(old, str(new))
    return text


def command_claim_cycle(args: argparse.Namespace) -> int:
    ledger, lock, txn = root_paths(args.root)
    with ledger_lock(lock):
        rows, errors = read_ledger(ledger)
        errors += validate_rows(rows)
        if errors:
            raise ValueError("existing ledger is invalid:\n- " + "\n- ".join(errors))
        run_events = find_run(rows, args.run_id)
        if not run_events or run_events[0].get("type") != "run-started" or any(e.get("type") == "run-closed" for e in run_events):
            raise ValueError("run does not exist or is already closed")
        numbers = [int(match.group(1)) for row in rows if (match := CYCLE_RE.fullmatch(str(row.get("cycleId", ""))))]
        # A successor ledger starts empty, so numbering must consult the predecessor the meta row
        # names or it restarts at EVAL-0001 and collides with history that is still on disk.
        numbers.extend(predecessor_cycle_numbers(args.root, rows))
        cycle_id = f"EVAL-{max(numbers, default=0) + 1:04d}"
        lease = iso(now() + timedelta(seconds=run_events[0]["leaseSeconds"]))
        event = {
            "type":"registered","schemaVersion":2,"eventId":event_id(),"at":iso(),"runId":args.run_id,"cycleId":cycle_id,"actor":args.actor,"leaseUntil":lease,
            "targetId":args.target_id,"gapId":args.gap_id,"severity":args.severity,"lever":args.lever,
            "prediction":{"direction":args.direction,"magnitude":args.magnitude},
            "falsifier":{"measure":args.measure,"wrongWhen":args.wrong_when,"minimumMeaningfulChange":args.minimum_meaningful_change,"uncertainty":args.uncertainty},
            "gates":args.gates,"tripwires":args.tripwires,"evidence":f"HERR_Cycles/cycles/{cycle_id}.md","checkpoint":args.checkpoint,
        }
        if args.accept_tripwire_cost:
            event["acceptedTripwireCost"] = [
                {"tripwireId":trip, "compensatingGapId":gap, "reason":reason}
                for trip, gap, reason in args.accept_tripwire_cost
            ]
        candidate_errors = validate_rows(rows + [event], check_stale=False)
        if candidate_errors:
            raise ValueError("cycle claim is invalid:\n- " + "\n- ".join(candidate_errors))
        evidence_path = args.root / event["evidence"]
        if evidence_path.exists():
            # command_recover already guards its own write with `if not evidence.exists()`; this one
            # did not, so claiming EVAL-0001 in a successor ledger overwrote the real EVAL-0001
            # record with a blank template, exit 0, no warning. Following the migration UPGRADING.md
            # prescribes destroyed evidence (cycle EVAL-0036).
            raise ValueError(f"refusing to overwrite existing evidence record: {evidence_path}")
        transaction = {"operation":"claim-cycle","event":event,"evidence":event["evidence"]}
        atomic_json(txn, transaction)
        append_event(ledger, event)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_text(evidence_path, cycle_template(args.root, event))
        txn.unlink()
    print(cycle_id)
    return 0


def command_close_cycle(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    payload = json.loads(args.result.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("result JSON must be an object")
    base = {"type":"outcome","schemaVersion":2,"eventId":event_id(),"at":iso(),"runId":args.run_id,"cycleId":args.cycle_id,"actor":args.actor}
    event = payload | base
    with ledger_lock(lock):
        rows, errors = read_ledger(ledger)
        errors += validate_rows(rows, check_stale=False)
        candidate_errors = errors + validate_rows(rows + [event], check_stale=False)
        if candidate_errors:
            raise ValueError("cycle outcome is invalid:\n- " + "\n- ".join(dict.fromkeys(candidate_errors)))
        evidence_path = args.root / str(event["evidence"])
        record_errors = completed_markdown_errors(
            evidence_path, (args.run_id, args.cycle_id, str(event["outcome"]), str(event["changeDisposition"]))
        )
        if record_errors:
            raise ValueError("cycle evidence is incomplete:\n- " + "\n- ".join(record_errors))
        append_event(ledger, event)
    print(event["eventId"])
    return 0


def predecessor_cycle_numbers(root: Path, rows: list[dict[str, Any]]) -> list[int]:
    """Cycle numbers already used in the ledger this one succeeds.

    Succession leaves the predecessor's records on disk under their original IDs. Numbering from the
    successor alone reissues EVAL-0001 while EVAL-0001.md still exists, which is how the migration
    the method prescribes came to destroy evidence (cycle EVAL-0036). A predecessor that is missing
    or unreadable contributes nothing rather than raising: it is history, not a dependency.
    """
    meta = next((row for row in rows if row.get("type") == "meta"), None)
    reference = (meta or {}).get("predecessor")
    if not isinstance(reference, str) or not reference:
        return []
    path = root / reference
    if not path.is_file():
        return []
    numbers: list[int] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            match = CYCLE_RE.fullmatch(str(json.loads(line).get("cycleId", "")))
            if match:
                numbers.append(int(match.group(1)))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return numbers
    return numbers


def command_abandon_cycle(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    event = {"type":"cycle-abandoned","schemaVersion":2,"eventId":event_id(),"at":iso(),"runId":args.run_id,"cycleId":args.cycle_id,"actor":args.actor,"reason":args.reason,"changeDisposition":args.disposition}
    with ledger_lock(lock):
        evidence_path = args.root / f"HERR_Cycles/cycles/{args.cycle_id}.md"
        record_errors = abandonment_record_errors(evidence_path, args)
        if record_errors:
            raise ValueError("abandonment evidence is incomplete:\n- " + "\n- ".join(record_errors))
        append_event(ledger, event)
    print(event["eventId"])
    return 0


def command_close_run(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    with ledger_lock(lock):
        rows, errors = read_ledger(ledger)
        errors += validate_rows(rows, check_stale=False)
        if errors:
            raise ValueError("existing ledger is invalid:\n- " + "\n- ".join(errors))
        run_events = find_run(rows, args.run_id)
        registered = [e for e in run_events if e.get("type") == "registered"]
        completed = [e for e in run_events if e.get("type") == "outcome"]
        report = f"HERR_Cycles/runs/{args.run_id}.md"
        event = {"type":"run-closed","schemaVersion":2,"eventId":event_id(),"at":iso(),"runId":args.run_id,"actor":args.actor,"stopCondition":args.stop_condition,"cyclesRegistered":len(registered),"cyclesCompleted":len(completed),"report":report}
        candidate_errors = validate_rows(rows + [event], check_stale=False)
        if candidate_errors:
            raise ValueError("run closure is invalid:\n- " + "\n- ".join(candidate_errors))
        report_path = args.root / report
        record_errors = completed_markdown_errors(report_path, (args.run_id, args.stop_condition))
        if record_errors:
            raise ValueError(
                "run report is incomplete; create and complete it from "
                "Project_Instructions/11_HERR_RUN_REPORT_TEMPLATE.md before closing:\n- "
                + "\n- ".join(record_errors)
            )
        append_event(ledger, event, check_stale=False)
    print(event["eventId"])
    return 0


def command_correct_event(args: argparse.Namespace) -> int:
    ledger, lock, _ = root_paths(args.root)
    event = {
        "type":"correction", "schemaVersion":2, "eventId":event_id(), "at":iso(),
        "actor":args.actor, "correctsEventId":args.event_id, "reason":args.reason,
        "replacement":{"field":args.field, "value":args.value},
    }
    with ledger_lock(lock):
        append_event(ledger, event, check_stale=False)
    print(event["eventId"])
    return 0


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def command_recover(args: argparse.Namespace) -> int:
    ledger, lock, txn = root_paths(args.root)
    if args.clear_stale_lock and lock.exists():
        try:
            info = json.loads(lock.read_text(encoding="utf-8"))
            created = datetime.fromisoformat(info["createdAt"].replace("Z", "+00:00"))
            age = (now() - created).total_seconds()
            pid = int(info.get("pid", -1))
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot prove lock is stale: {exc}") from exc
        if age < args.stale_after or pid_alive(pid):
            raise ValueError(f"refusing to clear lock: age={age:.0f}s pid={pid} still appears active")
        lock.unlink()
        print("cleared stale ledger lock")
    with ledger_lock(lock):
        if txn.exists():
            transaction = json.loads(txn.read_text(encoding="utf-8"))
            event = transaction.get("event")
            if transaction.get("operation") != "claim-cycle" or not isinstance(event, dict):
                raise ValueError("unknown transaction journal; manual review required")
            rows, errors = read_ledger(ledger)
            if errors:
                raise ValueError("ledger cannot be recovered while JSON is invalid")
            if not any(row.get("eventId") == event.get("eventId") for row in rows):
                append_event(ledger, event)
            evidence = args.root / str(transaction["evidence"])
            if not evidence.exists():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                atomic_text(evidence, cycle_template(args.root, event))
            txn.unlink()
            print(f"recovered transaction for {event.get('cycleId')}")
        errors = validate_ledger_file(ledger)
        stale = [error for error in errors if "expired lease" in error]
        other = [error for error in errors if "expired lease" not in error]
        if other:
            raise ValueError("ledger has non-recoverable validation errors:\n- " + "\n- ".join(other))
        for item in stale:
            print(f"STALE: {item}")
        if not stale and not txn.exists():
            print("no recovery action required")
    return 0 if not stale else 2


def command_status(args: argparse.Namespace) -> int:
    ledger, _, txn = root_paths(args.root)
    rows, errors = read_ledger(ledger)
    validation_errors = errors + validate_rows(rows)
    payload = {
        "valid": not validation_errors,
        "errors": validation_errors,
        "openRuns": [row["runId"] for row in rows if row.get("type") == "run-started" and not any(e.get("type") == "run-closed" and e.get("runId") == row.get("runId") for e in rows)],
        "openCycles": [row["cycleId"] for row in rows if row.get("type") == "registered" and not any(e.get("type") in {"outcome", "cycle-abandoned"} and e.get("cycleId") == row.get("cycleId") for e in rows)],
        "transactionJournal": txn.exists(),
    }
    print(json.dumps(payload, indent=2))
    return 0 if payload["valid"] else 1


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--root", type=Path, default=Path.cwd(), help="adopting project root")
    commands = result.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate")
    validate.add_argument("--allow-expired-lease", action="store_true")
    validate.set_defaults(func=command_validate)

    init_ledger = commands.add_parser("init-ledger")
    init_ledger.add_argument("--predecessor", default=None)
    init_ledger.set_defaults(func=command_init_ledger)

    start = commands.add_parser("start-run")
    start.add_argument("--actor", required=True); start.add_argument("--budget", required=True, type=int)
    start.add_argument("--lease-seconds", type=int, default=3600); start.add_argument("--base-revision")
    start.set_defaults(func=command_start_run)

    claim = commands.add_parser("claim-cycle")
    claim.add_argument("--run-id", required=True); claim.add_argument("--actor", required=True)
    claim.add_argument("--target-id", required=True); claim.add_argument("--gap-id", required=True)
    claim.add_argument("--severity", required=True, choices=["Critical", "High", "Medium", "Low"])
    claim.add_argument("--lever", required=True); claim.add_argument("--direction", required=True, choices=["increase", "decrease", "hold"])
    claim.add_argument("--magnitude", required=True); claim.add_argument("--measure", required=True)
    claim.add_argument("--wrong-when", required=True); claim.add_argument("--minimum-meaningful-change", required=True)
    claim.add_argument("--uncertainty", required=True); claim.add_argument("--gates", nargs="*", default=[])
    claim.add_argument("--tripwires", nargs="*", default=[]); claim.add_argument("--checkpoint", required=True)
    claim.add_argument(
        "--accept-tripwire-cost", nargs=3, action="append", default=[],
        metavar=("TRIP-ID", "GAP-ID", "REASON"),
        help="declare, before the first remedy edit, that this lever is expected to degrade TRIP-ID; "
             "GAP-ID carries the remaining work. Repeatable, but never for every registered tripwire.",
    )
    claim.set_defaults(func=command_claim_cycle)

    close_cycle = commands.add_parser("close-cycle")
    close_cycle.add_argument("--run-id", required=True); close_cycle.add_argument("--cycle-id", required=True)
    close_cycle.add_argument("--actor", required=True); close_cycle.add_argument("--result", type=Path, required=True)
    close_cycle.set_defaults(func=command_close_cycle)

    abandon = commands.add_parser("abandon-cycle")
    abandon.add_argument("--run-id", required=True); abandon.add_argument("--cycle-id", required=True)
    abandon.add_argument("--actor", required=True); abandon.add_argument("--reason", required=True)
    abandon.add_argument("--disposition", choices=sorted(DISPOSITIONS - {"accepted"}), required=True)
    abandon.set_defaults(func=command_abandon_cycle)

    close_run = commands.add_parser("close-run")
    close_run.add_argument("--run-id", required=True); close_run.add_argument("--actor", required=True)
    close_run.add_argument("--stop-condition", choices=sorted(STOP_CONDITIONS), required=True)
    close_run.set_defaults(func=command_close_run)

    correct = commands.add_parser("correct-event")
    correct.add_argument("--actor", required=True); correct.add_argument("--event-id", required=True)
    correct.add_argument("--field", choices=sorted(CORRECTABLE_FIELDS), required=True)
    correct.add_argument("--value", required=True); correct.add_argument("--reason", required=True)
    correct.set_defaults(func=command_correct_event)

    recover = commands.add_parser("recover")
    recover.add_argument("--clear-stale-lock", action="store_true"); recover.add_argument("--stale-after", type=int, default=3600)
    recover.set_defaults(func=command_recover)
    status = commands.add_parser("status"); status.set_defaults(func=command_status)
    return result


def main() -> int:
    args = parser().parse_args()
    args.root = args.root.resolve()
    try:
        return int(args.func(args))
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"HERR ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
