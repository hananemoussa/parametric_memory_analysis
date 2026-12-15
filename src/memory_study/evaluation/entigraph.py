"""Local orchestration around the pinned EntiGraph formatter/parser/vote."""
from tasks.quality import QuALITYQuestion
from utils.prompt_utils import QUALITY_FEW_SHOT_COT_PROMPT


def question_for(row, rotation=0):
    order=list(range(4));order=order[rotation:]+order[:rotation]
    gold=chr(65+order.index(ord(row['gold'])-65))
    return QuALITYQuestion(row['question'],[row['options'][i] for i in order],gold,row['hard'],attempts=[])


def prompt_for(row, rotation=0):
    return QUALITY_FEW_SHOT_COT_PROMPT+question_for(row,rotation).prompt(row['metadata_context'],True,'\n')


def native_score(row, outputs, n_samples, rotation=0):
    question=question_for(row,rotation)
    question.attempts=[question.llama_parse_answer(output) for output in outputs]
    question.majority_vote(n_samples)
    attempt=question.attempts[0]
    index=attempt.get('answer_index')
    valid=index in [0,1,2,3]
    return {'predicted_index':index,'gold':question.answer,'valid':valid,
            'correct':bool(valid and question.iscorrect()),'accepted_native_attempts':len(outputs)}


class RecordingModel:
    """Preserve every completion; native llama_forward discards unfinished outputs."""
    def __init__(self, model):
        self.model=model
        self.outputs=[]
    def generate(self, **kwargs):
        self.outputs=self.model.generate(**kwargs)
        return self.outputs
