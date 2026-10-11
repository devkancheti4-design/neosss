#!/bin/sh
# Blind Sandbox power measurement. Run in your own terminal, with nothing else running:  sudo sh run_sandbox_power.sh
# CPU power once a second (powermetrics) while: 15 s idle, then the sandbox stream with 100,000-step days
# (main jar, Q-learning, random, then the variant jar v1 and v2), each learner on one core. About 2 minutes.
cd "$(dirname "$0")"
PH=logs/sandbox_power_phases.txt
rm -f $PH
powermetrics --samplers cpu_power -i 1000 > logs/sandbox_power_metrics.txt 2>&1 &
PM=$!
sleep 2
echo "PHASE idle START $(date +%s).000" >> $PH
sleep 15
echo "PHASE idle END $(date +%s).000 steps 0 seconds 15" >> $PH
chown "$SUDO_USER" $PH                     # the learners run as you and append their phases
sudo -u "$SUDO_USER" env SEED=0 DAY=100000 PHASES=$PH /opt/homebrew/bin/python3 sandbox_test.py > logs/sandbox_power_run.log 2>&1
sudo -u "$SUDO_USER" env SEED=0 DAY=100000 PHASES=$PH /opt/homebrew/bin/python3 variant_jar/sandbox_variant.py >> logs/sandbox_power_run.log 2>&1
sleep 2
kill $PM
wait $PM 2>/dev/null
chown "$SUDO_USER" logs/sandbox_power_metrics.txt $PH logs/sandbox_power_run.log
echo "done: logs/sandbox_power_metrics.txt and $PH"
