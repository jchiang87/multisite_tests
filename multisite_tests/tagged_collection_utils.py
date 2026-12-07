from collections import defaultdict
import pandas as pd
from tqdm import tqdm
import lsst.daf.butler as daf_butler


__all__ = ["extract_data_ids", "get_isolated_star_refs",
           "make_tagged_collection", "make_chained_collection",
           "prepend_collection"]


def extract_data_ids(butler, refs, coll):
    print("processing", coll)
    data = defaultdict(list)
    for ref in tqdm(refs):
        data_id = ref.dataId.to_simple().model_dump()['dataId']
        data['collection'].append(coll)
        data['size'].append(len(butler.get(ref)))
        for k, v in data_id.items():
            data[k].append(v)
    return pd.DataFrame(data)


def get_isolated_star_refs(butler, collections, dstypes=None):
    if dstypes is None:
        dstypes = ['isolated_star', 'isolated_star_association']

    # Fill a data frame with catalog sizes for each collection-tract
    # combination.  Also, make dicts of dataset refs indexed by
    # collection-tract.
    dfs = []
    ref_maps = {}
    for collection in collections:
        for dstype in dstypes:
            try:
                refs = butler.query_datasets(dstype, collections=[collection])
            except daf_butler.EmptyQueryResultError:
                continue
            ref_maps[(collection, dstype)] = {ref.dataId['tract']: ref for
                                              ref in refs}
            if dstype == dstypes[-1]:
                dfs.append(extract_data_ids(butler, refs, collection))
    df0 = pd.concat(dfs)

    # Select dataset refs by picking the catalog with the most entries.
    selected_refs = []
    for tract in sorted(set(df0['tract'])):
        df = df0.query(f"tract == {tract}")
        if len(df) == 1:
            collection = df.iloc[0]['collection']
        else:
            collection = df.sort_values('size')['collection'].iloc[-1]
        for dstype in dstypes:
            if (collection, dstype) not in ref_maps:
                continue
            selected_refs.append(ref_maps[(collection, dstype)][tract])

    return selected_refs


def make_tagged_collection(butler, parent, refs, overwrite=True):
    if overwrite:
        try:
            butler.registry.removeCollection(parent)
        except daf_butler.MissingCollectionError:
            pass
    butler.registry.registerCollection(parent)
    butler.registry.associate(parent, refs)


def make_chained_collection(butler, parent, chain):
    try:
        butler.registry.removeCollection(parent)
    except daf_butler.MissingCollectionError:
        pass
    butler.registry.registerCollection(parent,
                                       type=daf_butler.CollectionType.CHAINED)
    butler.registry.setCollectionChain(parent, chain)


def prepend_collection(butler, parent, collection):
    current_chain = butler.registry.getCollectionChain(parent)
    butler.registry.setCollectionChain(parent, [collection] + current_chain)
