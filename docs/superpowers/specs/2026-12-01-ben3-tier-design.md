# BEN3 "Best" tier: design

Date: 2026-12-01

## Intent

BEN3's open model gives visibly finer cut-outs than BEN2 (separate bicycle spokes,
dandelion filaments, crisper hair). Offer it as a fourth, top tier.

## Goals / non-goals / anti-goals

- Goal: a "Best (BEN3)" tier that loads like the other three.
- Non-goal: replacing BEN2 now. It stays until BEN3 has run under WebGPU on a real
  browser, and its softer edges may still suit fur and hair.
- Anti-goal (carried over): a tier that is offered but can't run on the device.

## Constraints

- PramaLLC publishes only PyTorch weights (`ben3.pth`, 465 MB). The app needs ONNX.
- The open model is the first stage only; the commercial demo adds a fusion network.
- The weights embed a fine-tuned DINOv3 encoder. It may be redistributed only under
  the DINOv3 License with a copy attached; that licence bans military, weapons,
  nuclear and ITAR uses.

## Approaches

1. **Export to ONNX ourselves and host on Hugging Face (chosen by Chris).** Same
   loading path as the other tiers; CDN and CORS already work.
2. Self-host the file next to the app. No third party, but +217 MB per deploy.
3. Wait for an `onnx-community` export. Nothing to maintain, but no date.

## Design

- `scripts/export-ben3/export_ben3.py` exports fp32, simplifies, converts to fp16
  (float32 in/out) and fails if either file drifts from PyTorch. The sigmoid and the
  best-of-3 mask pick are inside the graph, so the output is one alpha matte.
- Hosted at `geek-at/BEN3-ONNX` (`onnx/model_fp16.onnx`, 217 MB) with the DINOv3
  licence text and a model card.
- `src/models.ts` gains a `best` tier: 1024 px, ImageNet mean/std, `clamp` post. No
  worker or UI code changes; the selector renders from `TIER_ORDER`.

## Measured (CPU only, 2026-12-01)

fp16 vs fp32 max difference 0.0007. Native ONNX Runtime CPU: 9–13 s per image
against 6.5–7 s for BEN2. WebGPU in a browser is not yet measured.

## Left open

- WebGPU run and timing on Chris's machine.
- Whether BEN2 is dropped once BEN3 is confirmed.
