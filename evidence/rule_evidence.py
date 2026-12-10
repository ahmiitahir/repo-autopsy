"""Phase 1: per-rule, per-language evidence from the matched corpus.
Usage: python rule_evidence.py <research_repo_root> <out_dir>
Counts every static-analysis rule by arm (LLM-signal vs human) within the 144 matched pairs,
as findings, as number of repositories affected, and as paired repository counts."""
import sys, json, pandas as pd, collections
ROOT, OUT = sys.argv[1], sys.argv[2]
pairs = pd.read_csv(f'{ROOT}/data/matched_pairs.csv')
def rid(n): return n.replace('/', '__', 1)
rows = []
for _, p in pairs.iterrows():
    for arm, name in (('vibe', p.vibe_repo), ('human', p.human_repo)):
        rows.append(dict(pair=p.pair_id, family=p.family, arm=arm, repo=rid(name)))
R = pd.DataFrame(rows)
find, osvrows, loc = [], [], {}
for repo in R.repo.unique():
    try:
        rec = json.load(open(f'{ROOT}/results/{repo}/record.json'))
        dg = json.load(open(f'{ROOT}/results/{repo}/digest.json'))
    except Exception:
        continue
    loc[repo] = rec['native']['source_loc']
    for f in dg.get('semgrep_src', []):
        find.append(dict(repo=repo, lang=f['rule'].split('.')[0], rule=f['rule'].split('.')[-1], full_rule=f['rule'], sev=f['sev'], cat=f.get('cat'), path=f['path']))
    for o in dg.get('osv', []):
        osvrows.append(dict(repo=repo, eco=o['eco'], name=o['name'], ver=o['ver'], sev=float(o['max_sev'] or 0)))
F = pd.DataFrame(find).merge(R, on='repo'); O = pd.DataFrame(osvrows).merge(R, on='repo')
R['loc'] = R.repo.map(loc); R = R.dropna(subset=['loc'])
print('repos with data', len(R), 'of', len(pairs) * 2)
tot = R.groupby(['family', 'arm']).agg(repos=('repo', 'nunique'), kloc=('loc', lambda x: x.sum() / 1000)).reset_index()
g = F.groupby(['lang', 'rule', 'arm']).agg(findings=('path', 'size'), repos=('repo', 'nunique')).unstack('arm', fill_value=0)
g.columns = [f'{a}_{b}' for a, b in g.columns]; g = g.reset_index()
for c in ['findings_vibe', 'findings_human', 'repos_vibe', 'repos_human']:
    if c not in g: g[c] = 0
g['total'] = g.findings_vibe + g.findings_human
# concentration: share of a rule's findings from its single largest repo (guards against one repo dominating)
top = F.groupby(['lang', 'rule', 'repo']).size().groupby(['lang', 'rule']).max().rename('max_one_repo').reset_index()
g = g.merge(top, on=['lang', 'rule']); g['top_repo_share'] = (g.max_one_repo / g.total).round(2)
g.sort_values(['lang', 'total'], ascending=[True, False]).to_csv(f'{OUT}/semgrep_by_language_rule.csv', index=False)
tot.to_csv(f'{OUT}/arm_totals.csv', index=False)
# dependencies: most frequently vulnerable packages
d = O[O.sev >= 7].groupby(['eco', 'name', 'arm']).repo.nunique().unstack('arm', fill_value=0).reset_index()
d['total'] = d.get('vibe', 0) + d.get('human', 0)
d.sort_values('total', ascending=False).head(40).to_csv(f'{OUT}/osv_high_severity_packages.csv', index=False)
print(tot.to_string())

# paired presence test per rule (exact McNemar over matched pairs), Holm across rules with >=8 affected repos
from scipy.stats import binomtest
pres = F.groupby(['rule', 'pair', 'arm']).size().unstack('arm', fill_value=0) > 0
out = []
for rule, sub in pres.groupby(level=0):
    sub = sub.droplevel(0).reindex(pairs.pair_id.unique(), fill_value=False)
    v = sub.get('vibe', pd.Series(False, index=sub.index)); h = sub.get('human', pd.Series(False, index=sub.index))
    b = int((v & ~h).sum()); c = int((~v & h).sum())
    if b + c + int((v & h).sum()) < 8: continue
    p = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    out.append(dict(rule=rule, pairs_vibe_only=b, pairs_human_only=c, pairs_both=int((v & h).sum()), p=p))
T = pd.DataFrame(out).sort_values('p'); m = len(T)
T['p_holm'] = [min(1, p * (m - i)) for i, p in enumerate(T.p)]
T['p_holm'] = T.p_holm.cummax().clip(upper=1)
T.to_csv(f'{OUT}/semgrep_rule_paired_tests.csv', index=False)
print(T.head(12).to_string(index=False), '\nrules tested', m)
