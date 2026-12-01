# Paired inference example

Test outfit **P00958796_b1**, selected from six candidates at fixed seed **0**. Styling: top tucked in, jacket unbuttoned. Layering: top → jacket.

- `qwen2509/`: released 20k, second-epoch adapters; 40 steps, CFG 4.
- `qwen21/`: final step-48534 adapters trained on 97,068 samples for one epoch; 40 steps, CFG 1.
- `flux3/`: final step-48534 FLUX.3 Image Klein Base adapters trained on 97,068 samples for one epoch; 50 steps, CFG 3.5. Same inputs and seed; the outfit was not re-selected for this model.
- Each directory includes inputs, full prompts, target, outputs, parameter records, and five-column comparisons.
- Legacy flat files mirror `qwen2509/`.

## Qwen-Image-Edit-2509

![2509, seed 0](qwen2509/comparison.jpg)

## Qwen-Image-2.1

![2.1, seed 0](qwen21/comparison.jpg)

## FLUX.3 Image Klein Base

![FLUX.3 Klein Base, seed 0](flux3/comparison.jpg)

This is a selected qualitative example, not aggregate benchmark evidence. See the root README for installation and all six inference commands.
