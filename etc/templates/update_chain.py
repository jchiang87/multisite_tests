#!/usr/bin/env python

import lsst.daf.butler as daf_butler

repo = "{REPO}"
run_collections = [{RUN_COLLECTIONS}]
parent_collection = "{PARENT_COLLECTION}"

butler = daf_butler.Butler(repo, writeable=True)
current_chain = butler.registry.getCollectionChain(parent_collection)
run_collections = [_ for _ in run_collections if _ not in current_chain]
if run_collections:
    butler.registry.setCollectionChain(parent_collection,
                                       list(current_chain) + run_collections)
