import os
from collections import defaultdict
from pathlib import Path
import warnings
import pandas as pd
import lsst.daf.butler as daf_butler
from lsst.pipe.base import Pipeline

repo = "dp2_prep"
butler = daf_butler.Butler(repo)
pipeline_yaml = (Path(os.environ["DRP_PIPE_DIR"]) / "pipelines"
                 / "LSSTCam" / "DRP.yaml")
pipeline = Pipeline.from_uri(pipeline_yaml)

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    pg = pipeline.to_graph(registry=butler.registry)

exclude = {'the_monster_20250219',
           'skyMap',
           'fgcmLookUpTable',
           'de440s',
           'earth_2025_250826_2125_predict',
           'earth_620120_250826',
           'earth_latest_high_prec',
           'linux_p1550p2650',
           'mpcorb',
           'naif0012',
           'obscodes',
           'pck00010',
           'sb441_n16'}

dstype_tasks = defaultdict(list)

inputs = defaultdict(set)
outputs = defaultdict(set)
stages = [_ for _ in pg.task_subsets if _.startswith('st')]
for stage in stages:
    stage_name = stage.split('-')[0]
    for task in pg.task_subsets[stage]:
        my_outputs = pg.outputs_of(task)
        for dstype in my_outputs:
            dstype_tasks['task'].append(task)
            dstype_tasks['dstype'].append(dstype)
        outputs[stage_name].update(my_outputs)
    for task in pg.task_subsets[stage]:
        task_inputs = pg.inputs_of(task)
        my_inputs = {key for key, value in task_inputs.items()
                     if not value.is_calibration}
        inputs[stage_name].update(my_inputs.difference(outputs[stage_name]))
    inputs[stage_name].difference_update(exclude)
inputs = dict(inputs)
outputs = dict(outputs)
dstype_tasks = pd.DataFrame(dstype_tasks)
dstype_task_map = dict(zip(dstype_tasks['dstype'], dstype_tasks['task']))

print("inputs to step 2a from stage 1:")
for item in sorted(outputs['stage1'].intersection(inputs['step2a'])):
    print(f"- {item}")
print()

print("inputs to step 2c from stage 1:")
for item in sorted(outputs['stage1'].intersection(inputs['step2a'])):
    print(f"- {item}")
print()

print("inputs to steps 2d and later from steps 2[ac]:")
post_2c_inputs = set.union(inputs['step2d'], inputs['step2e'],
                           inputs['step2f'], inputs['stage3'],
                           inputs['stage4'])
post_2c_outputs = set.union(outputs['step2a'], outputs['step2c'])
for item in sorted(post_2c_outputs.intersection(post_2c_inputs)):
    print(f"- {item}")
print()

print("inputs to stages 3 and 4 from stage 2:")
items = outputs['stage2'].intersection(inputs['stage3'])
items.update(outputs['stage2'].intersection(inputs['stage4']))
for item in sorted(items):
    print(f"- {item}")
print()


def get_constraint_inputs(step_list):
    if isinstance(step_list, str):
        step_list = [step_list]
    my_inputs = set.union(*[inputs[step] for step in step_list])
    my_outputs = set.union(*[outputs[step] for step in step_list])
    all_dstypes = my_inputs.difference(my_outputs)
    minimal_dstypes = set()
    viable_dstypes = {}
    for dstype in all_dstypes:
        if dstype not in dstype_task_map:
            viable_dstypes[dstype] = dstype
        else:
            task = dstype_task_map[dstype]
            viable_dstypes[task] = all_dstypes.intersection(
                dstype_tasks.query(f"task=='{task}'")['dstype']
            ).pop()
    return sorted(viable_dstypes.values())


for step_combo in [('step1a', 'step1b'),
                   ('step1c', 'step1d'),
                   ('step2a', 'step2c'),
                   'step2d',
                   ('step2e', 'step2f'),
                   'step3a',
                   ('step3b', 'step3c'),
                   'step3d',
                   'step4a',
                   'step4b',
                   'step4c',
                   'step4d',
                   'step4e',
                   'step4f']:
    print(step_combo)
    print(','.join(get_constraint_inputs(step_combo)))
    print()
