# multisite_tests User Guide


## Submission environments: remote vs running at SLAC

### Submitting to IN2P3, LANCS, or RAL

BPS/HTCondor submissions to the sites in the UK and France must use
the HTCondor services running in kubernetes, and since the k8s pods
don't have access to `/sdf/home`, all directories used for submissions
must be in `/sdf/data`, e.g., in the user's `~/rubin-user` area.  In
addition, `/cvmfs` isn't accessible to the k8s pods, so one must use
the shared stack for running `bps`.  Finally, some environment
variables need to be set to give the location information for the
schedd and collector host. The following setup script can be used:

```
source /sdf/group/rubin/sw/htcondor.d/k8s_green/env.sh
source /sdf/group/rubin/sw/w_latest/loadLSST.bash
setup lsst_distrib -t w_latest
```

Unlike submissions for running at SLAC, the submission environment
isn't inherited by the glideins, so one can set up the most recent
shared weekly, while explicitly specifying the CVMFS weekly to use in the
remote batch jobs.

### Submitting at SLAC

A weekly in the CVMFS distributions should be used for the submission
environment, and that weekly will be used in the glideins running in
slurm at SLAC.  Typical set up commands include

```
export WEEKLY=<weekly>
source /cvmfs/sw.lsst.eu/almalinux-x86_64/lsst_distrib/${WEEKLY}/loadLSST.bash
setup lsst_distrib
```

where `<weekly>` would be the desired weekly version.  As we'll see
below, setting the `WEEKLY` environment variable to the desired weekly
version, for both remote and SLAC submissions, will be useful for
running the various applications in this package.

### Cloning and setting up `multisite_tests`

This package should be cloned into a local directory with

```
git clone https://github.com/jchiang87/multisite_tests.git
```

Since it's an eups-able package with executables, it needs to be set up and built:

```
cd multisite_tests
setup -r . -j
scons
```

Local versions of individual packages pointing to ticket branches can be
set up the same way, e.g., doing

```
git clone https://github.com/lsst/drp_pipe.git
cd drp_pipe
git checkout tickets/DM-56113
setup -r . -j
scons
```
will set up the `tickets/DM-56113` branch of `drp_pipe`.


## Site configurations

Configuration information about each site is contained in a
[`site_info.yaml`](../config/site_info.yaml) file.  This includes the
butler repo, collection names, and rucio-related information.  For
SLAC, an example entry would be

```
sites:
  - name: SLAC
    repo: dp2_prep
    rucio_rse: SLAC_BUTLER_DISK
    scope: dp2_prep
    rse_root: /sdf/group/rubin/repo/dp2_prep/
    dtn_url: davs://usdf-xrootd.slac.stanford.edu:1094/lsst/butlerdisk/rucio/repo/dp2_prep/
    tagged_collection: LSSTCam/raw/20250604-20250921/SV_320_15/DM-57008/7277
    tracts: [6343, 6574, 6575, 6576, 6807, 6808, 6809, 6810, 7041, 7042, 7043, 7044]
    payload_name: multisite_test_{computeSite}/{lsstVersion}
    out_collection: ""
```

Here, `tagged_collection` points to the tagged collection to be used
for the raw data at SLAC, and `tracts` lists the tracts to be processed at
SLAC, given how the sky is divided among the four Data Facility sites.
For the output collection, the `out_collection` value will be used, unless
it's an empty string, in which case, the output collection will be set to
`u/{operator}/{payload_name}`.

In addition, the `site_info.yaml` file will contain the lists of
dataset types to be transferred between remote and global (i.e.,
SLAC-sited) steps.  Those lists will be used by the `rucio-scripts` 
executable which generates the transfer scripts.

## Setting up submission directories for each site

The `site-setup` executable can be used to create submission directories
for each site.  The `--help` output for the `deploy` task is

```
Usage: site-setup deploy [OPTIONS] [[ALL|IN2P3|LANCS|RAL|SLAC]]

  Deploy sub-folders for running at designated sites.

Options:
  --weekly TEXT            lsst_distrib weekly version  [required]
  --dest-dir TEXT          top-level directory for sub-folders
  --site-config-file PATH  site config file
  --help                   Show this message and exit.
```

To create folders for all four sites in the current directory, one would do

```
site-setup deploy --weekly <weekly> --dest-dir .
```

Since `ALL` is the default value, folders for all four sites will be populated
with a `bps` subfolder that has the site-specific info (butler repo, tagged collections,
data queries, etc.) written to the `bps` submission yamls.

In addition, a `transfers` folder is created that has all of the transfer scripts for
moving the data between SLAC and the UK and French DFs for the global steps, as well as
scripts for managing the collection chains at the remote sites.

The default value for `--dest-dir` is `.`, and the default value for `--site-config-file`
is [`config/site_info.yaml`](../config/site_info.yaml), the local copy in this package. 
If the `WEEKLY` environment variable is set, then the `--weekly <weekly>`
command line option can be omitted and the environment variable value will be used.

