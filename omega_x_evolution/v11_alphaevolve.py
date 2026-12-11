"""Official minimal AlphaEvolve in SIL, with a common bounded AST evaluator.

External LLM and Docker are replaced by deterministic contract adapters. No
candidate Python execution, self-modification, promotion or release authority.
"""
from __future__ import annotations

import argparse
import ast
import asyncio
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import types

from .discovery import Dataset, Observation
from .engine import Expression
from .v11_native_benchmark import RADICES, expression, build_dataset

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT/'third_party/alphaevolve/upstream/src'
COMMIT = 'c42694909d50f92cb01c2d50916f022b1c7e74d1'
PINS = {'alpha_evolve.py':'d13aa82068f0a3918d81d3b67625a84d48b74bd4',
        'components/configuration.py':'64c48184baa3118a3049e7d0929cd578b5cb1a18',
        'components/evolution_database.py':'228332864e798300be0607916376f9f893c7d4be',
        'components/exceptions.py':'06e5db765aad2807de462b46c4138b3d1edcdd82',
        'components/parsing_utils.py':'ebf0a65bdc424bda672eef82d351ea79dfac84a6',
        'components/prompting.py':'7b169c49e26372261c4ddfd8f673dae46624ce71',
        'components/logging.py':'975b2a21b86a2ec853f6f1a66b2c05ee743a1efc'}
METHODS = ('omega','alpha-greedy','alpha-islands')
TASKS = ('iris','diabetes')
SEEDS = (5101,5102,5103)
PREFIX = '# EVOLVE-BLOCK-START\ng = '
SUFFIX = '\n# EVOLVE-BLOCK-END\n'


