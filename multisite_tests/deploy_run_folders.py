import os
import glob
from pathlib import Path
import click
from .utils import get_site_info, read_site_config
from .bps_yaml_files import BpsYamlFiles
from .rucio_registration import fan_in, fan_out
from .manage_chains import remote_scripts


_PKG_DIR = Path(os.environ['MULTISITE_TESTS_DIR'])
_TEMPLATE_DIR = _PKG_DIR / "etc/templates"


def deploy_bps_folder(dest_dir, site_info, weekly):
    bps_yaml_files = BpsYamlFiles(dest_dir, site_info, weekly)
    bps_yaml_files.write_files()


def write_transfer_scripts(weekly, site_config_file, dest_dir):
    # Write all of the transfer scripts.
    dstype_configs = read_site_config("dstypes", site_config_file)
    for global_step_config in dstype_configs:
        if global_step_config.endswith("_inputs"):
            global_step = global_step_config[:-len("_inputs")]
            transfer_dir = Path(dest_dir) / "transfers"
            fan_in.callback(global_step, weekly, site_config_file, transfer_dir)
        elif global_step_config.endswith("_outputs"):
            global_step = global_step_config[:-len("_outputs")]
            transfer_dir = Path(dest_dir) / "transfers"
            fan_out.callback(global_step, weekly, site_config_file,
                             transfer_dir)


@click.group()
def cli():
    """Script to create site-specific run sub-folders"""
    pass


@cli.command("deploy",
             help="Deploy sub-folders for running at designated sites.")
@click.argument("site", default="ALL",
                type=click.Choice(["ALL", "IN2P3", "LANCS", "RAL", "SLAC"]))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--dest-dir", default='.',
              help="top-level directory for sub-folders")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def deploy(site, weekly, dest_dir, site_config_file):
    if site == "ALL":
        sites = ["IN2P3", "LANCS", "RAL", "SLAC"]
    else:
        sites = [site]

    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
    for site in sites:
        site_dir = Path(dest_dir) / site
        if os.path.isdir(site):
            continue
        os.makedirs(site_dir, exist_ok=True)
        deploy_bps_folder(dest_dir, site_info[site], weekly)
    write_transfer_scripts(weekly, site_config_file, dest_dir)
    # Write manage-chains remote scripts.
    remote_scripts.callback(weekly, site_config_file,
                            Path(dest_dir) / "transfers")

@cli.command("update",
             help="Update bps subfolders with current bps yamls.")
@click.argument("site", default="ALL",
                type=click.Choice(["ALL", "IN2P3", "LANCS", "RAL", "SLAC"]))
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--dest-dir", default='.',
              help="top-level directory for sub-folders")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def update(site, weekly, dest_dir, site_config_file):
    if site == "ALL":
        sites = ["IN2P3", "LANCS", "RAL", "SLAC"]
    else:
        sites = [site]
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
    for site in sites:
        site_dir = Path(dest_dir) / site
        if not os.path.isdir(site_dir):
            raise RuntimeError(f"{site_dir} does not exist")
        # Clear out bps sub-folder, make new symlinks and bps_baseline.yaml.
        for item in glob.glob(str(site_dir / "bps/bps*.yaml")):
            os.remove(item)
        deploy_bps_folder(dest_dir, site_info[site], weekly)
    write_transfer_scripts(weekly, site_config_file, dest_dir)
    # Write manage-chains remote scripts.
    remote_scripts.callback(weekly, site_config_file,
                            Path(dest_dir) / "transfers")


def main():
    cli()
