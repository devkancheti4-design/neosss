#!/bin/sh
# Ultimate-law power measurement. Run in your own terminal, with nothing else running:  sudo sh run_ultimate_power.sh
# CPU power once a second (powermetrics) while: 15 s idle, then the K1-K7 stream with 200,000-step days
# (the jar with THE ULTIMATE LAW v1, then v2, each with Q-learning and random; seed 0), one core. About 2-3 minutes.
cd "$(dirname "$0")"
PH=logs/ultimate_power_phases.txt
rm -f $PH
powermetrics --samplers cpu_power -i 1000 > logs/ultimate_power_metrics.txt 2>&1 &
PM=$!
sleep 2
echo "PHASE idle START $(date +%s).000" >> $PH
sleep 15
echo "PHASE idle END $(date +%s).000 steps 0 seconds 15" >> $PH
chown "$SUDO_USER" $PH                     # the learners run as you and append their phases
sudo -u "$SUDO_USER" env SEED=0 DAY=200000 PHASES=$PH /opt/homebrew/bin/python3 ultimate_test.py > logs/ultimate_power_run.log 2>&1
sudo -u "$SUDO_USER" env SEED=0 DAY=200000 PHASES=$PH /opt/homebrew/bin/python3 ultimate2_test.py >> logs/ultimate_power_run.log 2>&1
sleep 2
kill $PM
wait $PM 2>/dev/null
chown "$SUDO_USER" logs/ultimate_power_metrics.txt $PH logs/ultimate_power_run.log
echo "done: logs/ultimate_power_metrics.txt and $PH"
