import os
import glob
import shutil
from pathlib import Path


__all__ = ["BpsYamlFiles"]


pkg_dir = Path(os.environ['MULTISITE_TESTS_DIR'])


class BpsYamlFiles:
    def __init__(self, dest_dir, site_info, weekly):
        self.bps_dir = Path(dest_dir) / site_info.name / "bps"
        self.site_info = site_info
        os.makedirs(self.bps_dir, exist_ok=True)
        self.weekly = weekly

    def write_files(self):
        bps_files = sorted(glob.glob(str(pkg_dir / "bps/bps*.yaml")))
        for bps_file in bps_files:
            basename = os.path.basename(bps_file)
            if basename == "bps_baseline.yaml":
                output = self.process_bps_baseline()
            else:
                output = Path(bps_file).read_text(encoding="utf-8")
                output = output.replace("{TRACT_LIST}", self.tract_list)
                output = output.replace("{OUT_COLLECTION}", self.out_collection)
            with open(self.bps_dir / basename, "w") as fobj:
                fobj.write(output)

    def process_bps_baseline(self):
        template = ( (pkg_dir / "bps/bps_baseline.yaml")
                     .read_text(encoding="utf-8") )
        output = (template.replace("{WEEKLY}", self.weekly)
                  .replace("{SITE}", self.site_info.name)
                  .replace("{PAYLOAD_NAME}", self.site_info.payload_name)
                  .replace("{TAGGED_COLLECTION}",
                           self.site_info.tagged_collection)
                  .replace("{OUT_COLLECTION}", self.out_collection))
        return output

    @property
    def out_collection(self):
        if self.site_info.out_collection:
            return self.site_info.out_collection
        return "u/{operator}/{payloadName}"

    @property
    def tract_list(self):
        return ','.join([str(tract) for tract in self.site_info.tracts])
