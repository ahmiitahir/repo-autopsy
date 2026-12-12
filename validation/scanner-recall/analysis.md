# Scanner recall against real vulnerabilities

Preregistered in `PREREGISTRATION_scanner_recall.md`. Scanner version 0.2.5, bandit and semgrep off.

## Funnel

| stage | count |
|---|---|
| targets in `targets.csv` | 258 |
| fetch failed | 2 |
| no scannable file in fix | 21 |
| scored | 226 |
| timeout | 9 |
| **in the denominator** | **247** |

Excluded (could not be placed in the vulnerable state): 2 fetch failed, 9 timeout.

## Primary outcome

**Class-matched line hit: 18 of 247 (7%).** A finding from a rule that claims this vulnerability class, on a file the fix touched, within 10 lines of a line the fix changed.

| outcome | count | share |
|---|---|---|
| class-matched line hit (primary) | 18 | 7% |
| any-rule line hit | 37 | 15% |
| class-matched file hit, any line | 27 | 11% |
| any finding on a fix-touched file | 58 | 23% |
| any finding anywhere in the repository | 199 | 81% |

Of the 247 in the denominator, 21 had a fix that touched no file the scanner reads; they count as misses above, as preregistered.

## Sensitivity: the line window

| window | class-matched line hit | any-rule line hit |
|---|---|---|
| 0 lines | 17 (7%) | 30 (12%) |
| 10 lines (primary) | 18 (7%) | 37 (15%) |
| 25 lines | 19 (8%) | 40 (16%) |

## By class

| CWE | class | targets | class-matched line hits |
|---|---|---|---|
| 22 | path traversal | 24 | 0 |
| 78 | OS command injection | 24 | 1 |
| 295 | improper certificate validation | 24 | 2 |
| 918 | SSRF | 24 | 1 |
| 79 | cross-site scripting | 23 | 2 |
| 89 | SQL injection | 23 | 2 |
| 502 | unsafe deserialization | 23 | 1 |
| 95 | eval injection | 22 | 8 |
| 94 | code injection | 21 | 0 |
| 77 | command injection | 19 | 1 |
| 327 | broken crypto | 18 | 0 |
| 328 | weak hash | 2 | 0 |

## By ecosystem

- npm: 3 of 124 (2%)
- pip: 15 of 123 (12%)

## Exploratory: application-style against library-style repositories

Added in Amendment 1 after 5 of 222 targets had been scored, all of one class. Exploratory, not the primary outcome. The label is computed from the tree: a repository counts as application-style when the scanned files import a web framework, so request objects exist in the code.

| style | targets | class-matched line hits | share |
|---|---|---|---|
| application-style | 129 | 9 | 7% |
| library-style | 118 | 9 | 8% |

## Noise context on this corpus

Across the 247 repositories scanned, 14652 findings in total, 365 of them on files a fix touched. A median of 8 findings per repository.

## Every hit, for checking

| advisory | CWE | repository | finding |
|---|---|---|---|
| GHSA-22qq-2fwx-7p67 | 502 | pylint-dev/pylint | pickle-load pylint/lint/caching.py:42 (+0 lines) |
| GHSA-4p62-hqp5-g644 | 77 | SepineTam/mcp-for-stata | shell-true src/stata_mcp/stata/stata_do/do.py:226 (-2 lines) |
| GHSA-6fw5-9hq8-w87g | 295 | ardatan/graphql-tools | tls-verify-off packages/executors/legacy-ws/src/index.ts:40 (+0 lines) |
| GHSA-89g2-xw5c-v95p | 95 | icip-cas/PPTAgent | eval-exec pptagent/apis.py:185 (+0 lines) |
| GHSA-8xwf-cr4r-856r | 95 | openstack/vitrage | eval-exec vitrage/graph/query.py:70 (+0 lines) |
| GHSA-96p7-33vc-xgf2 | 89 | Agenta-AI/agenta | sql-string-built api/oss/src/dbs/postgres/tracing/utils.py:681 (+0 lines) |
| GHSA-9fpx-fr6j-2vh6 | 78 | GeoNode/geonode | shell-true geonode/upload/handlers/common/vector.py:1595 (+0 lines) |
| GHSA-9jpv-c7p4-997x | 95 | DIRACGrid/DIRAC | eval-exec src/DIRAC/RequestManagementSystem/DB/RequestDB.py:708 (+0 lines) |
| GHSA-cqhc-2h57-wpxf | 295 | mariadb-corporation/mariadb-connector-nodejs | tls-verify-off lib/cmd/handshake/authentication.js:282 (+0 lines) |
| GHSA-f5mx-f697-fcp9 | 79 | esphome/esphome-webserver | html-injection packages/captive-portal/src/main.ts:33 (+0 lines) |
| GHSA-ghq9-vc6f-8qjf | 95 | torchgeo/torchgeo | eval-exec torchgeo/models/api.py:113 (+0 lines) |
| GHSA-jrw6-7x4q-w25j | 95 | senaite/senaite.core | eval-exec src/bika/lims/jsonapi/__init__.py:240 (+0 lines) |
| GHSA-m4w4-3r8h-jw98 | 95 | agno-agi/agno | eval-exec libs/agno/agno/models/base.py:2034 (+0 lines) |
| GHSA-mgv8-5r6j-2gjq | 79 | django-cms/django-cms | mark-safe cms/admin/pageadmin.py:117 (+0 lines) |
| GHSA-p6gw-4frg-j7jw | 89 | mar10/wsgidav | sql-string-built wsgidav/samples/mysql_dav_provider.py:230 (+0 lines) |
| GHSA-r32g-3hfv-h4jj | 918 | pinepaper/mcp-server | ssrf-dynamic-url src/tools/handlers.ts:358 (+0 lines) |
| GHSA-r3hx-x5rh-p9vv | 95 | django-haystack/django-haystack | eval-exec haystack/backends/elasticsearch_backend.py:865 (+0 lines) |
| GHSA-x2rj-828p-hx9m | 95 | xorbitsai/inference | eval-exec xinference/model/llm/tool_parsers/llama3_tool_parser.py:46 (+0 lines) |

