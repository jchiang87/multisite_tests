import os
from pathlib import Path
import click
from .utils import read_site_config, get_site_info

__all__ = ["generate_rucio_scripts"]


_CONFIG_DIR = Path(os.environ['MULTISITE_TESTS_DIR']) / 'config'


@click.command("generate")
@click.argument("src_site")
@click.argument("dest_site")
@click.option("--dstype-config", required=True,
              help="Config entry for dstypes to transfer")
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--ticket", default=None, envvar="TICKET",
              help="JIRA ticket number, e.g., 'DM-57008'")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def generate_rucio_scripts(src_site, dest_site, dstype_config,
                           weekly, ticket, site_config_file=None):
    # Generate shell script.
    dstypes = read_site_config(
        'dstypes', site_config_file=site_config_file)[dstype_config]
    template = ( (_CONFIG_DIR / "rucio_transfer_template.bash")
                 .read_text(encoding="utf-8") )
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly,
                              ticket=ticket)
    src = site_info[src_site]
    dest = site_info[dest_site]
    dataset_type_list = ' '.join(dstypes)
    shell_script = f"{src_site}_to_{dest_site}_transfer.sh"
    with open(shell_script, "w") as fobj:
        fobj.write(template.format(**locals()))

    # Generate bps submitcmd yaml file.
    template = ( (_CONFIG_DIR / "remote_job_template.yaml")
                 .read_text(encoding="utf-8") )
    WEEKLY = weekly
    SITE = src.name
    BASH_SCRIPT = os.path.abspath(f"./{shell_script}")
    bps_configs = read_site_config('bps_configs',
                                   site_config_file=site_config_file)
    REQUEST_CPUS = bps_configs['requestCpus']
    REQUEST_MEMORY = bps_configs['requestMemory']
    PAYLOAD_NAME = shell_script[:-len(".sh")]
    yaml_file = f"{src_site}_to_{dest_site}_transfer.yaml"
    with open(yaml_file, "w") as fobj:
        fobj.write(template.format(**locals()))
