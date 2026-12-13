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
            func_name = f"write_{basename[:-len('.yaml')]}"
            if not hasattr(self, func_name):
                # Write the package copy directly to the site bps folder.
                shutil.copy(bps_file, Path(self.bps_dir) / basename)
            else:
                # Run the step-specific method to write the file.
                exec(f"self.{func_name}()")

    def write_bps_baseline(self):
        bps_file = "bps_baseline.yaml"
        template = (pkg_dir / "bps" / bps_file).read_text(encoding="utf-8")
        output = (template.replace("{WEEKLY}", self.weekly)
                  .replace("{SITE}", self.site_info.name)
                  .replace("{PAYLOAD_NAME}", self.site_info.payload_name)
                  .replace("{TAGGED_COLLECTION}", self.site_info.tagged_collection))
        if self.site_info.out_collection:
            output = output.replace("{OUT_COLLECTION}", self.site_info.out_collection)
        else:
            output = output.replace("{OUT_COLLECTION}", "u/{operator}/{payloadName}")
        with open(self.bps_dir / bps_file, "w") as fobj:
            fobj.write(output)

    def write_bps_step1c(self):
        bps_file = "bps_step1c.yaml"
        tract_list = ','.join([str(tract) for tract in self.site_info.tracts])
        bps_template = (pkg_dir / "bps" / bps_file).read_text(encoding="utf-8")
        output = bps_template.replace("{TRACT_LIST}", tract_list)
        with open(self.bps_dir / bps_file, "w") as fobj:
            fobj.write(output)

    def write_bps_step2e(self):
        bps_file = "bps_step2e.yaml"
        tract_list = ','.join([str(tract) for tract in self.site_info.tracts])
        bps_template = (pkg_dir / "bps" / bps_file).read_text(encoding="utf-8")
        output = bps_template.replace("{TRACT_LIST}", tract_list)
        with open(self.bps_dir / bps_file, "w") as fobj:
            fobj.write(output)
