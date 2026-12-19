import os
import glob
import shutil
from pathlib import Path
from .utils import get_global_steps


__all__ = ["BpsYamlFiles"]


pkg_dir = Path(os.environ['MULTISITE_TESTS_DIR'])


class BpsYamlFiles:
    def __init__(self, dest_dir, site_info, weekly, site_config_file):
        self.site_dir = Path(dest_dir) / site_info.name
        self.bps_dir = self.site_dir / "bps"
        self.site_info = site_info
        os.makedirs(self.bps_dir, exist_ok=True)
        self.weekly = weekly
        self.global_steps = get_global_steps(site_config_file=site_config_file)

    def write_files(self):
        bps_files = sorted(glob.glob(str(pkg_dir / "bps/bps*.yaml")))
        for bps_file in bps_files:
            basename = os.path.basename(bps_file)
            steps = basename[len('bps_'):-len('.yaml')]
            if self.site_info.name != 'SLAC' and steps in self.global_steps:
                # Omit global steps for remote sites.
                continue
            if basename == "bps_baseline.yaml":
                output = self.process_bps_baseline()
            else:
                output = Path(bps_file).read_text(encoding="utf-8")
            output = output.replace("{SITE_DIR}", str(self.site_dir.absolute()))
            output = output.replace("{TRACT_LIST}", self.tract_list)
            output = output.replace("{OUT_COLLECTION}", self.out_collection)
            with open(self.bps_dir / basename, "w") as fobj:
                fobj.write(output)
        self.write_cm_service_yaml()

    def process_bps_baseline(self):
        template = ( (pkg_dir / "bps/bps_baseline.yaml")
                     .read_text(encoding="utf-8") )
        output = (template.replace("{WEEKLY}", self.weekly)
                  .replace("{SITE}", self.site_info.name)
                  .replace("{PAYLOAD_NAME}", self.site_info.payload_name)
                  .replace("{TAGGED_COLLECTION}",
                           self.site_info.tagged_collection))
        return output

    def write_cm_service_yaml(self):
        if self.site_info.name != "SLAC":
            return
        cm_service_yaml = "slac_multisite.yaml"
        template = ( (pkg_dir / "config/cm-service" / cm_service_yaml)
                     .read_text(encoding="utf-8") )
        output = (template.replace("{TRACT_LIST}", self.tract_list)
                  .replace("{OUT_COLLECTION}", self.out_collection)
                  .replace("{WEEKLY}", self.weekly)
                  .replace("{MULTISITE_TESTS_DIR}",
                           os.environ['MULTISITE_TESTS_DIR'])
                  .replace("{TAGGED_COLLECTION}",
                           self.site_info.tagged_collection)
                  .replace("{TICKET}", self.ticket))
        with open(self.site_dir / cm_service_yaml, "w") as fobj:
            fobj.write(output)

    @property
    def out_collection(self):
        if self.site_info.out_collection:
            return self.site_info.out_collection
        return "u/{operator}/{payloadName}"

    @property
    def tract_list(self):
        return ','.join([str(tract) for tract in self.site_info.tracts])

    @property
    def ticket(self):
        try:
            return os.environ['TICKET']
        except KeyError:
            return "null"

    @staticmethod
    def deploy_folder(dest_dir, site_info, weekly, site_config_file):
        bps_yaml_files = BpsYamlFiles(dest_dir, site_info, weekly,
                                      site_config_file)
        bps_yaml_files.write_files()
