"""Private project probe. Run with only the pinned training file and synthetic CPU inputs."""
import ast
import math
from pathlib import Path
from types import SimpleNamespace
import torch
from torch.amp import autocast

tree = ast.parse(Path('/train.py').read_bytes())
fn, = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == '_generator_forward_loss']
exec(compile(ast.Module(body=[fn], type_ignores=[]), '/train.py', 'exec'))


class Probe:
    def __init__(self):
        self.table = torch.nn.Embedding.from_pretrained(torch.arange(24.).reshape(8, 3), freeze=True)
        self.value = 2.5

    def get_input_embeddings(self):
        return self.table

    def __call__(self, **kw):
        self.seen = kw
        return SimpleNamespace(loss=torch.tensor(self.value))


model = Probe()
before = model.table.weight.detach().clone()


def call(prefix):
    return _generator_forward_loss(model, ids, mask, labels, prefix, torch.device('cpu'), torch.float32)


for seed in range(8):
    ids = torch.tensor([[seed, 2, 0]])
    mask = torch.tensor([[1, 1, 0]])
    labels = torch.tensor([[-100, 2, -100]])
    for n in [0, 1, 4, 16]:
        assert call(torch.full((1, n, 3), 0.125) if n else None) == 2.5
        observed = model.seen
        suffix = [[3*k+j for j in range(3)] for k in (seed, 2, 0)]
        assert observed['inputs_embeds'].tolist() == [[[0.125]*3]*n + suffix]
        assert observed['labels'].tolist() == [[-100]*n + [-100, 2, -100]]
        assert observed['attention_mask'].tolist() == [[1]*n + [1, 1, 0]]
        assert observed['use_cache'] is False
assert torch.equal(before, model.table.weight) and not model.table.weight.requires_grad
try:
    call(torch.ones(1, 1, 4))
except RuntimeError as err:
    assert 'Sizes of tensors' in str(err)
else:
    raise AssertionError('wrong width accepted')
model.value = float('nan')
try:
    call(None)
except FloatingPointError:
    pass
else:
    raise AssertionError('nonfinite loss accepted')
print('EVIDENCE PREFIX 32 exact 2 rejected')