## Submitting workflows

To submit a workflow step to a specific site, `cd` to that folder
and run, e.g.,

```
bps submit bps/bps_step1a_step1b.yaml
```

Remember that submissions to IN2P3, LANCS, or RAL must use the remote
submission environment so that the HTCondor service on k8s will be used.
Unlike submissions for running at SLAC, the glideins will be allocated
automatically.  Submissions to SLAC should use the non-remote environment,
and the user will need to run `allocateNodes.py` to provide the glideins.

## Generating rucio transfer scripts

Although these are generated automatically by the `site-setup` executable,
the `rucio-scripts` executable can be used to do this for individual global
steps:

```
$ rucio-scripts --help
Usage: rucio-scripts [OPTIONS] COMMAND [ARGS]...

  Generate rucio transfer scripts between SLAC and IN2P3, LANCS, RAL.

Options:
  --help  Show this message and exit.

Commands:
  fan-in   Generate scripts to transfer data from remote sites to SLAC.
  fan-out  Generate scripts to transfer data from SLAC to remote sites.

$ rucio-scripts fan-in --help
Usage: rucio-scripts fan-in [OPTIONS]

  Generate scripts to transfer data from remote sites to SLAC.

Options:
  --global-step TEXT       Global step for input dataset types  [required]
  --weekly TEXT            lsst_distrib weekly version  [required]
  --site-config-file PATH  site config file
  --help                   Show this message and exit.
```

### Transferring data from remote sites to SLAC

To generate the scripts to transfer the data from the remote sites for running
`step1d_step2a_step2c` at SLAC, do

```
rucio-scripts fan-in --global-step step1d_step2a_step2c
```

This will generate six files in a `step1d_step2a_step2c` subfolder:

```
$ ls step1d_step2a_step2c/
IN2P3_to_SLAC_transfer.sh    LANCS_to_SLAC_transfer.sh    RAL_to_SLAC_transfer.sh
IN2P3_to_SLAC_transfer.yaml  LANCS_to_SLAC_transfer.yaml  RAL_to_SLAC_transfer.yaml
```

The `.sh` script runs `rucio-register` and `rucio rule` to register the datasets
and trigger the transfers, and the `.yaml` file is used for submission:

```
bps submitcmd LANCS_to_SLAC_transfer.yaml
```

**N.B.**:  The transferred datasets will be written to the corresponding locations in the
local butler repository.  Since the transfers are performed under a shared account, e.g.,
`lsstsvc1` at SLAC, the area where the data will be written needs to have `rubin_users` group
write permissions.  If the run collections live in `u/<username>`, then for the `dp2_prep` repo
at SLAC, the directory permissions need to be set like this

```
chmod g+w /sdf/data/rubin/repo/dp2_prep/u/<username>
```
### Transferring data from SLAC to remote sites

Similarly, for transferring from SLAC to the remote sites, one would run

```
rucio-scripts fan-out --global-step step1d_step2a_step2c
```

which generates 1 file in the corresponding folder:

```
$ ls step1d_step2a_step2c | grep SLAC_to_remote
SLAC_to_remote_transfer.sh
```

This script would be run at SLAC directly from
the submission environment:

```
bash ./SLAC_to_remote_transfer.sh
```

This will run `rucio-register` on the appropriate dataset types
and set the rucio rules for the transfer to all three remote sites.

## Adding transferred datasets to the local collection chain

The `manage-chains` executable can be used to include transferred
datasets into the collection chain used by the bps submissions at a given
site:

```
Usage: manage-chains [OPTIONS] COMMAND [ARGS]...

  Manage collection chain updates at SLAC and the remote sites.

Options:
  --help  Show this message and exit.

Commands:
  remote-scripts  Generate scripts to update chained collections at the...
  update-slac     Add run collections from other sites to the local...
```

To update the collection chain at SLAC, do

```
manage-chains update-slac
```

and the script will query the local butler for all run collections
tranferred from the remote sites, using the information in
`site_info.yaml` to identify them, and it will add them to the local
chained collection so that the next bps submission step can be run.

To update the collection chains at the remote sites, the `manage-chains`
executable will generate the scripts for remote submission:

```
manage-chains remote-scripts
```

This will produce six files, one pair for each remote site:

```
IN2P3_update_chain.py    LANCS_update_chain.py    RAL_update_chain.py
IN2P3_update_chain.yaml  LANCS_update_chain.yaml  RAL_update_chain.yaml
```

These can then be submitted using `bps`, e.g., 

```
bps submitcmd IN2P3_update_chain.yaml
```

Unlike the rucio scripts, the `manage-chains update-slac` command and the 
`manage-chains remote-scripts` are not step-specific.  They can be run at any
time to update the collection chains at the various sites.  Any run collections
from other sites will be appended to the local chain collection, sorted
in reverse order so that more recent collections are searched first for datasets
