import json, pathlib, textwrap
from pathlib import Path
n=json.loads(Path('Surya-Evidence-QLoRA.ipynb').read_text(encoding='utf8'))
n['metadata']={'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'language_info':{'name':'python'},'accelerator':'GPU'}
c=n['cells']
s=[''.join(x['source']) for x in c]
s[0]='# Surya Atlas | Kaggle T4 x2\nUse a private notebook with Internet enabled and GPU T4 x2. Run all cells. A single GPU is also supported. One epoch of rank-16 QLoRA, eight examples per optimizer step, validation and checkpointing every 50 steps and at the end. Checkpoints are local to the working directory. Download surya-evidence-results.zip from Output after evaluation.'
s[1]=s[1].replace('%pip -q install', "%pip -q install 'torch>=2.6' ")
s[2]=s[2].replace('print(torch.cuda.get_device_name(0))','print([torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])')
s[3]=s[3].replace('    set_seed(42)', '''    rank = int(os.environ.get('LOCAL_RANK', '0'))
    world = int(os.environ.get('WORLD_SIZE', '1'))
    torch.cuda.set_device(rank)
    print(f'Worker {rank}/{world} on {torch.cuda.get_device_name(rank)}', flush=True)
    set_seed(42)''').replace("device_map={'': 0}","device_map={'': rank}").replace('gradient_accumulation_steps=8','gradient_accumulation_steps=8 // world, ddp_find_unused_parameters=False').replace("eval_strategy='epoch', save_strategy='epoch',","eval_strategy='steps', eval_steps=50, save_strategy='steps', save_steps=50,").replace('    trainer.train(resume_from_checkpoint=args.resume)', '''    from transformers import TrainerCallback
    class FinalValidation(TrainerCallback):
        def on_step_end(self, args, state, control, **kwargs):
            if state.global_step == state.max_steps:
                control.should_evaluate = control.should_save = True
            return control
    trainer.add_callback(FinalValidation())
    trainer.train(resume_from_checkpoint=args.resume)''').replace('    tokenizer.save_pretrained(destination)', '''    trainer.accelerator.wait_for_everyone()
    if rank == 0:
        tokenizer.save_pretrained(destination)
    if torch.distributed.is_initialized():
        torch.distributed.destroy_process_group()
    if rank != 0:
        return''')
s[4]='''import subprocess, sys, os
workers = min(2, torch.cuda.device_count())
cmd = [sys.executable, '-m', 'torch.distributed.run', '--standalone', f'--nproc_per_node={workers}', 'train.py']
if any(Path('surya-evidence-v2/checkpoints').glob('checkpoint-*/trainer_state.json')):
    cmd.append('--resume')
subprocess.run(cmd, check=True, env=dict(os.environ, TOKENIZERS_PARALLELISM='false', USE_TF='0', USE_FLAX='0', NCCL_P2P_DISABLE='1', NCCL_IB_DISABLE='1', PYTHONUNBUFFERED='1'))'''
s[5]=s[5].split('\n',1)[1].split('files.download')[0]+"print(Path('surya-evidence-results.zip').resolve())"
for i,x in enumerate(c):
    x['source']=s[i].splitlines(True)
    x['metadata']={}
    if i:
        x.update(outputs=[],execution_count=None)
        if i != 1: compile(s[i].split('\n',1)[-1] if i in (1,3) else s[i],str(i),'exec')
out=Path('Surya-Atlas-Kaggle-T4x2.ipynb')
out.write_text(json.dumps(n,ensure_ascii=False),encoding='utf8')
print(out.resolve(),out.stat().st_size)
import tempfile,os
with tempfile.TemporaryDirectory() as d:
    here=os.getcwd()
    try:
        os.chdir(d)
        exec(s[2].replace('import torch','').replace("assert torch.cuda.is_available()", "assert True").replace('range(torch.cuda.device_count())','range(0)'))
        print(len(json.loads(Path('benchmark.json').read_text(encoding='utf8'))),[(f.name,len(f.read_bytes().splitlines())) for f in Path('train_data').glob('*')])
    finally: os.chdir(here)


