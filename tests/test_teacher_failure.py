import json
import sys
import types
import pytest
from memory_study.writers.teacher_failure import sample_source, failure_for
from memory_study.writers.lift import LIFTReader


def test_exhausted_source_is_not_retried_and_other_source_can_complete(tmp_path,monkeypatch):
    class ServerError(Exception):pass
    monkeypatch.setitem(sys.modules,'lift.synqa.synqa_server',types.SimpleNamespace(ServerError=ServerError))
    source={'source_id':'a','source_hash':'hash-a','cache_key':'key','directory':str(tmp_path/'teacher')}
    class Server:
        calls=0
        def batch_sampling(self,messages,structure):
            self.calls+=1
            if messages==['bad']:raise ServerError('native retries exhausted')
            return [types.SimpleNamespace(model_dump_json=lambda:'{"qa_list":[]}')]
    server=Server()
    assert sample_source(server,['bad'],object,source,tmp_path) is None
    assert sample_source(server,['bad'],object,source,tmp_path) is None
    assert server.calls==1
    assert failure_for(tmp_path,'a','hash-a')['status']=='writer_error'
    with pytest.raises(AssertionError):failure_for(tmp_path,'a','wrong-hash')
    source2={**source,'source_id':'b','source_hash':'hash-b'}
    assert sample_source(server,['good'],object,source2,tmp_path)==['{"qa_list":[]}']
    assert server.calls==2


def test_infrastructure_exception_is_not_silently_accepted(tmp_path,monkeypatch):
    class ServerError(Exception):pass
    monkeypatch.setitem(sys.modules,'lift.synqa.synqa_server',types.SimpleNamespace(ServerError=ServerError))
    class Server:
        def batch_sampling(self,*args,**kwargs):raise OSError('disk full')
    source={'source_id':'a','source_hash':'hash-a','cache_key':'key','directory':str(tmp_path/'teacher')}
    with pytest.raises(OSError):sample_source(Server(),[],object,source,tmp_path)
    assert failure_for(tmp_path,'a','hash-a') is None


def test_plain_reader_when_all_memories_failed():
    model=object();reader=LIFTReader(model,{})
    reader.restore_source_free_state()
    assert reader.generation_model() is model
