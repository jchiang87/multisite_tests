#!/usr/bin/env python
import time
import logging
from rucio.client import Client
from lsst.utils.logging import getLogger
import lsst.daf.butler as daf_butler


_CLIENT = Client()


def data_ready(scope, did, rse, logger):
    ds = _CLIENT.get_metadata(scope, did)
    for rep in _CLIENT.list_dataset_replicas(scope, did):
        if rep['rse'] == rse:
            logger.info("%s: %s of %s transferred",
                        rse, rep['available_length'], rep['length'])
            return (rep['available_length'] == rep['length']
                    and rep['length'] > 0)
    return False


logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
logger = getLogger("update_chain")

repo = "{REPO}"
run_collections = [{RUN_COLLECTIONS}]
parent_collection = "{PARENT_COLLECTION}"

butler = daf_butler.Butler(repo, writeable=True)

# Wait for all of the expected run collections to appear.
while True:
    logger.info("Checking for collections.")
    try:
        butler.registry.queryCollections(run_collections)
    except daf_butler.MissingCollectionError:
        pass
    else:
        break
    time.sleep(60)

# Append the new run collections to the current parent.
current_chain = butler.registry.getCollectionChain(parent_collection)
run_collections = [_ for _ in run_collections if _ not in current_chain]
if run_collections:
    butler.registry.setCollectionChain(parent_collection,
                                       list(current_chain) + run_collections)

# Wait for all datasets to be delivered.
while not data_ready("{SCOPE}", "{DID}", "{RSE}", logger):
    time.sleep(60)
