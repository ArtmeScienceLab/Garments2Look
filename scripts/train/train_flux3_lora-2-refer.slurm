#!/usr/bin/env bash
#SBATCH --job-name=flux3-g2l-lora
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:2
#SBATCH --mem=160G
#SBATCH --time=3-00:00:00
#SBATCH --output=flux3-g2l-lora-%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit from the repository root}"
# Activate the installed environment and export TASK, MODEL_DIR and DATASET_ROOT before sbatch; they are inherited.
# Adjust partition, GPU type and resource requests for your cluster.
bash scripts/train/train_flux3_lora-2-refer.sh "$@"
