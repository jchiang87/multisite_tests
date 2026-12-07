import os
from pathlib import Path
import click
import lsst.daf.butler as daf_butler
from .utils import get_site_info, read_site_config, make_executable
from .tagged_collection_utils import (get_isolated_star_refs,
                                      make_tagged_collection,
                                      prepend_collection)


_TEMPLATE_DIR = Path(os.environ['MULTISITE_TESTS_DIR']) / 'etc/templates'


@click.group()
def manage_chains():
    """
    Manage collection chain updates at SLAC and the remote sites.
    """
    pass


@manage_chains.command("update-slac",
                       help=("Add run collections from other sites "
                             "to the local chained collection at SLAC."))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def update_slac(weekly, site_config_file):
    """
    Find all run collections from the remote sites, and create
    a chained collection under the SLAC collection.
    """
    local_site = "SLAC"
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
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


@manage_chains.command("remote-scripts",
                       help=("Generate scripts to update chained collections "
                             "at the remote sites"))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def remote_scripts(weekly, site_config_file):
    site_info_dict = get_site_info(site_config_file=site_config_file,
                                   weekly=weekly)
    slac_info = site_info_dict['SLAC']
    butler = daf_butler.Butler(slac_info.repo)
    # The last run collection produced at SLAC will contain the
    # transferred data products.
    run_collections = butler.registry.queryCollections(
        f"{slac_info.collection}/*")
    run_collections = sorted(f'"{_}"' for _ in run_collections)
    for site_info in site_info_dict.values():
        if site_info.name == slac_info.name:
            continue
        # Generate the python script to update the collection chains.
        REPO = site_info.repo  # noqa: N806
        RUN_COLLECTIONS = ','.join(run_collections[-1:])  # noqa: N806
        PARENT_COLLECTION = site_info.collection  # noqa: N806
        SCOPE = slac_info.scope  # noqa: N806
        DID = f"Dataset/{slac_info.collection}/{slac_info.name}"  # noqa: N806
        # Use the remote RSE for checking data transfer:
        RSE = site_info.rucio_rse    # noqa: N806
        template = ( (_TEMPLATE_DIR / "update_chain.py")  # noqa: E201
                     .read_text(encoding="utf-8") )  # noqa: E202
        python_script = f"{site_info.name}_update_chain.py"
        with open(python_script, "w") as fobj:
            fobj.write(template.format(**locals()))
        make_executable(python_script)

        # Generate bps submitcmd yaml file.
        template = ( (_TEMPLATE_DIR / "remote_job_template.yaml")  # noqa: E201
                     .read_text(encoding="utf-8") )  # noqa: E202
        WEEKLY = weekly  # noqa: N806
        SITE = site_info.name  # noqa: N806
        BASH_SCRIPT = os.path.abspath(f"./{python_script}")  # noqa: N806
        bps_configs = read_site_config('bps_configs',
                                       site_config_file=site_config_file)
        REQUEST_CPUS = bps_configs['requestCpus']  # noqa: N806
        REQUEST_MEMORY = bps_configs['requestMemory']  # noqa: N806
        PAYLOAD_NAME = python_script[:-len(".py")]  # noqa: N806
        yaml_file = f"{SITE}_update_chain.yaml"
        with open(yaml_file, "w") as fobj:
            fobj.write(template.format(**locals()))


@manage_chains.command("isolated-stars",
                       help=("Make tagged collections of isolated_stars* "
                             "dstypes, selecting largest catalog per tract."))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
@click.option("--tagged-collection", default=None,
              help="Tagged collection name")
@click.option("--prepend", default=True,
              help="Flag to prepend to SLAC chained collection")
def isolated_stars(weekly, site_config_file, tagged_collection, prepend):
    site_info_dict = get_site_info(site_config_file=site_config_file,
                                   weekly=weekly)
    slac_info = site_info_dict['SLAC']
    butler = daf_butler.Butler(slac_info.repo, writeable=True)
    collections = []
    for site_info in site_info_dict.values():
        collections.extend(
            butler.registry.queryCollections(f"{site_info.collection}/*")
        )
    refs = get_isolated_star_refs(butler, collections)
    if tagged_collection is None:
        tagged_collection = f"{slac_info.collection}/isolated_stars"
    print("Creating", tagged_collection)
    make_tagged_collection(butler, tagged_collection, refs)
    if prepend:
        prepend_collection(butler, slac_info.collection, tagged_collection)
