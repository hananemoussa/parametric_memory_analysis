from pathlib import Path
import pytest
from memory_study.evaluation.gsm8k_audit import OfficialGSM8KScorers


@pytest.fixture(scope='module')
def scorer():
    return OfficialGSM8KScorers(Path(__file__).resolve().parents[1])


@pytest.mark.parametrize('response,strict,flexible', [
    ('#### 1,200', True, True),
    ('The answer is $1,200.', False, True),
    ('The answer is 1300.', False, False),
    ('', False, False),
    ('I do not know.', False, False),
    ('1200 was an intermediate result; the answer is 3.', False, False),
    ('#### 1200\nThere were 3 groups.', True, False),
])
def test_official_strict_and_flexible(scorer, response, strict, flexible):
    result = scorer.score(response, 'Working\n#### 1200')
    assert result['original_strict'] == strict
    assert result['strict_match'] == strict
    assert result['flexible_extract'] == flexible


def test_resource_failure_stays_zero(scorer):
    result = scorer.score('#### 1200', '#### 1200', 'writer_error')
    assert not result['original_strict'] and not result['flexible_extract']


def test_invalid_reference_rejected(scorer):
    with pytest.raises(AssertionError):
        scorer.score('', 'Reference missing its number')
