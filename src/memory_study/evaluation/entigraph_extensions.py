"""Declared Panel B read-only extensions; official QuALITY format and scorers."""
from memory_study.evaluation.entigraph import question_for
from utils.prompt_utils import QUALITY_FEW_SHOT_COT_PROMPT

def evidence_prompt(row, evidence):
    # Keep the original question intact; evidence is an explicit separate field.
    return QUALITY_FEW_SHOT_COT_PROMPT+'Evidence:\n'+evidence+'\n\n'+question_for(row).prompt(row['metadata_context'],True,'\n')

def retrieval_query(row):
    return row['question']  # Never options, correct answer or source routing.

def preservation_prompt(row):
    # Both checkpoints are base models. No invented instruction/chat template.
    return row['question']

def candidate_continuations(tokenizer, prompt, labels):
    ids=tokenizer.encode(prompt,add_special_tokens=True)
    result=[]
    for label in labels:
        full=tokenizer.encode(prompt+' '+label,add_special_tokens=True)
        if full[:len(ids)]!=ids or len(full)==len(ids):
            raise ValueError('Candidate tokenization changes prompt prefix')
        result.append({'label':label,'token_ids':full[len(ids):]})
    return ids,result
