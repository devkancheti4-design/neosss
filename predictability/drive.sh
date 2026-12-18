#!/bin/zsh
# The whole test, detached and resumable (finished runs are skipped).  usage: drive.sh jar|nets   (p = 9,973 is added after the forecast is committed)
cd /Users/kanchetidevieswar/neosss/predictability
case $1 in
jar)
  export DERIVE_THREADS=2 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
  python3 run_jar.py 97 4.2,6,8.5,12,17,24 300,301,302,303,304 3
  python3 run_jar.py 307 6,8.5,12,17,24,34 300,301,302,303,304 3
  python3 run_jar.py 997 12,17,24,34,48 300,301,302,303,304 3
  python3 run_jar.py 3001 24,34,48,68 300,301,302 3
  for sd in 300 301 302; do          # one process per seed, three at once
    (python3 run_tasks.py jar add,times,squares 0.08,0.15,0.25,0.4 $sd; python3 run_tasks.py jar mixed,s5 0.25,0.4,0.6 $sd) &
  done; wait ;;
nets)
  python3 run_nets.py phase 97 8.5,12,17,24,34 300,301,302,303,304 0.3 0 10000 512 full 25
  python3 run_nets.py net 97 34,48,68,96,136 300,301,302,303,304 0.03 0.3 10000 512 full 25
  python3 run_nets.py big 97 24,34,48,68,96 300,301,302,303,304 0.01 0.3 10000 512 full 10
  python3 run_nets.py phase 307 12,17,24,34,48 300,301,302,303,304 0.3 0 10000 1024 full 10
  python3 run_nets.py net 307 48,68,96,136,192 300,301,302,303,304 0.03 0.3 10000 1024 full 10
  python3 run_nets.py big 307 34,48,68,96,136 300,301,302,303,304 0.01 0.3 10000 1024 full 5
  for k lr wd in net 0.03 0.3 phase 0.3 0 big 0.01 0.3; do
    python3 run_tasks.py $k add,times,squares 0.08,0.15,0.25,0.4 300,301,302 $lr $wd 10000 512
    python3 run_tasks.py $k mixed,s5 0.25,0.4,0.6 300,301,302 $lr $wd 10000 512
  done
  python3 run_nets.py phase 997 17,24,34,48,68,96 300,301,302,303,304 0.3 0 12000 2048 twins 5
  python3 run_nets.py net 997 96,136,192,272 300,301,302,303,304 0.03 0.3 12000 2048 twins 5
  python3 run_nets.py big 997 96,136,192,272,384 300,301,302,303,304 0.01 0.3 12000 2048 twins 5
  python3 run_nets.py phase 3001 34,48,68,96,136 300,301,302 0.3 0 16000 4096 one 3
  python3 run_nets.py net 3001 192,272,384,544 300,301,302 0.03 0.3 16000 4096 one 3
  python3 run_nets.py big 3001 192,272,384,544 300,301,302 0.01 0.3 16000 4096 one 3 ;;
esac
echo "$1 finished $(date)" >> results/finished.txt
# p = 9,973, added after results/forecast_9973.json was committed:  drive.sh big9973
if [ "$1" = big9973 ]; then
  export DERIVE_THREADS=6 VECLIB_MAXIMUM_THREADS=1
  python3 run_jar.py 9973 60,85,120 300 1
  python3 run_nets.py phase 9973 96,137,192 300 0.3 0 16000 8192 one 3
  python3 run_nets.py net 9973 250,349,490 300 0.03 0.3 16000 8192 one 3
fi
