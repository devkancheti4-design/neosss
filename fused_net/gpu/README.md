# Big build on a rented GPU

The full design (small net + jar links + jar header rules + jar template names) on all of enwik9. Nothing from the flagship
jar is used: only `pages.py`, `header_jar.py`, `gpu/` and the two jar tables in `results/`.

1. Rent 1x H100 80GB (or A100 80GB) with the PyTorch image, about 100 GB of disk, SSH on.
2. Copy this folder to the machine:
   `rsync -a --exclude results/*.txt fused_net/ root@HOST:/data/fused_net/ -e "ssh -p PORT"`
3. On the machine: `cd /data/fused_net && MODEL=Qwen/Qwen2.5-7B bash gpu/setup.sh`
4. Run it, resumable, in tmux:
   `tmux new -s build 'MODEL=Qwen/Qwen2.5-7B E9=/data/enwik9 OUT=/data/out python3 gpu/score_full.py 2>&1 | tee /data/build.log'`
5. Results: `OUT=/data/out python3 gpu/summary.py`. Copy `/data/out/chunks.jsonl` home.
6. Proof it is lossless with the big net: run `roundtrip2.py` on the GPU on a sample (with MODEL and the device set).

For a 72B net use 2 or more H100s (`device_map=auto` spreads it out), `BATCH=4`.
