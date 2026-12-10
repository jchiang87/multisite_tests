import os
import glob
from pathlib import Path
import click
from .utils import get_site_info
from .bps_yaml_files import BpsYamlFiles


_PKG_DIR = Path(os.environ['MULTISITE_TESTS_DIR'])
_TEMPLATE_DIR = _PKG_DIR / "etc/templates"


def deploy_bps_folder(dest_dir, site_info, weekly):
    bps_yaml_files = BpsYamlFiles(dest_dir, site_info, weekly)
    bps_yaml_files.write_files()


@click.group()
def cli():
    """Script to create site-specific run sub-folders"""
    pass


@cli.command("deploy",
             help="Deploy sub-folders for running at designated sites.")
@click.argument("site",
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


@cli.command("update",
             help="Update bps subfolders with current bps yamls.")
@click.argument("site",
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
        deploy_bps_folder(site_dir, site_info[site], weekly)


def main():
    cli()
