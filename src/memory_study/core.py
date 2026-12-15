"""Source-only writer boundary and content-addressed provenance."""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol
import hashlib, json, os

STATUSES = {'ok','oom','timeout','invalid_output','writer_error','unsupported','not_applicable'}
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def file_hash(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''): h.update(block)
    return h.hexdigest()
def write_json(path,value,immutable=False):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    text=json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    if immutable:
        try:
            with path.open('x') as f:f.write(text)
        except FileExistsError:
            if path.read_text()!=text:raise ValueError(f'Immutable artifact conflict: {path}')
    else:
        temp=path.with_name(path.name+f'.{os.getpid()}.tmp');temp.write_text(text);temp.replace(path)
def append_jsonl(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Serialize each job to its own output file. One complete JSON line per write.
    with path.open('a') as f:f.write(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')

@dataclass(frozen=True)
class SourceEpisode:
    source_id: str
    family_id: str
    split: str
    title: str
    text: str
    @property
    def source_hash(self):return hashlib.sha256(self.text.encode()).hexdigest()

@dataclass(frozen=True)
class WriteRecipe:
    method: str
    reader_revision: str
    writer_revision: str
    code_revision: str
    settings_json: str
    compatibility_patch_hash: str
    seed: int=42
    def __post_init__(self):json.loads(self.settings_json)

@dataclass(frozen=True)
class ReadRequest:
    question_id: str
    question: str
    title: str
    evidence: str=''
    options: tuple[str,...]=()
    max_new_tokens: int=64

@dataclass(frozen=True)
class MemoryHandle:
    cache_key: str
    source_id: str
    source_hash: str
    recipe_hash: str
    artifact_path: str
    artifact_hash: str
    def verify(self):
        if file_hash(self.artifact_path)!=self.artifact_hash:raise ValueError('Sealed memory changed')

@dataclass(frozen=True)
class Prediction:
    raw_output: str
    prompt: str
    prompt_token_ids: tuple[int,...]
    generated_token_ids: tuple[int,...]
    status: str='ok'

@dataclass(frozen=True)
class CandidateScores:
    candidates: tuple[str,...]
    log_likelihoods: tuple[float,...]
    token_counts: tuple[int,...]

@dataclass(frozen=True)
class EffectiveUpdate:
    manifest_path: str
    artifact_hash: str

class MemorySystem(Protocol):
    def write(self,source:SourceEpisode,recipe:WriteRecipe)->MemoryHandle:...
    def read(self,memory:MemoryHandle,request:ReadRequest)->Prediction:...
    def score_answers(self,memory:MemoryHandle,request:ReadRequest,candidates:list[str])->CandidateScores:...
    def export_effective_update(self,memory:MemoryHandle)->EffectiveUpdate:...
    def restore_source_free_state(self)->None:...

def writer_request(source,recipe):
    if type(source) is not SourceEpisode or type(recipe) is not WriteRecipe:
        raise TypeError('Writers accept only SourceEpisode and WriteRecipe')
    return {'schema_version':1,'source':asdict(source),'recipe':asdict(recipe)}
def memory_key(source,recipe):return digest(writer_request(source,recipe))
def prediction_key(memory_hash,request,condition,reader_config,evidence_ids=()):
    return digest({'memory':memory_hash,'request':asdict(request),'condition':condition,'reader':reader_config,'evidence_ids':evidence_ids})
def common_prompt(request):
    prefix=f'Evidence:\n{request.evidence}\n\n' if request.evidence else ''
    options='\n'+'\n'.join(f'{chr(65+i)}. {x}' for i,x in enumerate(request.options)) if request.options else ''
    return prefix+f'Please answer the question based on "{request.title}".\nQuestion: {request.question}{options}\nAnswer:'
def fold_system(messages):
    """Preserve literal system text in first user message for Mistral-v0.2."""
    messages=[dict(m) for m in messages]
    if messages and messages[0]['role']=='system':
        system=messages.pop(0)['content']
        if not messages or messages[0]['role']!='user':raise ValueError('System must precede user')
        messages[0]['content']=system+'\n\n'+messages[0]['content']
    if any(m['role']=='system' for m in messages):raise ValueError('Unexpected system message')
    return messages
