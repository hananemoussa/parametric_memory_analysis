"""Tokenizer-only compatibility port; not a replacement for LIFT training."""
from memory_study.core import fold_system
class MistralSystemFoldTokenizer:
    """Wrap native tokenizer calls without dropping LIFT's assistant system text."""
    def __init__(self,tokenizer):self.tokenizer=tokenizer
    def __getattr__(self,name):return getattr(self.tokenizer,name)
    def __call__(self,*args,**kwargs):return self.tokenizer(*args,**kwargs)
    def apply_chat_template(self,messages,*args,**kwargs):
        return self.tokenizer.apply_chat_template(fold_system(messages),*args,**kwargs)

def verify_assistant_mask(tokenizer,question='What is the value?',answer='amber-123456'):
    """Execute the official _construct_input boundary rule on actual token IDs."""
    from memory_study.core import digest
    wrapped=MistralSystemFoldTokenizer(tokenizer)
    messages=[{'role':'system','content':'You are a helpful assistant.'},{'role':'user','content':question},{'role':'assistant','content':answer}]
    ids=wrapped.apply_chat_template(messages)
    prefix=wrapped.apply_chat_template(messages[:-1],add_generation_prompt=True,enable_thinking=False)
    if ids[:len(prefix)]!=prefix:raise ValueError('Native prefix is not a token prefix: assistant masking requires an explicit port')
    labels=[-100]*len(prefix)+ids[len(prefix):]
    if not any(x!=-100 for x in labels):raise ValueError('All labels masked')
    decoded=tokenizer.decode(ids[len(prefix):],skip_special_tokens=True)
    if decoded.strip()!=answer:raise ValueError('Assistant span mismatch')
    return {'status':'ok','input_ids':ids,'prefix_token_ids':prefix,'labels':labels,'assistant_text':decoded,'template_hash':digest(tokenizer.chat_template),'scope':'actual tokenizer compatibility only; official trainer/callback/distributed batch parity pending'}
