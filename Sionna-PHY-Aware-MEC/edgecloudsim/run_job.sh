#!/bin/sh
# usage: run_job.sh SCENARIO POLICY ITE MIN MAX STEP [TAG]
# Extra JVM switches go in EXTRA, e.g.
#   EXTRA="-Dsionna.cloudViaRadio=true" ./run_job.sh SIONNA_FR1 PHY_AWARE 1 1200 2000 800 cvr
#   EXTRA="-Dsionna.tableSuffix=_nopathfix" ./run_job.sh SIONNA_FR1 PHY_AWARE 1 1200 2000 800 fix
#   EXTRA="-Dphy.rules=1" ./run_job.sh SIONNA_FR1 PHY_AWARE 1 1200 2000 800 r1
cd "${ECS_HOME:-$(pwd)}"
S=$1; P=$2; I=$3; TAG=${7:-base}
mkdir -p ./runs
C=./runs/cfg_${TAG}_${S}_${P}_${I}.properties
sed -e "s/^min_number_of_mobile_devices=.*/min_number_of_mobile_devices=$4/" -e "s/^max_number_of_mobile_devices=.*/max_number_of_mobile_devices=$5/" -e "s/^mobile_device_counter_size=.*/mobile_device_counter_size=$6/" -e "s/^orchestrator_policies=.*/orchestrator_policies=$P/" -e "s/^simulation_scenarios=.*/simulation_scenarios=$S/" -e "s/^file_log_enabled=.*/file_log_enabled=false/" scripts/tutorial3/config/default_config.properties > $C
java -Xmx1500m $EXTRA -Dsionna.dir=scripts/tutorial3/sionna -Decs.iteration=$I -cp "bin:lib/*" edu.boun.edgecloudsim.applications.tutorial3.MainApp $C scripts/tutorial3/config/edge_devices.xml scripts/tutorial3/config/applications.xml /tmp/out_${TAG}_${S}_${P}_${I} $I > ./runs/log_${TAG}_${S}_${P}_${I}.txt 2>&1
echo "$(date +%T) done $TAG $S $P $I" >> ./runs/progress.txt
