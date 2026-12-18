#!/bin/bash
# Run once on the rented GPU machine (Linux, CUDA, Python 3.10+). Downloads go to the rented machine only.
set -e
D=${DATA:-/home/jovyan/data}; mkdir -p $D && cd $D
export HF_HOME=${HF_HOME:-/home/jovyan/hf}
[ -f enwik9 ] || { curl -sLO http://mattmahoney.net/dc/enwik9.zip && unzip -oq enwik9.zip && rm enwik9.zip; }
echo "159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc  enwik9" | sha256sum -c - || echo "CHECK: enwik9 hash differs (compare with the fused engine's 159b8535...)"
# keep the image's own CUDA torch; install only what is missing
python3 -c "import torch" 2>/dev/null || pip install -q "torch>=2.4"
python3 -c "import transformers, accelerate, huggingface_hub" 2>/dev/null || pip install -q "transformers>=4.45" accelerate huggingface_hub
python3 -c "from huggingface_hub import snapshot_download as s; s('${MODEL:-Qwen/Qwen2.5-7B}')" >/dev/null && echo "model ready: ${MODEL:-Qwen/Qwen2.5-7B}"
nvidia-smi --query-gpu=name,memory.total --format=csv
