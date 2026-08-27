# HERR evidence data handling

Version: 2.3.4 · Standing project instruction

HERR evidence is designed for review, not as a dump of execution context. Store the minimum data
needed to reproduce a conclusion and prefer stable references plus checksums over copied raw data.

## Classification

Classify each evidence source as `public`, `internal`, `confidential` or `restricted` before it is
persisted. `restricted` includes credentials, authentication material, private keys, regulated or
special-category personal data, production payloads and unredacted customer content.

## Storage rules

- Never place secrets, tokens, passwords, private keys or session material in a ledger, cycle
  record, run report, scorecard, prompt transcript, screenshot or committed log.
- Do not persist raw personal data when a redacted aggregate, synthetic fixture, record ID,
  checksum or access-controlled external reference proves the same fact.
- Sanitize commands and excerpts. Store the smallest decisive output, not an entire terminal or
  model transcript.
- Evidence references name classification, source, observation time and redaction performed.
- A checksum proves identity, not truth. Record the measurement or review method separately.
- Keep sensitive evidence outside the repository when repository access is broader than the data's
  authorized audience. Store only an access-controlled reference in HERR records.
- Follow the adopting project's retention and erasure policy. If none exists, create an owner
  decision; do not invent a retention period.

## Review and disposal

Before closing a cycle, scan changed HERR records for credentials and unnecessary personal data.
When evidence expires or must be erased, append a correction noting the removed reference and
reason; do not retain a sensitive copy merely to preserve append-only history. Repository history
cleanup is destructive and requires the project's authorized procedure.
