"""Execute the authors' pinned minimal implementation without rewriting its algorithm.

The notebook is an official executable reference. Select its function definitions
verbatim via AST to avoid executing demonstration model downloads/training cells.
Inputs must already be aligned effective weight deltas, not LoRA factor matrices.
"""
import ast,copy,json
from collections import OrderedDict
from pathlib import Path
import torch
from memory_study.core import file_hash

def load_reference(root):
 path=Path(root)/'third_party/ties/src/ties_minimal.ipynb';notebook=json.loads(path.read_text());ns={'torch':torch,'copy':copy,'OrderedDict':OrderedDict};found=[]
 for index,cell in enumerate(notebook['cells']):
  if cell['cell_type']!='code':continue
  source=''.join(cell['source'])
  try:tree=ast.parse(source)
  except SyntaxError:continue
  definitions=[node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))]
  if definitions:exec(compile(ast.Module(body=definitions,type_ignores=[]),str(path)+f':cell{index}','exec'),ns);found.extend(n.name for n in definitions)
 if 'ties_merging' not in ns:raise ValueError('Pinned official TIES entry point missing')
 return ns,{'reference_file':str(path),'sha256':file_hash(path),'loaded_functions':found,'algorithm_modified':False}

def merge_effective_updates(root,updates,retained_fraction,strength=1.):
 if not updates or not 0<retained_fraction<=1:raise ValueError('Invalid TIES inputs')
 names=sorted(updates[0]);shapes={name:updates[0][name].shape for name in names}
 if any(sorted(u)!=names or any(u[n].shape!=shapes[n] for n in names) for u in updates):raise ValueError('Unaligned canonical parameter dictionaries')
 native,provenance=load_reference(root)
 vectors=torch.stack([native['state_dict_to_vector'](u) for u in updates])
 if retained_fraction==1.:
  # The minimal notebook calls kthvalue(k=0) at density1. The authors'
  # full merge_methods supports reset_thresh='none'; execute that same
  # no-pruning branch using the unchanged official sign/merge functions.
  merged=native['disjoint_merge'](vectors,'dis-mean',native['resolve_sign'](vectors))*strength
  provenance['density_one_compatibility']='official no-pruning branch; avoids notebook kthvalue(k=0) boundary error'
 else:merged=native['ties_merging'](vectors,reset_thresh=retained_fraction,merge_func='dis-mean')*strength
 result=native['vector_to_state_dict'](merged,updates[0])
 provenance.update(parameter_names=names,global_vector_elements=vectors.shape[1],retained_fraction=retained_fraction,strength=strength,merge_func='dis-mean',global_trimming=True,scope='Caller must supply the complete declared reader-delta dictionary including untouched zero entries; no per-layer TIES approximation.')
 return result,provenance

def merge_canonical_rows(root,vectors,retained_fraction,chunk_elements=1_000_000):
 """Memory-bounded orchestration of unchanged authors' functions.

 Row trimming remains global across the entire canonical parameter vector.
 Sign election is called once on the complete matrix, including zero entries.
 Only disjoint aggregation is sliced; its operations are coordinate-wise.
 The input can be a disk-backed tensor and is deliberately replaced by its
 trimmed values. Callers must supply a fresh construction workspace.
 """
 if vectors.ndim!=2 or not 0<retained_fraction<=1:raise ValueError('Invalid canonical matrix')
 native,provenance=load_reference(root)
 retained_mask_fractions=[]
 if retained_fraction!=1.:
  for row in range(vectors.shape[0]):
   trimmed,fraction= native['topk_values_mask'](vectors[row:row+1],K=retained_fraction,return_mask=False)
   retained_mask_fractions.append(float(fraction.item()))
   vectors[row].copy_(trimmed[0]);del trimmed
 else:retained_mask_fractions=[1.]*vectors.shape[0]
 signs=native['resolve_sign'](vectors)
 def pieces():
  for start in range(0,vectors.shape[1],chunk_elements):
   end=min(vectors.shape[1],start+chunk_elements)
   yield start,native['disjoint_merge'](vectors[:,start:end],'dis-mean',signs[start:end])
 provenance.update(actual_retained_mask_fractions=retained_mask_fractions,trim_tie_convention='inclusive magnitude threshold; mask retention can exceed requested density and can include unchanged zeros',global_trimming=True,global_sign_election=True,canonical_vector_elements=vectors.shape[1],retained_fraction=retained_fraction,algorithm_modified=False,orchestration='Official global row trimming, one official global sign election, coordinate-wise official disjoint aggregation in slices',mutates_construction_workspace=True)
 return pieces(),provenance
