# Security rules

Confidence differs by rule. Rules marked "standard practice" are included because they are accepted good practice. Our data did not separate LLM-signal from human repositories for them. Static-analysis findings are signals, not confirmed bugs.

## Higher confidence in our data
- **No unchecked values in format or log strings (JS/TS).** Holm-significant at rule level: 28 matched pairs LLM-signal only vs 0 human only.
- **Django REST: configure throttling** (`DEFAULT_THROTTLE_CLASSES` and rates). 14 human repositories lacked it vs 0 LLM-signal (Holm p .002).

## Lower confidence (leads, not conclusions)
- Django password validators: set `AUTH_PASSWORD_VALIDATORS` (9 human pairs vs 0, Holm p .063).
- Validate URL schemes before `urllib` calls (20 LLM-signal pairs vs 6, uncorrected p .009).
- Do not merge untrusted keys into plain objects (15 human pairs vs 4, uncorrected p .019).

## Standard practice
The SSRF rule below comes from OWASP guidance and from one task in our own experiment, not from the 144-pair study.
- **SQL:** parameterized queries only. In SQLAlchemy use bound parameters with `text()`, never string formatting.
```python
# Avoid
db.execute(f"SELECT * FROM users WHERE name = '{name}'")
# Prefer
db.execute(text("SELECT * FROM users WHERE name = :name"), {"name": name})
```
- **Paths:** resolve the path and check it is inside the intended base.
```python
base = Path("/srv/uploads").resolve()
target = (base / user_name).resolve()
if base not in target.parents:
    raise ValueError("path outside upload directory")
```
- **Outgoing requests to a user-supplied URL (SSRF):** any feature that fetches a URL a user gives you (link preview, webhook test, image or file import, "fetch from URL") can be pointed at your own network or cloud metadata. Before the request:
  1. Allow only `http` and `https`, and refuse URLs with credentials in them (`http://user@host`).
  2. Resolve the host and refuse every address that is private, loopback, link-local, unspecified, multicast or reserved. Check all addresses it resolves to, and check the numeric forms (`2130706433`, `0x7f000001`, `127.1`) by checking the resolved address, not the text.
  3. Do not let the HTTP library follow redirects on its own. Follow them yourself, with a small limit, and run steps 1 and 2 on every hop.
  4. Set a timeout and a response size limit.
  Treat DNS rebinding as a known gap unless you connect to the address you checked.
```python
def is_public(host):
    for info in socket.getaddrinfo(host, None):
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:   # private, loopback, link-local, reserved, ...
            return False
    return True
```
  Blocking only link-local addresses (the cloud metadata range) is not enough: loopback and private ranges stay open.
- **Dynamic code:** no `eval`, `exec`, or `pickle.loads` on external input.
- **Processes:** no `shell=True`; pass argument lists.
- **Templates and HTML:** escape by default; never `mark_safe` or `dangerouslySetInnerHTML` on unsanitized input.
- **Hashing:** use bcrypt, scrypt or argon2 for passwords; SHA-1 is not acceptable for security uses.
- **TLS:** never disable certificate validation.

When you cannot follow a rule, say why in a comment at the call site.
