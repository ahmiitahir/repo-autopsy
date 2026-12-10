"""0.2.4: report less. Suppression comments are honoured, documentation and minified files are skipped,
mark_safe over escaped values and innerHTML set to a fixed string are quiet, and X-SSRF needs request data.
Each change was measured on 791,522 lines of third-party code and 109,792 lines of application code."""
from repo_autopsy_mcp import common, security


def w(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def rules(root, **kw):
    return sorted(f["rule"] for f in security.scan(root, use_external=False, **kw)["findings"])


def py(code, rel="app.py"):
    return sorted(f["rule"] for f in security.scan_python(rel, code))


# --- suppression comments -------------------------------------------------
def test_noqa_on_the_same_line_is_honoured(tmp_path):
    w(tmp_path, "m.py", "import pickle\ndef load(b):\n    return pickle.loads(b)  # noqa: S301\n")
    assert rules(tmp_path) == []


def test_nosec_and_pylint_disable_are_honoured(tmp_path):
    w(tmp_path, "a.py", "def f(s):\n    return eval(s)  # nosec\n")
    w(tmp_path, "b.py", "def f(s):\n    return eval(s)  # pylint: disable=eval-used\n")
    assert rules(tmp_path) == []


def test_suppression_on_the_line_above_is_honoured(tmp_path):
    w(tmp_path, "m.py", "def f(s):\n    # noqa: S307\n    return eval(s)\n")
    assert rules(tmp_path) == []


def test_eslint_disable_is_honoured(tmp_path):
    w(tmp_path, "m.js", 'function f(s) { return eval(s); } // eslint-disable-line no-eval\n')
    assert rules(tmp_path) == []


def test_without_a_suppression_the_finding_stands(tmp_path):
    w(tmp_path, "m.py", "import pickle\ndef load(b):\n    return pickle.loads(b)\n")
    assert rules(tmp_path) == ["pickle-load"]


def test_suppressions_can_be_turned_off(tmp_path):
    w(tmp_path, "m.py", "def f(s):\n    return eval(s)  # noqa\n")
    assert rules(tmp_path, honour_suppressions=False) == ["eval-exec"]
    assert any("noqa" in n for n in security.scan(tmp_path, use_external=False)["notes"])


# --- documentation, examples and minified files ---------------------------
def test_docs_and_examples_are_not_scanned(tmp_path):
    w(tmp_path, "docs/build.py", "def f(s):\n    return eval(s)\n")
    w(tmp_path, "examples/demo.py", "def f(s):\n    return eval(s)\n")
    assert rules(tmp_path) == []
    assert rules(tmp_path, include_docs=True) == ["eval-exec", "eval-exec"]


def test_minified_and_bundled_files_are_not_scanned(tmp_path):
    w(tmp_path, "static/js/prettify-min.js", 'var x=eval(s);\n')
    w(tmp_path, "static/js/app.bundle.js", 'var x=eval(s);\n')
    assert rules(tmp_path) == []
    assert rules(tmp_path, include_docs=True) == ["eval", "eval"]


def test_a_skipped_file_is_named_in_the_notes(tmp_path):
    w(tmp_path, "docs/build.py", "def f(s):\n    return eval(s)\n")
    assert any("not scanned" in n for n in security.scan(tmp_path, use_external=False)["notes"])


def test_is_low_signal_leaves_ordinary_source_alone():
    assert not common.is_low_signal("src/app/views.py")
    assert not common.is_low_signal("app/static/js/app.js")
    assert common.is_low_signal("docs/conf.py")
    assert common.is_low_signal("app/static/js/jquery.min.js")


# --- mark_safe over escaped values ----------------------------------------
def test_mark_safe_over_escaped_values_is_quiet():
    assert py("from django.utils.html import escape, mark_safe\ndef f(v):\n    return mark_safe(escape(v))\n") == []
    assert py("from django.utils.html import escape, mark_safe\ndef f(v):\n    return mark_safe('<pre>%s</pre>' % escape(v))\n") == []
    assert py("from django.utils.html import escape, mark_safe\ndef f(v):\n    return mark_safe('<a href=\"{v}\">{v}</a>'.format(v=escape(v)))\n") == []
    assert py("from django.utils.safestring import mark_safe\ndef f(v):\n    return mark_safe('<code>%s</code>' % {True: 'true', False: 'false'}[v])\n") == []
    assert py("from django.utils.safestring import mark_safe\ndef f():\n    return mark_safe('<hr>')\n") == []


def test_mark_safe_over_unescaped_values_still_fires():
    assert py("from django.utils.safestring import mark_safe\ndef f(v):\n    return mark_safe(v)\n") == ["mark-safe"]
    assert py("from django.utils.safestring import mark_safe\ndef f(v):\n    return mark_safe('<b>%s</b>' % v)\n") == ["mark-safe"]
    assert py("from django.utils.safestring import mark_safe\ndef f(v):\n    return mark_safe(f'<b>{v}</b>')\n") == ["mark-safe"]
    assert py("from django.utils.safestring import mark_safe\ndef f(v):\n    return mark_safe(render(v))\n") == ["mark-safe"]


# --- innerHTML set to a fixed string --------------------------------------
def test_inner_html_set_to_a_literal_is_quiet(tmp_path):
    w(tmp_path, "t.js", "el.innerHTML = '';\nbox.innerHTML = \"restart\";\nbar.innerHTML = `done`;\n")
    assert rules(tmp_path) == []


def test_inner_html_with_interpolation_still_fires(tmp_path):
    w(tmp_path, "t.js", "el.innerHTML = `<span>${value}</span>`;\n")
    assert rules(tmp_path) == ["html-injection"]


def test_inner_html_from_a_variable_still_fires(tmp_path):
    w(tmp_path, "t.js", "el.innerHTML = userInput;\n")
    assert rules(tmp_path) == ["html-injection"]


# --- 0.2.4b: fixes from the CARBON assessment of 0.2.4 ---------------------
def test_suppression_text_inside_a_string_does_not_silence_a_finding(tmp_path):
    """CARBON f1: a scanner that drops a real finding without saying so is the worst failure mode."""
    w(tmp_path, "a.py", 'def f(c):\n    return eval(c.replace("# noqa", ""))\n')
    assert rules(tmp_path) == ["eval-exec"]


def test_suppression_text_in_a_string_on_the_line_above_does_not_silence_it(tmp_path):
    w(tmp_path, "b.py", 'PAT = "# nosec"\ndef f(c):\n    return eval(c)\n')
    assert rules(tmp_path) == ["eval-exec"]


def test_a_real_comment_after_code_with_quotes_still_suppresses(tmp_path):
    w(tmp_path, "c.py", 'def f(c):\n    return eval(c.replace("x", ""))  # noqa: S307\n')
    assert rules(tmp_path) == []


def test_comment_part_skips_strings():
    from repo_autopsy_mcp.security import _comment_part
    assert _comment_part('x = "# noqa"') == ""
    assert _comment_part("x = 1  # noqa") == "# noqa"
    assert _comment_part('x = "a" + y  # nosec') == "# nosec"
    assert _comment_part("const u = 'http://x/#noqa';") == ""
    assert _comment_part("el.innerHTML = x; // eslint-disable-line") == "// eslint-disable-line"
    assert _comment_part('s = \'it\\\'s\'  # noqa') == "# noqa"


def test_inner_html_literal_with_a_trailing_comment_is_quiet(tmp_path):
    """CARBON f2: a trailing comment used to defeat the literal test."""
    w(tmp_path, "t.js", "el.innerHTML = '';  // reset the box\nbox.innerHTML = \"\"; /* clear */\n")
    assert rules(tmp_path) == []


def test_demo_and_sample_folders_are_scanned(tmp_path):
    """CARBON f3: an application module can plausibly be called demo or samples."""
    w(tmp_path, "app/demo/views.py", "def f(s):\n    return eval(s)\n")
    w(tmp_path, "app/samples/x.py", "def f(s):\n    return eval(s)\n")
    assert rules(tmp_path) == ["eval-exec", "eval-exec"]


def test_security_is_not_checked_when_every_file_was_skipped(tmp_path):
    """CARBON f3: "ok" claimed more than was known when nothing had been examined."""
    from repo_autopsy_mcp import report
    w(tmp_path, "examples/app.py", "def f(s):\n    return eval(s)\n")
    r = report.run(tmp_path, offline=True, use_external=False)
    assert r["status"]["security"] == "not-checked"
    assert r["security"]["total"] == 0


def test_scan_reports_how_many_files_it_read(tmp_path):
    w(tmp_path, "src/a.py", "x = 1\n")
    w(tmp_path, "docs/b.py", "y = 2\n")
    r = security.scan(tmp_path, use_external=False)
    assert (r["files_scanned"], r["files_skipped"]) == (1, 1)
