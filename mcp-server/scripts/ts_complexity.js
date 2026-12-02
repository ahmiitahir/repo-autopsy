// Cyclomatic complexity per function for TypeScript/JavaScript, using the TypeScript compiler found in the project's node_modules.
// Usage: node ts_complexity.js <project dir>   -> prints JSON {functions:[{file,name,line,cc}]}
const fs = require("fs"), path = require("path");
const root = path.resolve(process.argv[2]);
// Usage: node ts_complexity.js <project dir> [fallback dir with a TypeScript 5.x in node_modules]
// TypeScript 7 (native port) has no JS compiler API, so a fallback copy is used when the project's own one lacks it.
let ts;
for (const base of [root, ...process.argv.slice(3).map((a) => path.resolve(a))]) {
  if (!base) continue;
  try { const m = require(require.resolve("typescript", { paths: [base] })); if (m && m.ScriptTarget && m.createSourceFile) { ts = m; break; } } catch (e) { /* try next */ }
}
if (!ts) { console.log(JSON.stringify({ error: "no usable typescript compiler API found" })); process.exit(0); }
const SKIP = new Set(["node_modules", "dist", "build", ".git", ".claude", "coverage"]);
const files = [];
(function walk(d) {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    if (SKIP.has(e.name)) continue;
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p);
    else if (/\.(ts|tsx|js|mjs|cjs)$/.test(e.name) && !/\.d\.ts$/.test(e.name)) files.push(p);
  }
})(root);
const isFn = (n) => ts.isFunctionDeclaration(n) || ts.isMethodDeclaration(n) || ts.isArrowFunction(n) || ts.isFunctionExpression(n) || ts.isConstructorDeclaration(n) || ts.isGetAccessorDeclaration(n) || ts.isSetAccessorDeclaration(n);
const out = [];
for (const f of files) {
  const rel = path.relative(root, f).split(path.sep).join("/");
  const sf = ts.createSourceFile(f, fs.readFileSync(f, "utf8"), ts.ScriptTarget.Latest, true);
  const visit = (n) => {
    if (isFn(n) && n.body) {
      let cc = 1;
      const count = (m) => {
        if (m !== n && isFn(m)) return; // nested functions are counted on their own
        switch (m.kind) {
          case ts.SyntaxKind.IfStatement: case ts.SyntaxKind.ForStatement: case ts.SyntaxKind.ForInStatement: case ts.SyntaxKind.ForOfStatement:
          case ts.SyntaxKind.WhileStatement: case ts.SyntaxKind.DoStatement: case ts.SyntaxKind.CaseClause: case ts.SyntaxKind.CatchClause: case ts.SyntaxKind.ConditionalExpression:
            cc++; break;
          case ts.SyntaxKind.BinaryExpression: {
            const k = m.operatorToken.kind;
            if (k === ts.SyntaxKind.AmpersandAmpersandToken || k === ts.SyntaxKind.BarBarToken || k === ts.SyntaxKind.QuestionQuestionToken) cc++;
          }
        }
        ts.forEachChild(m, count);
      };
      ts.forEachChild(n, count);
      let name = n.name && n.name.getText ? n.name.getText(sf) : "(anonymous)";
      if (name === "(anonymous)" && n.parent && ts.isVariableDeclaration(n.parent)) name = n.parent.name.getText(sf);
      out.push({ file: rel, name, line: sf.getLineAndCharacterOfPosition(n.getStart()).line + 1, cc });
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
}
console.log(JSON.stringify({ functions: out }));
