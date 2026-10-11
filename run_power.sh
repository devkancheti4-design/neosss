#!/bin/sh
# Test 3 power measurement. Run in your own terminal:  sudo sh run_power.sh
# It records CPU power once a second (powermetrics) while the C learning loop runs:
# 20 s idle (baseline), 20 s the jar learning, 20 s the MLP learning. About 70 seconds.
cd "$(dirname "$0")"
powermetrics --samplers cpu_power -i 1000 -n 68 > logs/power_metrics.txt 2>&1 &
PM=$!
sleep 2
./power_test idle 20 > logs/power_phases.txt
./power_test jar 20 >> logs/power_phases.txt
./power_test mlp 20 >> logs/power_phases.txt
wait $PM
chown "$SUDO_USER" logs/power_metrics.txt logs/power_phases.txt
echo "done: logs/power_metrics.txt and logs/power_phases.txt"
