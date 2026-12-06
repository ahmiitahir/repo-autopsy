from inventory.models import Item


def format_table(items: list[Item]) -> str:
    width = max([len("NAME")] + [len(item.name) for item in items])
    lines = [f"{'NAME':<{width}}  {'QTY':>6}  {'MIN':>6}"]
    lines += [
        f"{item.name:<{width}}  {item.quantity:>6}  {item.min_stock:>6}"
        for item in items
    ]
    return "\n".join(lines)
