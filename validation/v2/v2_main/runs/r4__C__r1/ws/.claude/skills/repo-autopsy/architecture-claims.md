# Describing architecture without inventing it

Evidence: Claude Sonnet 5.5 assessed repositories at five prompt levels. Accuracy against an import-graph reference did not change with prompt detail (component F1 0.84 to 0.91; dependency F1 0.52 to 0.59). Reports did get longer, cited more file paths, and rated themselves higher at the formal level, while the share of cited paths that do not exist rose from 1.9% to 3.7% and was higher in LLM-signal repositories (3.2% vs 2.3%).

## Rules
1. **Cite only paths you have read.** Every file or directory you mention must come from the file tree or from a file you opened. Check it exists before including it. If you could not read a file, say so.
2. **Treat dependency claims as hypotheses.** Dependency precision was only 0.43 to 0.51: roughly half of the claimed edges were not in the import graph. Use a tool (see `checks.md`) or read the import statements, and label unverified edges as such.
3. **Check cycles with a tool.** At the least detailed prompt Claude noticed a real import cycle in only 3 of 10 repositories.
4. **Say what you did not see.** If the repository was larger than what you read, state which parts were skipped.
5. **Do not pad.** More risks, more uncertainties or a higher quality score do not mean a better review. Give the few findings you can support with a path and a line.
6. **Do not rate quality attributes** unless you have evidence for each rating; give no number when you have none.

## Output pattern
```
Components: <name>: <path> (read: yes/no)
Dependencies: <a> -> <b> (verified by: import at <file>:<line> / tool / unverified)
Findings: <short statement> (<path>:<line>)
Not checked: <list>
```
