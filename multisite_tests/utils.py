import os
import stat
from pathlib import Path
from dataclasses import dataclass
import yaml


__all__ = ["read_site_config", "get_site_info", "make_executable",
           "get_global_steps"]


_CONFIG_DIR = Path(os.environ['MULTISITE_TESTS_DIR']) / 'config'


@dataclass
class SiteInfo:
    name: str
    repo: str
    rucio_rse: str
    scope: str
    rse_root: str
    dtn_url: str
    tagged_collection: str
    tracts: list
    payload_name: str
    weekly: str = ""
    ticket: str = ""
    out_collection: str = ""

    @property
    def collection(self):
        if self.out_collection != "":
            return self.out_collection
        user = os.environ['USER']
        payload_name = (self.payload_name.replace("{lsstVersion}", self.weekly)
                        .replace("{computeSite}", self.name))
        return "/".join(["u", user, payload_name])


def get_global_steps(site_config_file=None):
    configs = read_site_config("dstypes", site_config_file=site_config_file)
    global_steps = set("_".join(item.split("_")[:-1]) for item in configs)
    return global_steps


def read_site_config(section, site_config_file=None):
    if site_config_file is None:
        site_config_file = _CONFIG_DIR / 'site_info.yaml'
    with open(site_config_file) as fobj:
        site_config = yaml.safe_load(fobj)
    return site_config[section]


def get_site_info(site_config_file=None, weekly=None, ticket=None):
    site_config = read_site_config('sites', site_config_file=site_config_file)
    site_info = {item['name']: SiteInfo(**item) for item in site_config}
    if weekly is not None:
        for mapping in site_info.values():
            mapping.weekly = weekly
    if ticket is not None:
        for mapping in site_info.values():
            mapping.ticket = ticket
    return site_info


def make_executable(file_path):
    # Get current permissions
    current_permissions = os.stat(file_path).st_mode
    # Add execute permissions for user
    os.chmod(file_path, current_permissions | stat.S_IXUSR)
