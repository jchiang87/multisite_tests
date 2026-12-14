#!/usr/bin/env bash

export BUTLER_REPO={src.repo}
export MAIN_COLLECTION={src.collection}
export DATASET=Dataset/$MAIN_COLLECTION/{src.name}
export SCOPE={src.scope}

rucio whoami

cat <<EOF >rucio_register.cfg
rucio_rse: "{src.rucio_rse}"
scope: {src.scope}
rse_root: "{src.rse_root}"
dtn_url: "{src.dtn_url}"
EOF

export CONFIG_FILE=rucio_register.cfg

for dstype in {dataset_type_list}; do
  rucio-register data-products \
    --repo $BUTLER_REPO \
    --rucio-dataset $DATASET \
    --rucio-register-config $CONFIG_FILE \
    --collections $MAIN_COLLECTION \
    --dataset-type $dstype \
    --log-level INFO \
    --chunk-size 30
done

DID=$SCOPE:$DATASET
for dest_rse in {dest_rse_list}; do
  RSES={src.rucio_rse}\|$dest_rse
  if rucio rule list --did "$DID" | grep -qF "$RSES"; then
      echo "Rule already exists"
  else
      set -xe
      rucio rule add --copies 2 --rses "$RSES" "$DID"
      set +xe
  fi
done

sleep 20

set -xe
rucio replica list dataset $DID
set +xe
