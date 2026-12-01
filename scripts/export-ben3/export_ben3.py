"""Export the open BEN3 model (PramaLLC/BEN3) to the fp16 ONNX file the app's "Best" tier loads.

Usage:
    python export_ben3.py <dir with ben3.py and ben3.pth> <output dir>

Input : float32 [1, 3, 1024, 1024], RGB, ImageNet-normalised.
Output: float32 [1, 1, 1024, 1024] alpha matte in 0..1. BEN3 predicts three candidate
        masks plus a score per mask; picking the best one is baked into the graph.
"""
import sys
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch
import torch.nn as nn
from onnxconverter_common import float16
from onnxsim import simplify

BEN3_DIR = Path(sys.argv[1])
OUT_DIR = Path(sys.argv[2])
sys.path.insert(0, str(BEN3_DIR))
from ben3 import DPTSegmentation  # noqa: E402

SIZE = 1024


class Export(nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, x):
        masks, scores = self.model(x)
        masks = torch.sigmoid(masks)
        idx = scores.argmax(dim=1).view(-1, 1, 1, 1).expand(-1, 1, masks.shape[2], masks.shape[3])
        return masks.gather(1, idx)


model = DPTSegmentation().eval()
state = torch.load(BEN3_DIR / "ben3.pth", map_location="cpu", weights_only=True)
if any(k.startswith("encoder.model.layer.") for k in model.state_dict()):
    # Newer transformers nests the DINOv3 blocks one level deeper than the checkpoint.
    state = {
        k.replace("encoder.layer.", "encoder.model.layer.", 1) if k.startswith("encoder.layer.") else k: v
        for k, v in state.items()
    }
model.load_state_dict(state, strict=True)
wrapped = Export(model).eval()

torch.manual_seed(0)
x = torch.randn(1, 3, SIZE, SIZE)
with torch.inference_mode():
    reference = wrapped(x).numpy()

OUT_DIR.mkdir(parents=True, exist_ok=True)
fp32_path = OUT_DIR / "model.onnx"
torch.onnx.export(
    wrapped,
    (x,),
    str(fp32_path),
    input_names=["input"],
    output_names=["alpha"],
    opset_version=17,
    do_constant_folding=True,
    dynamo=False,
)

# Simplifying folds the position-embedding maths into constants and removes every
# dynamic-shape node; without it the fp16 conversion produces a graph that won't load.
fp32, ok = simplify(onnx.load(str(fp32_path)))
assert ok, "simplified model failed its check"
onnx.save(fp32, str(fp32_path))

fp16_path = OUT_DIR / "model_fp16.onnx"
onnx.save(float16.convert_float_to_float16(fp32, keep_io_types=True), str(fp16_path))
onnx.checker.check_model(str(fp16_path))

for path, tolerance in ((fp32_path, 1e-4), (fp16_path, 5e-3)):
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    diff = float(np.abs(session.run(None, {"input": x.numpy()})[0] - reference).max())
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB, max difference to PyTorch {diff:.5f}")
    assert diff < tolerance, f"{path.name} drifted from PyTorch by {diff}"
