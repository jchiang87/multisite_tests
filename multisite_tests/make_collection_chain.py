import click
import lsst.daf.butler as daf_butler
from multisite_tests import get_site_info


@click.command("make_collection_chain",
               help=("Add run collections from other sites "
                     "to the local chained collection."))
@click.argument("local_site")
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def make_collection_chain(weekly, local_site, site_config_file):
    """
    Find all run collections from the four sites, and create
    a chained collection under the local_site collection.
    """
    site_info = get_site_info(weekly=weekly)

    butler = daf_butler.Butler(site_info[local_site].repo, writeable=True)

    run_collections = []
    for site in site_info:
        if site == local_site:
            continue
        remote_collection = site_info[site].collection
        print(remote_collection, end=":\n", flush=True)
        collections = butler.registry.queryCollections(f"{remote_collection}/*")
        print("  ", collections)
        run_collections.extend(collections)

    run_collections = sorted(run_collections, reverse=True)

    parent_collection = site_info[local_site].collection
    current_chain = butler.registry.getCollectionChain(parent_collection)
    run_collections = [coll for coll in run_collections
                       if coll not in current_chain]
    butler.registry.setCollectionChain(parent_collection,
                                       list(current_chain) + run_collections)
