#!/usr/bin/env python
import time
import logging
from rucio.client import Client
from lsst.utils.logging import getLogger
import lsst.daf.butler as daf_butler


_CLIENT = Client()


def data_ready(scope, did, rse, logger):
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
parent_collection = "{PARENT_COLLECTION}"

butler = daf_butler.Butler(repo, writeable=True)
registry = butler.registry

# Wait for all datasets to be delivered.
while not data_ready("{SCOPE}", "{DID}", "{RSE}", logger):
    time.sleep(60)

# Get current chain, excluding existing run collections from SLAC, so
# that they can be re-ordered.
current_chain = [_ for _ in registry.getCollectionChain(parent_collection)
                 if not _.startswith("{SLAC_PARENT_COLLECTION}")]

# Gather available SLAC run collections and sort in reverse order so
# that more recent collections are used in case of re-runs.
run_collections = registry.queryCollections("{SLAC_PARENT_COLLECTION}/*")
run_collections.sort(reverse=True)
butler.registry.setCollectionChain(parent_collection,
                                   current_chain + run_collections)

# Print resulting collection chain (exclude calibs)
current_chain = butler.registry.getCollectionChain(parent_collection)
message = ("Resulting chain (excluding calibs):\n" +
           "\n".join([_ for _ in current_chain if "calib" not in _]))
logger.info(message)
