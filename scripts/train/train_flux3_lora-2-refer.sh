#!/bin/bash
# FLUX.3 Image Klein Base two-reference LoRA, matching the released Garments2Look adapters.
# Usage: TASK=inpainting|editing MODEL_DIR=/path/to/flux-3-image-klein-base DATASET_ROOT=/path/to/data bash scripts/train/train_flux3_lora-2-refer.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
TASK="${TASK:?Set TASK to inpainting or editing}"
MODEL_DIR="${MODEL_DIR:?Set MODEL_DIR to flux-3-image-klein-base}"
RUNTIME="${RUNTIME:-$PWD/models/Garments2Look-LoRA/flux3-runtime}"
export PYTHONPATH="$RUNTIME${PYTHONPATH:+:$PYTHONPATH}"
export MASTER_PORT="${MASTER_PORT:-$((29500 + ${SLURM_JOB_ID:-$$} % 1000))}"
export DIFFSYNTH_SKIP_DOWNLOAD=true TOKENIZERS_PARALLELISM=false
export TORCHINDUCTOR_COMPILE_THREADS="${TORCHINDUCTOR_COMPILE_THREADS:-1}"
NPROC="${NPROC:-2}"
DISTRIBUTED=()
if (( NPROC > 1 )); then DISTRIBUTED+=(--multi_gpu); fi
TEXT_ENCODER=$(python -c 'import glob,json,sys; print(json.dumps(sorted(glob.glob(sys.argv[1]+"/text_encoder/model*.safetensors"))))' "$MODEL_DIR")
MODEL_PATHS="[\"$MODEL_DIR/model.safetensors\", $TEXT_ENCODER, \"$MODEL_DIR/vae/diffusion_pytorch_model.safetensors\"]"
# Empty --lora_target_modules uses DiffSynth's automatic FLUX.3 target detection
# (all attention and MLP projections), as in the official example and the released runs.
accelerate launch --num_processes="$NPROC" "${DISTRIBUTED[@]}" --mixed_precision=bf16 --main_process_port "$MASTER_PORT" \
  "$RUNTIME/examples/flux3/model_training/train.py" \
  --dataset_base_path "${DATASET_ROOT:?Set DATASET_ROOT}" \
  --dataset_metadata_path "${METADATA_PATH:-data/metadata/garments2look-2-refer-${TASK}-for-qwen21-train-97068.json}" \
  --data_file_keys "image,edit_image" \
  --extra_inputs "edit_image" \
  --max_pixels "${MAX_PIXELS:-1048576}" \
  --dataset_repeat 1 \
  --model_paths "$MODEL_PATHS" \
  --processor_path "$MODEL_DIR/text_encoder" \
  --learning_rate 1e-4 \
  --num_epochs "${NUM_EPOCHS:-1}" \
  --remove_prefix_in_ckpt "pipe.dit." \
  --output_path "${OUTPUT_PATH:-models/train/flux3-klein-base-${TASK}}" \
  --lora_base_model "dit" \
  --lora_target_modules "" \
  --lora_rank 32 \
  --use_gradient_checkpointing \
  --dataset_num_workers "${NUM_WORKERS:-4}" \
  --find_unused_parameters \
  --enable_csv_log \
  --save_steps 1000 \
  "$@"
