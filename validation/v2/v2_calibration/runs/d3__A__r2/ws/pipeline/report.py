"""Formats a pipeline result as a text report."""


def format_report(path, order, text, metrics):
    lines = [f"File: {path}", f"Plugins: {' -> '.join(order)}",
             f"Output length: {len(text)} chars"]
    for key, value in metrics.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)
