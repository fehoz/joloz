# joloz design notes

These design notes explain why joloz keeps its type diff report sorted, small and free of runtime dependencies.

Goals: type diff for CSV files, nothing else.

- Deterministic output: findings are sorted before printing.
- No network access and no dependencies.
- RFC 4180 is followed loosely; quoted newlines inside fields are common, so the parser treats that case explicitly.
