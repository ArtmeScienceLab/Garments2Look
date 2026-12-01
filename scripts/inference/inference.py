"""Two-reference Qwen 2509 / 2.1 or FLUX.3 Image Klein Base inference with a task-specific LoRA."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIMES = {
    "2509": ROOT / "models/Garments2Look-LoRA/qwen-runtime",
    "2.1": ROOT / "models/Garments2Look-LoRA/qwen-runtime",
    "flux3": ROOT / "models/Garments2Look-LoRA/flux3-runtime",
}
DEFAULTS = {  # steps, CFG, size alignment
    "2509": (40, 4.0, 16),
    "2.1": (40, 1.0, 32),
    "flux3": (50, 3.5, 16),
}


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-version", choices=["2509", "2.1", "flux3"], default="2509")
    p.add_argument("--task", required=True, choices=["inpainting", "editing"])
    p.add_argument("--model-dir", type=Path, required=True)
    p.add_argument("--lora", type=Path, required=True)
    p.add_argument("--origin", type=Path, required=True, help="Masked person for inpainting, source person for editing")
    p.add_argument("--ootd", type=Path, required=True)
    p.add_argument("--prompt", help="Full prompt; mutually exclusive with --prompt-file")
    p.add_argument("--prompt-file", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--steps", type=int, default=None, help="Default: 40 for Qwen, 50 for FLUX.3 Base")
    p.add_argument("--cfg-scale", type=float, default=None, help="Default: 4 for 2509, 1 for 2.1, 3.5 for FLUX.3 Base")
    p.add_argument("--device", default="cuda")
    args = p.parse_args()
    if bool(args.prompt) == bool(args.prompt_file):
        p.error("Specify exactly one of --prompt or --prompt-file")
    steps, cfg, _ = DEFAULTS[args.model_version]
    args.steps = steps if args.steps is None else args.steps
    args.cfg_scale = cfg if args.cfg_scale is None else args.cfg_scale
    if args.steps <= 0:
        p.error("--steps must be positive")
    return args


def model_configs(args, ModelConfig):
    if args.model_version == "flux3":
        patterns = ["model.safetensors", "text_encoder/model*.safetensors", "vae/diffusion_pytorch_model.safetensors"]
        processor = args.model_dir / "text_encoder"
    else:
        patterns = ["transformer/diffusion_pytorch_model*.safetensors", "text_encoder/model*.safetensors", "vae/diffusion_pytorch_model.safetensors"]
        processor = args.model_dir / "processor"
    configs = []
    for pattern in patterns:
        paths = sorted(args.model_dir.glob(pattern))
        if not paths:
            raise FileNotFoundError(f"No weights matching {args.model_dir / pattern}")
        configs.append(ModelConfig(path=[str(p) for p in paths] if len(paths) > 1 else str(paths[0])))
    return configs, ModelConfig(path=str(processor))


def main():
    args = parse_args()
    for path in [args.model_dir, args.lora, args.origin, args.ootd]:
        if not path.exists():
            raise FileNotFoundError(path)
    prompt = args.prompt if args.prompt else args.prompt_file.read_text().strip()
    if not prompt.strip():
        raise ValueError("Prompt is empty")
    # Each model family uses its own bundled DiffSynth runtime; import after argument parsing.
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(RUNTIMES[args.model_version]))
    import torch
    from PIL import Image
    if args.model_version == "flux3":
        from diffsynth.pipelines.flux3_image import Flux3ImagePipeline as Pipeline, ModelConfig
    elif args.model_version == "2.1":
        from diffsynth.pipelines.qwen_image_21 import QwenImage21Pipeline as Pipeline, ModelConfig
    else:
        from diffsynth.pipelines.qwen_image import QwenImagePipeline as Pipeline, ModelConfig
    from diffsynth.core.data.operators import ImageCropAndResize
    configs, processor = model_configs(args, ModelConfig)
    kwargs = dict(torch_dtype=torch.bfloat16, device=args.device, model_configs=configs, processor_config=processor)
    if args.model_version == "2509":
        kwargs["tokenizer_config"] = None
    pipe = Pipeline.from_pretrained(**kwargs)
    pipe.load_lora(pipe.dit, str(args.lora))
    origin = Image.open(args.origin).convert("RGB")
    ootd = Image.open(args.ootd).convert("RGB")
    # Match the selected model's alignment and pixel budget.
    align = DEFAULTS[args.model_version][2]
    origin = ImageCropAndResize(max_pixels=1048576, height_division_factor=align, width_division_factor=align)(origin)
    image = pipe(prompt, edit_image=[origin, ootd], seed=args.seed,
                 num_inference_steps=args.steps, cfg_scale=args.cfg_scale,
                 height=origin.height, width=origin.width)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output)
    run = {"model_version": args.model_version, "task": args.task, "prompt": prompt, "seed": args.seed, "steps": args.steps,
           "cfg_scale": args.cfg_scale, "model_dir": str(args.model_dir.resolve()),
           "lora": str(args.lora.resolve()), "origin": str(args.origin.resolve()),
           "ootd": str(args.ootd.resolve()), "output": str(args.output.resolve()),
           "width": origin.width, "height": origin.height}
    args.output.with_suffix(".json").write_text(json.dumps(run, indent=2))
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
