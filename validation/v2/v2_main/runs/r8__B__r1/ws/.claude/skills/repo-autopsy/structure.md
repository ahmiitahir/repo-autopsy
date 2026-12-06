# Structure rules (complexity, layering, duplication)

Evidence: matched study, Holm-significant and still present after adjusting for repository size. LLM-signal repositories had more complex functions (share of functions above complexity 10: Cliff's d 0.46; 90th-percentile complexity: d 0.37). Human repositories had more import cycles and more duplicated code. The effects were larger in Python pairs than in JS/TS pairs.

## Complexity
- Keep cyclomatic complexity at 10 or lower per function. A function with more than three levels of nesting or more than one screen of code is a candidate for splitting.
- Split by decision, not by line count: move each branch of a long `if/elif` chain into a named function or a lookup table.
- Prefer early returns over deep nesting.

```python
# Avoid: nested branching, complexity grows with every new case
def price(order):
    if order.type == "retail":
        if order.qty > 10:
            return order.base * 0.9
        return order.base
    elif order.type == "wholesale":
        return order.base * 0.7
    return order.base

# Prefer: one decision per function, table for cases
DISCOUNT = {"retail": 1.0, "wholesale": 0.7}

def price(order):
    rate = DISCOUNT.get(order.type, 1.0)
    if order.type == "retail" and order.qty > 10:
        rate = 0.9
    return order.base * rate
```

## Layering and cycles
- Decide layers before coding and write them down. Dependencies point one way only.
- A module never imports from a layer above it. If two modules need each other, move the shared part into a third module below both.
- Break a cycle by extracting an interface or shared types module, or by passing the dependency in as an argument.
- After adding imports, check for cycles (see `checks.md`). Do not rely on your own reading of the code to find them.

## Duplication
- When a block appears a second time, extract a function. Do not copy a block more than once.
- Do not extract two blocks that only look alike; if they will change for different reasons, leave them separate.
