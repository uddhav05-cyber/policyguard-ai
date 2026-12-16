import pytest
from app.rag import chunks, fuse, pdf_pages, vector_literal


def test_chunks():
    assert list(chunks(['abcdefghij','xy'],5,2)) == [(1,0,'abcde'),(1,3,'defgh'),(1,6,'ghij'),(2,0,'xy')]


def test_invalid_overlap():
    with pytest.raises(ValueError):
        list(chunks(['x'],5,5))


def test_fusion():
    assert [x['id'] for x in fuse([[{'id':1},{'id':2}],[{'id':2},{'id':3}]])] == [2,1,3]


def test_duplicate_rank():
    assert fuse([[{'id':1},{'id':1}]])[0]['rrf_score'] == 1/61


def test_vector():
    assert vector_literal([0.0]*384).count(',') == 383
    with pytest.raises(ValueError):
        vector_literal([float('nan')]*384)


def test_pdf():
    fitz = pytest.importorskip('fitz')
    with fitz.open() as doc:
        doc.new_page().insert_text((50,50),'Password policy')
        assert 'Password policy' in pdf_pages(doc.tobytes())[0]


def test_pdf_empty():
    fitz = pytest.importorskip('fitz')
    with fitz.open() as doc:
        doc.new_page()
        with pytest.raises(ValueError):
            pdf_pages(doc.tobytes())
