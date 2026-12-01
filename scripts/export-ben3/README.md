# BEN3 → ONNX export

Rebuilds the file behind the "Best (BEN3)" tier. PramaLLC only publishes PyTorch
weights, so the ONNX file is our own export, hosted at
[geek-at/BEN3-ONNX](https://huggingface.co/geek-at/BEN3-ONNX).

```bash
mkdir ben3 && cd ben3
curl -LO https://huggingface.co/PramaLLC/BEN3/resolve/main/ben3.py
curl -LO https://huggingface.co/PramaLLC/BEN3/resolve/main/ben3.pth
cd ..

uv venv venv
uv pip install --python venv/bin/python --index-url https://download.pytorch.org/whl/cpu torch
uv pip install --python venv/bin/python "transformers>=4.56.0" opencv-python-headless \
    onnx onnxruntime onnxsim onnxconverter-common pillow numpy

venv/bin/python export_ben3.py ben3 out
hf upload geek-at/BEN3-ONNX out/model_fp16.onnx onnx/model_fp16.onnx
```

A CPU is enough; the export takes a few minutes and about 6 GB of RAM. The script
fails if either output drifts from the PyTorch model.

The weights contain a fine-tuned DINOv3 encoder. BEN3 itself is MIT, but the
encoder may only be redistributed under the
[DINOv3 License](https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md),
with a copy of that licence next to the file.
