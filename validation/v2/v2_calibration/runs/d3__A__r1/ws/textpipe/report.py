"""Formats the pipeline result as a text report."""


def build_report(order, original, result, stats):
    lines = ["== Report ==", "Plugins: " + " -> ".join(order),
             f"Input chars: {len(original)}", f"Output chars: {len(result)}"]
    for key in sorted(stats):
        lines.append(f"{key}: {stats[key]}")
    lines.append("Output preview: " + result[:60].replace("\n", " "))
    return "\n".join(lines)
