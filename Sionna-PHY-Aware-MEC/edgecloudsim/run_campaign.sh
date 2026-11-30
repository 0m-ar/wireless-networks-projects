#!/bin/sh
# Run from the EdgeCloudSim root after compiling into ./bin
# ECS_HOME=$(pwd) sh run_campaign.sh   (2 jobs in parallel)
mkdir -p runs
cat jobs.txt | xargs -P 2 -L 1 sh ./run_job.sh
