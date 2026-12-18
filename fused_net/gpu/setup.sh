#!/bin/bash
# Run once on the rented GPU machine (Linux, CUDA, Python 3.10+). Downloads go to the rented machine only.
set -e
mkdir -p /data && cd /data
[ -f enwik9 ] || { curl -LO http://mattmahoney.net/dc/enwik9.zip && unzip -o enwik9.zip && rm enwik9.zip; }
echo "159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc  enwik9" | sha256sum -c - || echo "CHECK: enwik9 hash differs (compare with the fused engine's 159b8535...)"
pip install -q "torch>=2.4" "transformers>=4.45" accelerate numpy huggingface_hub
huggingface-cli download ${MODEL:-Qwen/Qwen2.5-7B} >/dev/null && echo "model ready: ${MODEL:-Qwen/Qwen2.5-7B}"
nvidia-smi --query-gpu=name,memory.total --format=csv
