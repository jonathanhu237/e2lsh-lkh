#!/bin/bash
# Run a timing command on one core of a reserved CPU socket of a multi-socket machine:
#   sbatch -n 1 -c 20 --cores-per-socket=10 --threads-per-core=2 \
#     --wrap "scripts/extra/whole_socket.sh DATA_FOLDER COMMAND ..."
# --cores-per-socket makes Slurm wait until one socket has 10 free cores.
# If the job still does not own every CPU that shares the L3 cache, it goes back to the queue.
# It keeps the memory and the cached input files on the local NUMA node.
set -euo pipefail
folder=$1; shift
expand() { tr ',' '\n' | awk -F- '{for (i = $1; i <= ($2 == "" ? $1 : $2); ++i) print i}' | sort -n | paste -sd, ; }
own=$(taskset -cp $$ | sed 's/.*: //' | expand)
first=${own%%,*}
shared=$(expand < /sys/devices/system/cpu/cpu"$first"/cache/index3/shared_cpu_list)
if [ "$own" != "$shared" ]; then
  echo "not a whole socket: $own, L3 is $shared" >&2
  if [ -n "${SLURM_JOB_ID:-}" ]; then scontrol requeue "$SLURM_JOB_ID"; sleep 30; fi
  exit 1
fi
node=$(basename "$(ls -d /sys/devices/system/cpu/cpu"$first"/node*)" | tr -dc 0-9)
core=$((first + 2))
for file in "$folder"/*.f32bin; do
  python3 -c 'import os, sys; os.posix_fadvise(os.open(sys.argv[1], os.O_RDONLY), 0, 0, os.POSIX_FADV_DONTNEED)' "$file"
  numactl --physcpubind="$core" --membind="$node" cat "$file" > /dev/null
done
echo "job ${SLURM_JOB_ID:-none}: core $core, NUMA node $node, L3 CPUs $shared"
exec numactl --physcpubind="$core" --membind="$node" "$@"
