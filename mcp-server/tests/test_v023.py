"""0.2.3: outgoing HTTP request to a URL that is not fixed in the code (rule X-SSRF, standard practice)."""
import pytest
from repo_autopsy_mcp.security import scan_js, scan_python


def py(code, rel="app.py"):
    return [f for f in scan_python(rel, code) if f["rule"] == "ssrf-dynamic-url"]


def js(code, rel="server.js"):
    return [f for f in scan_js(rel, code) if f["rule"] == "ssrf-dynamic-url"]


FLASK = '''
import requests
from flask import Flask, request
app = Flask(__name__)
@app.post("/preview")
def preview():
    data = request.get_json(silent=True)
    url = data.get("url")
    return requests.get(url, timeout=5).text
'''


def test_python_url_from_request_is_high():
    f = py(FLASK)
    assert len(f) == 1 and f[0]["severity"] == "high" and f[0]["rule_id"] == "X-SSRF" and f[0]["evidence"] == "standard practice"


def test_python_direct_request_attribute_is_high():
    assert py("import requests\nfrom flask import request\nrequests.post(request.json['u'])\n")[0]["severity"] == "high"


def test_python_function_parameter_is_medium():
    assert py("import requests\ndef fetch(url):\n    return requests.get(url)\n")[0]["severity"] == "medium"


def test_python_other_dynamic_is_low():
    assert py("import os, requests\nrequests.get(os.environ['U'])\n")[0]["severity"] == "low"


def test_python_fixed_urls_are_quiet():
    assert not py('import requests\nrequests.get("https://api.example.com/v1")\n')
    assert not py('import requests\nBASE = "https://api.example.com"\nrequests.get(BASE + "/x")\n')
    assert not py('import requests\nBASE = "https://api.example.com"\nrequests.get(f"{BASE}/x")\n')


def test_python_file_with_an_address_check_is_quiet():
    assert not py(FLASK + "\nimport ipaddress\n")
    assert not py(FLASK + "\nALLOWED_HOSTS = ['example.com']\n")


def test_python_aliases_and_httpx_and_clients():
    assert py("import requests as r\ndef f(u):\n    r.get(u)\n")
    assert py("from requests import get\ndef f(u):\n    get(u)\n")
    assert py("import httpx\ndef f(u):\n    httpx.get(u)\n")
    assert py("import requests\ns = requests.Session()\ndef f(u):\n    s.get(u)\n")
    assert py("import httpx\ndef f(u):\n    with httpx.Client() as c:\n        c.get(u)\n")
    assert py("import aiohttp\nasync def f(u):\n    async with aiohttp.ClientSession() as s:\n        await s.get(u)\n")


def test_python_request_method_url_is_second_argument_for_module_call():
    assert py("import requests\ndef f(u):\n    requests.request('GET', u)\n")
    assert not py("import requests\ndef f(m):\n    requests.request(m, 'https://x.example')\n")


@pytest.mark.parametrize("code", [
    "def f(d, k):\n    return d.get(k)\n",
    "from flask import request\ndef f():\n    return request.args.get('x')\n",
    "import os\nos.environ.get(name)\n",
    "import requests\nrequests.get()\n",
    "cache.get(key)\n",
])
def test_python_unrelated_get_calls_are_quiet(code):
    assert not py(code)


def test_js_url_from_request_is_high():
    code = "const express = require('express');\nconst app = express();\napp.post('/p', async (req, res) => {\n  const r = await fetch(req.body.url);\n});\n"
    f = js(code)
    assert len(f) == 1 and f[0]["severity"] == "high" and f[0]["line"] == 4


def test_js_destructured_request_value_is_high():
    code = "const express = require('express');\napp.post('/p', async (req, res) => {\n  const { url } = req.body;\n  const r = await axios.get(url);\n});\n"
    assert js(code)[0]["severity"] == "high"


def test_js_other_dynamic_is_low():
    assert js("import express from 'express';\nasync function f(u) { return fetch(u); }\n")[0]["severity"] == "low"


def test_js_fixed_url_and_options_object_are_quiet():
    assert not js("import express from 'express';\nfetch('https://api.example.com/x');\n")
    assert not js("import express from 'express';\nfetch(`https://api.example.com/x`);\n")
    assert not js("import express from 'express';\naxios({ url: u });\n")


def test_js_browser_code_is_quiet():
    assert not js("import React from 'react';\nasync function load(u) { return fetch(u); }\n", "src/App.tsx")


def test_js_file_with_an_address_check_is_quiet():
    assert not js("import express from 'express';\nimport ipaddr from 'ipaddr.js';\nconst allowedHosts = [];\nfetch(req.body.url);\n")


def test_js_comment_line_is_quiet():
    assert not js("import express from 'express';\n// fetch(req.body.url)\n")
