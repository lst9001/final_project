import json
from pathlib import Path
import ast

def test_quick_start_structure():
    n=json.loads(Path('Stock_Watch_Quick_Start.ipynb').read_text(encoding='utf8'))
    cells=[c for c in n['cells'] if c['cell_type']=='code']
    assert len(cells)==8
    for c in cells:
        assert c['metadata']['cellView']=='form'
        assert c['outputs']==[] and c['execution_count'] is None
        ast.parse(''.join(c['source']))
    source='\n'.join(''.join(c['source']) for c in cells)
    assert '0e8df7089e911fb24d5f4b86e9737b191b06e0da' in source
    assert 'app.launch(share=True)' in source
    assert 'RUN_FULL_TESTS = False' in source
    assert 'ENABLE_BOT = False' in source
    assert 'PREVIEW = False' in source
    assert 'ENABLE_OCR = False' in source
    assert 'userdata.get(name)' in source
    assert 'Path("agent.py").write_text' not in source
