"""Load only the immutable downloaded artifacts verified during preparation."""
import json
from pathlib import Path
from memory_study.core import file_hash

def load_plain(root,verify=True):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    prep=json.loads((Path(root)/'reports/artifact_preparation.json').read_text())
    if verify:
        for entry in prep['files']:
            if entry['role'] in ('reader','ga') and file_hash(entry['path'])!=entry['sha256']:
                raise ValueError('Downloaded artifact hash mismatch: '+entry['file'])
    path=prep['models']['reader']['local_path']
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True);tok.pad_token_id=tok.eos_token_id
    base=AutoModelForCausalLM.from_pretrained(path,torch_dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).cuda().eval()
    base.requires_grad_(False)
    return base,tok,prep

def attach_ga(base,prep):
    from fastlora.config import FastLoraConfig
    from fastlora.model import FastLoraModelForCausalLM,FastLoraModel,get_peft_model_state_dict,set_peft_model_state_dict
    import peft.peft_model as pm
    import peft.mapping as mapping
    from peft.config import PeftConfig
    pm.PEFT_TYPE_TO_MODEL_MAPPING.update({'FASTLORA':FastLoraModel});mapping.PEFT_TYPE_TO_CONFIG_MAPPING.update({'FASTLORA':FastLoraConfig})
    pm.get_peft_model_state_dict=get_peft_model_state_dict;pm.set_peft_model_state_dict=set_peft_model_state_dict
    path=prep['models']['ga']['local_path'];pc=PeftConfig.from_pretrained(path,local_files_only=True)
    model=FastLoraModelForCausalLM.from_pretrained(base,path,adapter_name='default',is_trainable=False,config=pc,local_files_only=True).cuda().eval()
    model.requires_grad_(False);return model

def zero_ga_weights(model):
    import torch
    result={}
    for name in model.base_model.targeted_module_names:
        m=model.base_model.model.get_submodule(name)
        result[name]={'lora_a':torch.zeros(1,1,m.in_features,device=model.device,dtype=torch.bfloat16),'lora_b':torch.zeros(1,m.out_features,1,device=model.device,dtype=torch.bfloat16)}
    return result
