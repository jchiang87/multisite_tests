import os
from pathlib import Path
import click
import lsst.daf.butler as daf_butler
from .utils import get_site_info, read_site_config, make_executable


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
    current_chain = [coll for coll in current_chain
                     if coll not in run_collections]
    butler.registry.setCollectionChain(parent_collection,
                                       list(current_chain) + run_collections)


@manage_chains.command("remote-scripts",
                       help=("Generate scripts to update chained collections "
                             "at the remote sites"))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
@click.option("--dest-dir", default=".",
              help="Destination directory for chain management scripts")
def remote_scripts(weekly, site_config_file, dest_dir):
    site_info_dict = get_site_info(site_config_file=site_config_file,
                                   weekly=weekly)
    slac_info = site_info_dict['SLAC']
    butler = daf_butler.Butler(slac_info.repo)
    # Since the run collection list will be written to the template as
    # a rendered string, we need to use enclosing quotes for each
    # entry.
    for site_info in site_info_dict.values():
        if site_info.name == slac_info.name:
            continue
        # Generate the python script to update the collection chains.
        REPO = site_info.repo  # noqa: N806
        PARENT_COLLECTION = site_info.collection  # noqa: N806
        SLAC_PARENT_COLLECTION = slac_info.collection  # noqa: N806
        SCOPE = slac_info.scope  # noqa: N806
        DID = f"Dataset/{slac_info.collection}/{slac_info.name}"  # noqa: N806
        # Use the remote RSE for checking data transfer:
        RSE = site_info.rucio_rse    # noqa: N806
        template = ( (_TEMPLATE_DIR / "update_chain.py")  # noqa: E201
                     .read_text(encoding="utf-8") )  # noqa: E202
        python_script = f"{site_info.name}_update_chain.py"
        with open(Path(dest_dir) / python_script, "w") as fobj:
            fobj.write(template.format(**locals()))
        make_executable(Path(dest_dir) / python_script)

        # Generate bps submitcmd yaml file.
        template = ( (_TEMPLATE_DIR / "remote_job_template.yaml")  # noqa: E201
                     .read_text(encoding="utf-8") )  # noqa: E202
        WEEKLY = weekly  # noqa: N806
        SITE = site_info.name  # noqa: N806
        BASH_SCRIPT = os.path.abspath(  # noqa: N806
            str(Path(dest_dir) / python_script)
        )
        bps_configs = read_site_config('bps_configs',
                                       site_config_file=site_config_file)
        REQUEST_CPUS = bps_configs['requestCpus']  # noqa: N806
        REQUEST_MEMORY = bps_configs['requestMemory']  # noqa: N806
        PAYLOAD_NAME = python_script[:-len(".py")]  # noqa: N806
        yaml_file = f"{SITE}_update_chain.yaml"
        with open(Path(dest_dir) / yaml_file, "w") as fobj:
            fobj.write(template.format(**locals()))
