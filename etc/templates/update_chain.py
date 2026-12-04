#!/usr/bin/env python
import time
import logging
from lsst.utils.logging import getLogger
import lsst.daf.butler as daf_butler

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

current_chain = butler.registry.getCollectionChain(parent_collection)
run_collections = [_ for _ in run_collections if _ not in current_chain]
if run_collections:
    butler.registry.setCollectionChain(parent_collection,
                                       list(current_chain) + run_collections)