def _wire(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def _sha(x):
    return hashlib.sha256(_wire(x)).hexdigest()


def _int(x, lo, hi):
    return type(x) is int and lo<=x<=hi


def verify_sources(root):
    actual = {}
    for name,pin in PINS.items():
        p=Path(root)/name
        if p.is_symlink() or not p.is_file():
            raise ValueError('missing or unsafe upstream source')
        raw=p.read_bytes()
        digest=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        if digest!=pin:
            raise ValueError(f'upstream source mismatch: {name}')
        actual[name]=digest
    return actual


def _program(genome):
    expression(genome)  # validate bounded tuple before serialization
    return PREFIX+repr(genome)+SUFFIX


def _genome(code):
    if type(code) is not str or len(code)>256 or not code.startswith(PREFIX) or not code.endswith(SUFFIX):
        raise ValueError('invalid program envelope')
    value=ast.literal_eval(code[len(PREFIX):-len(SUFFIX)])
    if _program(value)!=code:
        raise ValueError('noncanonical program')
    return value


def _mutate(rng,parent,index):
    if parent is None or index%3==0:
        return tuple(rng.randrange(n) for n in RADICES)
    child=list(parent)
    j=rng.randrange(len(child))
    child[j]=(child[j]+rng.randrange(1,RADICES[j]))%RADICES[j]
    return tuple(child)


class Evaluator:
    def __init__(self,rows):
        self.rows=rows
        self.trace=[]
        self.calls=0

    def score(self,genome):
        source=expression(genome)
        expr=Expression(source)
        if expr.count!=7 or expr.operations!=3:
            raise RuntimeError('unequal interpreter work')
        errors=[]
        for p in self.rows:
            errors.append((expr.evaluate(float(p.x),float(p.y))-p.z)**2)
            self.calls+=1
        loss=math.sqrt(math.fsum(errors)/len(errors))
        self.trace.append({'genome':list(genome),'rmse':loss})
        return loss

    def run(self,code,parent_output=None):
        del parent_output
        genome=_genome(code)
        return {'quality':-self.score(genome)}, None

    async def run_async(self,code,parent_output=None):
        return self.run(code,parent_output)


def _result(e,genome,attempts,errors,mode,proposals):
    return {'genome':list(genome),'expression':expression(genome),
            'training_rmse':min(x['rmse'] for x in e.trace),
            'attempts':attempts,'evaluations':len(e.trace),'train_calls':e.calls,
            'train_nodes':7*e.calls,'errors':errors,'mode':mode,
            'trace_sha256':_sha(e.trace),'proposal_sha256':_sha(proposals)}


def _omega(rows,seed,budget):
    e,rng,selector=Evaluator(rows),random.Random(seed),random.Random(seed^0xA1)
    proposals=[]
    for i in range(budget):
        elite=sorted(e.trace,key=lambda r:r['rmse'])[:12]
        parent=tuple(selector.choice(elite)['genome']) if elite else None
        child=_mutate(rng,parent,i)
        proposals.append([parent,child])
        e.score(child)
    winner=min(e.trace,key=lambda r:r['rmse'])
    return _result(e,tuple(winner['genome']),budget-1,{},'NATIVE-ADAPTER',proposals)


def _worker(rows,seed,method,budget,fault_at):
    verify_sources(UPSTREAM)
    e,rng=Evaluator(rows),random.Random(seed)
    initial=_mutate(rng,None,0)
    proposals=[]
    # Only external providers are replaced. Imports and the registry-driven
    # async_run, prompt sampler, diff parser, databases and logger are upstream.
    sys.path.insert(0,str(UPSTREAM))
    from components import exceptions

    class LocalMutator:
        async def generate_async(self,prompt):
            index=len(proposals)+1
            if not 1<=index<budget:
                raise RuntimeError('provider budget exceeded')
            # Read the actual root rendered by TemplatePromptSampler.
            current=prompt.split('# Current program\n',1)[1].split('# *SEARCH/REPLACE block* Rules:',1)[0]
            matches=re.findall(r'^g = (\([^\n]*\))$',current,re.MULTILINE)
            if len(matches)!=1:
                raise RuntimeError('invalid upstream prompt contract')
            parent=_genome(PREFIX+matches[0]+SUFFIX)
            if index==fault_at:
                proposals.append([list(parent),None])
                raise exceptions.LLMInferenceError('injected provider outage')
            child=_mutate(rng,parent,index)
            proposals.append([list(parent),list(child)])
            return f'```python\n<<<<<<< SEARCH\ng = {parent!r}\n=======\ng = {child!r}\n>>>>>>> REPLACE\n```'

    def shim(name,attrs):
        module=types.ModuleType(name)
        module.__dict__.update(attrs)
        sys.modules[name]=module

    shim('components.llm_client',{'BaseLLMClient':LocalMutator,'GenAILLMClient':LocalMutator})
    shim('components.evaluator_client',{'BaseEvaluator':Evaluator,'DockerEvaluator':Evaluator})
    import alpha_evolve
    import numpy as np
    from components import configuration as c, logging as upstream_logging
    random.seed(seed^0xA1)
    np.random.seed(seed^0xA1)
    logger=upstream_logging.BaseLogger()
    alpha_evolve._EVALUATORS[c.EvaluatorType.DOCKER]=lambda:e
    alpha_evolve._LOGGERS[c.LoggerType.LOCAL]=lambda:logger
    database=c.DatabaseType.GREEDY if method==METHODS[1] else c.DatabaseType.GREEDY_AND_ISLANDS
    config=c.Configuration(name='v11-sil',problem_spec=c.ProblemSpec(initial_program=_program(initial),
        problem_description='Fit a bounded arithmetic expression.',main_metric_name='quality'),
        budget=c.Budget(num_llm_calls=budget-1,num_coroutines=1),
        modules=c.Modules(database=database,prompt_sampler=c.PromptSamplerType.TEMPLATE,
            llm=c.LLMType.GEN_AI,evaluator=c.EvaluatorType.DOCKER,logger=c.LoggerType.LOCAL))
    winner=asyncio.run(alpha_evolve.async_run(config))
    genome=_genome(winner.text)
    failures=int(fault_at is not None)
    if (len(proposals)!=budget-1 or logger.total_steps!=budget-1 or len(e.trace)!=budget-failures
            or logger.error_stats!=({'LLMInferenceError':1} if failures else {})
            or winner.scores['quality']!=-min(r['rmse'] for r in e.trace)):
        raise RuntimeError('upstream budget, error accounting or winner mismatch')
    if [r['genome'] for r in e.trace]!=[list(initial)]+[p[1] for p in proposals if p[1] is not None]:
        raise RuntimeError('upstream diff application mismatch')
    return _result(e,genome,logger.total_steps,logger.error_stats,'DETERMINISTIC-SIMULATION',proposals)


def run(data,seed,method,budget,*,fault_at=None):
    if (type(data) is not Dataset or not _int(seed,0,2**32-1) or method not in METHODS
            or not _int(budget,2,65) or (fault_at is not None and
            (method==METHODS[0] or not _int(fault_at,1,budget-1)))):
        raise ValueError('invalid benchmark request')
    if method==METHODS[0]:
        result=_omega(data.train,seed,budget)
    else:
        verify_sources(UPSTREAM)
        with tempfile.TemporaryDirectory(prefix='omega-alpha-sil-') as tmp:
            env={'PATH':os.defpath,'HOME':os.environ.get('HOME') or str(Path.home()),
                'PYTHONPATH':str(ROOT),'PYTHONHASHSEED':'0','LC_ALL':'C.UTF-8'}
            req={'rows':[asdict(p) for p in data.train],'seed':seed,'method':method,'budget':budget,'fault_at':fault_at}
            child=subprocess.run([sys.executable,'-m','omega_x_evolution.v11_alphaevolve','--worker'],
                cwd=tmp,env=env,input=_wire(req),capture_output=True,check=True,timeout=30)
            result=json.loads(child.stdout)
    expected=budget-int(fault_at is not None)
    if result['evaluations']!=expected or result['train_calls']!=expected*len(data.train):
        raise RuntimeError('evaluator budget mismatch')
    held=Evaluator(data.holdout)
    loss=held.score(tuple(result['genome']))
    return {**result,'seed':seed,'method':method,'dataset_sha256':data.digest(),
            'holdout_rmse':loss,'holdout_calls':held.calls,'release_authorized':False}


def campaign(*,tasks=TASKS,seeds=SEEDS,budget=49):
    if (type(tasks) is not tuple or not tasks or any(t not in TASKS for t in tasks)
            or len(set(tasks))!=len(tasks) or type(seeds) is not tuple or not 1<=len(seeds)<=8
            or any(not _int(s,0,2**32-1) for s in seeds) or len(set(seeds))!=len(seeds)
            or not _int(budget,2,65)):
        raise ValueError('invalid campaign')
    data=[(t,*build_dataset(t)) for t in tasks]
    pairs=[]
    for task,work,meta in data:
        for seed in seeds:
            order=METHODS if len(pairs)%2==0 else METHODS[::-1]
            results,timings={},[]
            for method in order+order[::-1]:
                start=perf_counter_ns()
                r=run(work,seed,method,budget)
                timings.append({'method':method,'wall_ns':perf_counter_ns()-start})
                if method in results and results[method]!=r:
                    raise RuntimeError('deterministic replay diverged')
                results[method]=r
            if len({r['train_nodes'] for r in results.values()})!=1 or work.digest()!=meta['dataset_sha256']:
                raise RuntimeError('common budget or frozen dataset mismatch')
            pairs.append({'task':task,'seed':seed,'results':results,'timings':timings})
    manifest=[m for _,_,m in data]
    return {'schema':'omega-v11-alphaevolve-sil-v1','upstream_commit':COMMIT,'upstream_blobs':PINS,
            'manifest':manifest,'manifest_sha256':_sha(manifest),'budget':budget,'pairs':pairs,
            'external_systems_compared':[],'official_minimal_loop_executed':True,'release_authorized':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--budget',type=int,default=49)
    a=parser.parse_args()
    if a.worker:
        raw=sys.stdin.buffer.read((1<<20)+1)
        if len(raw)>1<<20:
            parser.error('worker request exceeds limit')
        req=json.loads(raw)
        if (type(req) is not dict or set(req)!={'rows','seed','method','budget','fault_at'}
                or type(req['rows']) is not list or not 1<=len(req['rows'])<=512
                or not _int(req['seed'],0,2**32-1) or req['method'] not in METHODS[1:]
                or not _int(req['budget'],2,65) or (req['fault_at'] is not None and
                not _int(req['fault_at'],1,req['budget']-1))):
            parser.error('invalid worker request')
        rows=tuple(Observation(**r) for r in req['rows'])
        result=_worker(rows,req['seed'],req['method'],req['budget'],req['fault_at'])
        print(json.dumps(result,allow_nan=False))
    else:
        print(json.dumps(campaign(budget=a.budget),sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
