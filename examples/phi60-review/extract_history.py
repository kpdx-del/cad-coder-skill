"""Extract only the historical phi60 dimension, never student/title-block data.
Run with --source pointing at the read-only historical correction directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import ezdxf
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from drawing_checks import audit_drawing


def extract(source, output):
    evidence = []
    for prefix, name in [('05_', 'before'), ('09_', 'after')]:
        original = next(source.glob(prefix + '*.dxf'))
        doc = ezdxf.readfile(original)
        msp = doc.modelspace()
        dim = msp.query('DIMENSION')[0]
        assert dim.dxf.handle == '9B'
        assert abs((dim.dxf.defpoint3-dim.dxf.defpoint2).magnitude-60) < 1e-8
        for entity in list(msp):
            if entity is not dim:
                msp.delete_entity(entity)
        # Deleting dimensions from model space leaves their rendered views in BLOCKS.
        for block in list(doc.blocks):
            if block.name.startswith('*D') and block.name != dim.dxf.geometry:
                doc.blocks.delete_block(block.name, safe=False)
        # Preserve native dimension, its render block and style overrides unchanged.
        doc.saveas(output / (name + '.dxf'))
        reloaded = ezdxf.readfile(output / (name + '.dxf'))
        report = audit_drawing(reloaded.modelspace(), required_arrows={'9B': (1, 2)})
        evidence.append(dict(version=name, source=original.name,
                             sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
                             handle='9B', required_arrows=[1, 2], report=report))
    (output / 'evidence.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    extract(args.source, Path(__file__).parent)
