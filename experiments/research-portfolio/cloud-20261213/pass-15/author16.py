"""Supply scripts/youtube_analyzer_resilient.py at 668689d. No providers or issue creation."""
import ast
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace as NS

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != '9a110ecd8f9dea963f87dd5ae6d5647895a953bd58f4f9129ff88551b63b95ac':
    raise SystemExit('Pinned source and assertions required')
tree = ast.parse(source)
node, = [n for n in tree.body if getattr(n, 'name', '') == '_generate_analysis']
retries, = [n.value.value for n in tree.body if isinstance(n, ast.Assign)
            and getattr(n.targets[0], 'id', '') == 'GEMINI_RETRIES_PER_MODEL']
assert retries == 3


class Unavailable(Exception):
    pass


def observe(scenario, expected):
    calls = []

    def generate(model, contents):
        calls.append(model)
        if scenario == 'outage' or (scenario == 'fallback' and model == 'first'):
            raise Unavailable()
        return NS(text='SKIP' if scenario == 'skip' else expected)

    client = NS(models=NS(generate_content=generate))
    scope = dict(genai=NS(Client=lambda api_key: client), os=NS(environ={'GEMINI_API_KEY': 'fixture'}),
                 GEMINI_MODELS=('first', 'second'), GEMINI_RETRIES_PER_MODEL=retries,
                 types=NS(Part=NS, FileData=NS), errors=NS(ServerError=Unavailable),
                 httpx=NS(TransportError=ConnectionError), time=NS(sleep=lambda _: None),
                 _retry_delay=lambda _: 0)
    exec(compile(ast.Module(body=[node], type_ignores=[]), 'fixture', 'exec'), scope)
    with redirect_stdout(StringIO()):
        text = scope['_generate_analysis']({'title': 'fixture', 'url': 'local'}, 'test')
    return text, calls


for order in ('AB', 'BA'):
    for arm in order:
        accepted = errors = attempts = 0
        for i in range(12):
            expected = f'TITLE: sample {i}'
            for case, count in [('original', 1), ('fallback', 4), ('skip', 1), ('outage', 6)]:
                text, calls = observe(case, expected)
                assert len(calls) == count
                attempts += len(calls)
                if case == 'skip':
                    assert text == 'SKIP' and expected not in text
                if case == 'fallback':
                    assert text == expected and calls == ['first']*3+['second']
                if case == 'outage':
                    assert text is None
                if text and (arm == 'A' or (text == expected and calls[-1] == 'first')):
                    accepted += case == 'original'
                    errors += case != 'original'
        print(order, arm, accepted, errors, attempts)
        assert accepted == 12 and attempts == 144 and errors == (24 if arm == 'A' else 0)
