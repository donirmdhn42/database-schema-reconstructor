"""Statement splitting that respects quotes, comments and dollar-quoting.

The splitter is incremental: feed it chunks of a file and it yields complete
statements with their starting line number. Data statements in a dump are
never executed; callers classify and skip them.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

_DELIMITER_RE = re.compile(r"(?im)^\s*DELIMITER\s+(\S+)\s*$")


class StatementSplitter:
    def __init__(self) -> None:
        self._buffer = ""
        self._line = 1
        self._delimiter = ";"

    def feed(self, chunk: str) -> Iterator[tuple[str, int]]:
        self._buffer += chunk
        yield from self._drain(final=False)

    def finish(self) -> Iterator[tuple[str, int]]:
        yield from self._drain(final=True)

    def _drain(self, final: bool) -> Iterator[tuple[str, int]]:
        while True:
            stmt, consumed, start_line = self._next(final)
            if stmt is None:
                return
            self._line += self._buffer[:consumed].count("\n")
            self._buffer = self._buffer[consumed:]
            if stmt.strip():
                yield stmt, start_line

    def _next(self, final: bool) -> tuple[str | None, int, int]:
        buf = self._buffer
        start_line = self._line
        i = 0
        n = len(buf)
        # Skip leading whitespace/comments-only prefixes for line accounting
        # is handled by the caller counting newlines in consumed text.
        while i < n:
            ch = buf[i]
            two = buf[i : i + 2]
            if two == "--" and (i + 2 >= n or buf[i + 2] in " \t\r\n"):
                end = buf.find("\n", i)
                if end == -1:
                    return (buf, n, start_line) if final else (None, 0, start_line)
                i = end + 1
                continue
            if ch == "#":
                end = buf.find("\n", i)
                if end == -1:
                    return (buf, n, start_line) if final else (None, 0, start_line)
                i = end + 1
                continue
            if two == "/*":
                end = buf.find("*/", i + 2)
                if end == -1:
                    return (buf, n, start_line) if final else (None, 0, start_line)
                i = end + 2
                continue
            if ch in "'\"`":
                end = self._quoted_end(buf, i, ch)
                if end is None:
                    return (buf, n, start_line) if final else (None, 0, start_line)
                i = end
                continue
            if ch == "[":
                end = buf.find("]", i + 1)
                if end == -1:
                    return (buf, n, start_line) if final else (None, 0, start_line)
                i = end + 1
                continue
            if ch == "$":
                tag_end = self._dollar_tag_end(buf, i)
                if tag_end is not None:
                    tag = buf[i:tag_end]
                    close = buf.find(tag, tag_end)
                    if close == -1:
                        return (buf, n, start_line) if final else (None, 0, start_line)
                    i = close + len(tag)
                    continue
                i += 1
                continue
            if buf.startswith(self._delimiter, i):
                return buf[:i], i + len(self._delimiter), start_line
            i += 1
        if final and buf.strip():
            return buf, n, start_line
        return None, 0, start_line

    @staticmethod
    def _quoted_end(buf: str, start: int, quote: str) -> int | None:
        i = start + 1
        n = len(buf)
        while i < n:
            ch = buf[i]
            if ch == "\\" and quote == "'":
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and buf[i + 1] == quote:  # doubled quote escape
                    i += 2
                    continue
                return i + 1
            i += 1
        return None

    @staticmethod
    def _dollar_tag_end(buf: str, start: int) -> int | None:
        match = re.match(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$", buf[start:])
        if not match:
            return None
        return start + match.end()


def split_statements(text: str) -> Iterator[tuple[str, int]]:
    """Split SQL text into (statement, start_line) pairs.

    Handles MySQL ``DELIMITER`` directives by rewriting the active delimiter.
    """
    # DELIMITER directives only appear at line starts in dump files; handle
    # them by segmenting the text before incremental splitting.
    pos = 0
    line = 1
    splitter = StatementSplitter()
    for match in _DELIMITER_RE.finditer(text):
        segment = text[pos : match.start()]
        for stmt, stmt_line in _feed_all(splitter, segment):
            yield stmt, line + stmt_line - 1
        line += segment.count("\n")
        splitter._delimiter = match.group(1)
        line += text[match.start() : match.end()].count("\n")
        pos = match.end()
    segment = text[pos:]
    for stmt, stmt_line in _feed_all(splitter, segment):
        yield stmt, line + stmt_line - 1


def _feed_all(splitter: StatementSplitter, text: str) -> Iterator[tuple[str, int]]:
    yield from splitter.feed(text)
    yield from splitter.finish()
    splitter._buffer = ""
    splitter._line = 1


def iter_file_statements(
    path: str, chunk_size: int = 65536
) -> Iterator[tuple[str, int]]:
    """Stream statements from a file without loading it whole.

    Note: ``DELIMITER`` directives are only honored by :func:`split_statements`;
    dump files using them should be read through that path. Files without
    such directives (the common case, including large data dumps) stream.
    """
    splitter = StatementSplitter()
    with open(path, encoding="utf-8", errors="replace") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            yield from splitter.feed(chunk)
    yield from splitter.finish()
