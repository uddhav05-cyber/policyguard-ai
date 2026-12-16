import pytest
from app.grounded import answer, rerank

E = [{'id': 1, 'title': 'Policy', 'page': 2, 'content': 'Passwords require 14 characters.'}, {'id': 2, 'title': 'Other', 'page': 1, 'content': 'Office hours are nine to five.'}]

def score(pairs): return [2, 1][:len(pairs)]

def test_rank(): assert rerank('hours', E, lambda p: [0, 1])[0]['id'] == 2

def test_grounded():
    result = answer('passwords', E, lambda q,e: {'quotes':[{'id':1,'quote':'Passwords require 14 characters.'}]}, score)
    assert result['status'] == 'evidence_found' and result['citations'][0]['page'] == 2

@pytest.mark.parametrize('output', [{'quotes':[{'id':99,'quote':'fake'}]}, {'quotes':[{'id':1,'quote':'Passwords require 8 characters.'}]}, {'quotes':[]}, {'quotes':[{'id':True,'quote':'Passwords'}]}, 'bad'])
def test_abstain(output):
    assert answer('passwords', E, lambda q,e: output, score)['status'] == 'insufficient_evidence'

def test_no_evidence():
    assert answer('x', [], lambda *args: pytest.fail('unexpected provider'))['answer'] is None

def test_invalid_scores():
    with pytest.raises(ValueError): rerank('x', E, lambda p: [float('nan'), 1])