## Reading

**The headline: 18 of 247, or 7%.** Of real, published vulnerabilities in the twelve classes this scanner
claims to cover, it flags about one in fourteen on the line the fix later changed. That is a floor on recall,
it is low, and it is roughly what a single-file pattern scanner should be expected to manage.

**The hits are real, not an artifact of the window.** 17 of the 18 land on the exact line the fix changed,
and widening the window from 0 to 25 lines moves the count only from 17 to 19. Each hit is listed above with
its file and line so anyone can check it. Among them are a pickle deserialization in pylint, a disabled TLS
check in a MariaDB connector, `mark_safe` in django-cms and an SQL string built in wsgidav.

**It is really an eval detector.** Eight of the eighteen hits are `eval-exec`, and eval injection (CWE-95) is
the one class where recall is respectable, at 8 of 22 or 36%. Every other class is 0, 1 or 2. Six rule
families produced the other ten hits between them.

**The flagship rule found one SSRF in twenty-four.** That is the rule the whole 0.5 story was built on. Path
traversal found none in twenty-four, and code injection (CWE-94) none in twenty-one.

**Amendment 1's reading was wrong, and this is it being reported as wrong.** The amendment predicted that
library repositories would be out of reach, because the SSRF and path-traversal rules require the untrusted
value to trace to request data and a library receives it as a function argument. The split shows 9 of 129 for
application-style repositories against 9 of 118 for library-style: 7% against 8%, no difference. Of the 24
SSRF targets, 19 were application-style and still only one was caught. So the request-data restriction added
in 0.2.4 is not what holds recall down, and the explanation offered in advance does not survive the data.
What does hold it down is not established here; the misses point to taint that crosses functions and files,
and to vulnerabilities whose fix is a change of logic rather than of pattern.

**Python is several times better than JavaScript.** 15 of the 18 hits are pip targets: 12% against 2% for
npm. The npm side is not blind, which is the interesting part: it produced 18 any-rule line hits against only
3 class-matched ones, so JavaScript rules often fire in the right place under a rule that is not mapped to
that class. That is a coverage and mapping problem rather than a detection problem, and it is the cheapest
thing on this list to improve.

**The needle-to-haystack ratio is the number a user feels.** 14,652 findings across the 247 repositories, 365
of them on a file some fix touched, 18 of them on the right line under the right rule: roughly 814 findings
for every real vulnerability caught. The earlier precision result, 31 findings over 901,314 lines, was
measured on smaller and cleaner codebases; on real projects of this size the tool is far louder than that
figure suggests, and the two numbers belong together in any claim.

**Where the misses sit.** 48 of the 229 misses are repositories where the scanner reported nothing at all. 40
are cases where it did report something in the file the fix touched, but under a rule not mapped to that
class. 21 had a fix that touched no file the scanner reads, and those count as misses here.

**What this cannot say.** It cannot say the tool would have prevented any of these vulnerabilities: a finding
is not a diagnosis, and no maintainer was reading this output. It covers two ecosystems, twelve classes, and
advisories recent enough to sit in the first page of each query. Nine targets timed out and two could not be
fetched; they are out of the denominator and counted in the funnel.

**What follows from it.** The 229 misses are a labelled dataset of real vulnerabilities with the exact file
and line of every fix, which is a far better basis for rule development than anything written by hand. It
must be split before being used that way: develop against one half, keep the other half sealed, and report
recall only on the sealed half. Tuning on all 229 and then quoting recall against the same 229 would be the
circularity this study was built to escape.
