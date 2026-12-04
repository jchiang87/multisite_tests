import os
from pathlib import Path
import click
from .utils import read_site_config, get_site_info

__all__ = ["generate_rucio_scripts"]


_TEMPLATE_DIR = Path(os.environ['MULTISITE_TESTS_DIR']) / 'etc/templates'


@click.command("generate")
@click.argument("src_site")
@click.argument("dest_site")
@click.option("--dstype-config", required=True,
              help="Config entry for dstypes to transfer")
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
def generate_rucio_scripts(src_site, dest_site, dstype_config,
                           weekly, site_config_file=None):
    # Generate shell script.
    dstypes = read_site_config(
        'dstypes', site_config_file=site_config_file)[dstype_config]
    template = ( (_TEMPLATE_DIR / "rucio_transfer_template.bash")  # noqa: E201
                 .read_text(encoding="utf-8") )  # noqa: E202
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
    src = site_info[src_site]
    dest = site_info[dest_site]
    dataset_type_list = ' '.join(dstypes)
    shell_script = f"{src_site}_to_{dest_site}_transfer.sh"
    with open(shell_script, "w") as fobj:
        fobj.write(template.format(**locals()))

    if src_site != "SLAC":
        # Generate bps submitcmd yaml file for running at remote sites.
        template = ( (_TEMPLATE_DIR / "remote_job_template.yaml")  # noqa: E201
                     .read_text(encoding="utf-8") )  # noqa: E202
        WEEKLY = weekly  # noqa: N806
        SITE = src.name  # noqa: N806
        BASH_SCRIPT = os.path.abspath(f"./{shell_script}")  # noqa: N806
        bps_configs = read_site_config('bps_configs',
                                       site_config_file=site_config_file)
        REQUEST_CPUS = bps_configs['requestCpus']  # noqa: N806
        REQUEST_MEMORY = bps_configs['requestMemory']  # noqa: N806
        PAYLOAD_NAME = shell_script[:-len(".sh")]  # noqa: N806
        yaml_file = f"{src_site}_to_{dest_site}_transfer.yaml"
        with open(yaml_file, "w") as fobj:
            fobj.write(template.format(**locals()))
