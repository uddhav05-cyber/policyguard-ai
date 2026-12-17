import pytest
from evaluations.benchmark import metrics, evaluate, lexical

def test_metrics():
    assert metrics(['wrong','a','a','b'], ['a','b'], 3) == {'recall':1.0,'precision':2/3,'mrr':0.5}

def test_no_hits():
    assert metrics([], ['a'], 5) == {'recall':0,'precision':0,'mrr':0}

def test_invalid():
    with pytest.raises(ValueError):
        metrics([], [], 5)
    with pytest.raises(ValueError):
        metrics([], ['a'], 0)

def test_lexical():
    assert lexical('password', [{'id':'a','text':'password policy'},{'id':'b','text':'backup'}]) == ['a']

def test_evaluate():
    data = {'documents':[{'id':'a','text':'password'}], 'questions':[{'question':'password','relevant':['a']},{'question':'cafeteria','relevant':[]}]}
    report = evaluate(data)
    assert report['macro']['recall'] == 1
    assert report['empty_retrieval_rate'] == 1
    assert report['mean_retrieval_ms'] >= 0
