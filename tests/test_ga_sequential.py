import pytest
from memory_study.writers.ga_sequential import balanced_layout
@pytest.mark.parametrize('length',[1,59,1023,1024,1025,4096,4097,16385,32001])
def test_native_balanced_chunks_cover_every_token_once(length):
    layout=balanced_layout(length)
    offsets=layout['offsets'];seen=[i for start,end in offsets for i in range(start,end)]
    assert seen==list(range(length))
    assert layout['window_size']<=1024
    assert layout['num_chunks']*layout['window_size']-layout['pad_tokens']==length
    assert 0<=layout['pad_tokens']<layout['num_chunks']
@pytest.mark.parametrize('length,window',[(0,1024),(10,0),(-2,1024)])
def test_empty_or_invalid_layout_is_rejected(length,window):
    with pytest.raises(ValueError):balanced_layout(length,window)
