import os
from pathlib import Path
import click
from .utils import read_site_config, get_site_info

__all__ = ["fan_in", "fan_out", "generate_rucio_scripts"]


_TEMPLATE_DIR = Path(os.environ['MULTISITE_TESTS_DIR']) / 'etc/templates'


def generate_rucio_scripts(src_site, dest_site, dstype_config,
                           weekly, site_config_file=None, dest_dir="."):
    os.makedirs(dest_dir, exist_ok=True)
    # Generate shell script.
    try:
        dstypes = read_site_config(
            'dstypes', site_config_file=site_config_file)[dstype_config]
    except KeyError:
        print(f"No {dstype_config} config")
        return
    template = ( (_TEMPLATE_DIR / "rucio_transfer_template.bash")  # noqa: E201
                 .read_text(encoding="utf-8") )  # noqa: E202
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
    src = site_info[src_site]
    dest_rse_list = site_info[dest_site].rucio_rse
    dataset_type_list = ' '.join(dstypes)
    shell_script = f"{src_site}_to_{dest_site}_transfer.sh"
    with open(Path(dest_dir) / shell_script, "w") as fobj:
        fobj.write(template.format(**locals()))

    # Generate bps submitcmd yaml file for running at remote sites.
    template = ( (_TEMPLATE_DIR / "remote_job_template.yaml")  # noqa: E201
                 .read_text(encoding="utf-8") )  # noqa: E202
    WEEKLY = weekly  # noqa: N806
    SITE = src.name  # noqa: N806
    executable = str(Path(dest_dir) / shell_script)
    BASH_SCRIPT = os.path.abspath(executable)  # noqa: N806
    bps_configs = read_site_config('bps_configs',
                                   site_config_file=site_config_file)
    REQUEST_CPUS = bps_configs['requestCpus']  # noqa: N806
    REQUEST_MEMORY = bps_configs['requestMemory']  # noqa: N806
    PAYLOAD_NAME = shell_script[:-len(".sh")]  # noqa: N806
    yaml_file = f"{src_site}_to_{dest_site}_transfer.yaml"
    with open(Path(dest_dir) / yaml_file, "w") as fobj:
        fobj.write(template.format(**locals()))


@click.group()
def rucio_scripts():
    """
    Generate rucio transfer scripts between SLAC and IN2P3, LANCS, RAL.
    """
    pass


@rucio_scripts.command("fan-in",
                       help=("Generate scripts to transfer data from "
                             "remote sites to SLAC."))
@click.option("--global-step", required=True,
              help="Global step for input dataset types")
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
@click.option("--dest-dir", default=".",
              help="Top-level directory for writing rucio transfer scripts.")
def fan_in(global_step, weekly, site_config_file, dest_dir):
    outdir = Path(dest_dir) / global_step
    for src_site in ("IN2P3", "LANCS", "RAL"):
        generate_rucio_scripts(src_site, "SLAC", global_step + "_inputs",
                               weekly, site_config_file=site_config_file,
                               dest_dir=outdir)


@rucio_scripts.command("fan-out",
                       help=("Generate scripts to transfer data from "
                             "SLAC to remote sites."))
@click.option("--global-step", required=True,
              help="Global step for output dataset types")
@click.option("--weekly", required=True, envvar="WEEKLY",
              help="lsst_distrib weekly version")
@click.option("--site-config-file", default=None, type=click.Path(exists=True),
              help="site config file", envvar="SITE_CONFIG_FILE")
@click.option("--dest-dir", default=".",
              help="Top-level directory for writing rucio transfer scripts.")
def fan_out(global_step, weekly, site_config_file, dest_dir):
    outdir = Path(dest_dir) / global_step
    os.makedirs(outdir, exist_ok=True)
    # Generate shell script.
    dstype_config = global_step + "_outputs"
    try:
        dstypes = read_site_config(
            'dstypes', site_config_file=site_config_file)[dstype_config]
    except KeyError:
        print(f"No {dstype_config} config")
        return
    template = ( (_TEMPLATE_DIR / "rucio_transfer_template.bash")  # noqa: E201
                 .read_text(encoding="utf-8") )  # noqa: E202
    site_info = get_site_info(site_config_file=site_config_file, weekly=weekly)
    src_site = 'SLAC'
    src = site_info[src_site]
    dataset_type_list = ' '.join(dstypes)
    dest_rse_list = ' '.join([site_info[_].rucio_rse for _ in
                             ('IN2P3', 'LANCS', 'RAL')])
    shell_script = f"{src_site}_to_remote_transfer.sh"
    with open(Path(outdir) / shell_script, "w") as fobj:
        fobj.write(template.format(**locals()))
