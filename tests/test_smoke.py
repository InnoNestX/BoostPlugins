"""Smoke tests that need no model — only the sandbox and the pure helpers.

    pip install -e ".[dev]"
    pytest
"""
import boostplugins as bp


def test_version():
    assert isinstance(bp.__version__, str) and bp.__version__


def test_route_returns_known_capability():
    cap = bp.route("Compute 2 + 2 and give the number.")
    assert cap in {"math", "code", "check", "cot"}


def test_sandbox_runs_safe_code():
    ok, out = bp.run_python("print(6 * 7)")
    assert ok
    assert out.strip() == "42"


def test_sandbox_refuses_os_access():
    ok, out = bp.run_python("import os\nos.system('echo hi')")
    assert not ok
    assert "not allowed" in out


def test_sandbox_refuses_file_open():
    ok, out = bp.run_python("open('/etc/passwd').read()")
    assert not ok


def test_find_constraints_runs():
    cons = bp.find_constraints("Write exactly 3 sentences in all lowercase. Do not include the word 'the'.")
    assert isinstance(cons, list)


def test_code_blocks_extracts_python():
    blocks = bp.code_blocks("here:\n```python\nprint(1)\n```\ndone")
    assert blocks == ["print(1)\n"]


def test_math_final_prompt_asks_for_boxed_answer():
    from boostplugins._core import MATH_FINAL
    prompt = MATH_FINAL.format(out="3/2")
    assert "3/2" in prompt
    assert "\\boxed{...}" in prompt          # the final answer must be machine-readable
    assert "\\frac{a}{b}" in prompt          # exact values, not decimals
    assert "{" not in prompt.replace("{...}", "").replace("{a}", "").replace("{b}", "")  # no unfilled placeholders


def test_plugin_math_runs_program_and_sends_boxed_instruction():
    calls = []

    def fake_complete(body, messages):
        calls.append(messages)
        if len(calls) == 1:  # the program request
            return "```python\nfrom fractions import Fraction\nprint(Fraction(3, 2))\n```", {}
        return "The answer is\n\\boxed{\\frac{3}{2}}", {}

    def fallback(body):
        raise AssertionError("fallback must not be used when the program runs")

    msgs = [{"role": "user", "content": "What is 3 divided by 2?"}]
    text, usage = bp.plugin_math(fake_complete, {}, msgs, fallback)
    assert text.endswith("\\boxed{\\frac{3}{2}}")
    assert len(calls) == 2 and len(usage) == 2
    final_turn = calls[1][-1]["content"]
    assert "3/2" in final_turn                # the sandbox output is passed back
    assert "\\boxed{...}" in final_turn       # and the model is told to box its final answer
