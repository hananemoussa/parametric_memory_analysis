from memory_study.evaluation.recognition import selected_option

def test_recognition_selects_unambiguous_options_and_rejects_contradictions():
 options=['amber-123456','birch-654321','coral-123123','delta-345678','elm-000001','flint-578641','grove-000002','harbor-000003']
 for output in ['F','F. flint-578641','F)','Answer: F','flint-578641']:assert selected_option(output,options)==5
 for output in ['F. amber-123456','A or F','F is possibly correct','F. flint-578641\nA. amber-123456']:assert selected_option(output,options) is None

def test_official_bm25_matches_pinned_library():
 from pathlib import Path
 import importlib.util
 from memory_study.retrieval.bm25 import Chunk,lexical
 from memory_study.retrieval.official_bm25 import OfficialBM25
 root=Path(__file__).resolve().parents[1];chunks=[Chunk('0',0,2,'rare cobalt'),Chunk('1',2,4,'common text'),Chunk('2',4,6,'common amber')]
 wrapper=OfficialBM25(chunks,root);scores=wrapper.index.get_scores(lexical('cobalt'))
 assert wrapper.search('cobalt')==[chunks[i] for i in sorted(range(3),key=lambda i:(-scores[i],chunks[i].chunk_id))]
 assert wrapper.search('absent')==chunks
