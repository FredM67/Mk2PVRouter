import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

from check_typography import check_file, rst_files  # noqa: E402

NB = ' '


def findings(tmp_path, text, fix=False):
    page = tmp_path / 'page.rst'
    page.write_text(text, encoding='utf-8')
    return [f.rule for f in check_file(page, fix)], page.read_text(encoding='utf-8')


def test_content_is_clean():
    """Every page under content/ follows the French typography rules.
    To fix: python scripts/check_typography.py --fix"""
    found = [str(f) for path in rst_files([str(ROOT / 'content')]) for f in check_file(path)]
    assert not found, '\n'.join(found)


@pytest.mark.parametrize('text, rule', [
    ("L'ADC", 'apostrophe'),
    ('le mode "IoT"', 'quotes'),
    ('Calibre : 2 A', 'nbsp-punct'),
    ('Calibre: 2 A', 'nbsp-punct'),
    ('Soudé ?', 'nbsp-punct'),
    (f'« IRQ{NB}»', 'nbsp-guill'),
    ('à 50 Hz', 'nbsp-unit'),
    ('fusible 16A', 'nbsp-unit'),
    ('100 %', 'nbsp-unit'),
    (f'3.5{NB}A', 'decimal'),
])
def test_rule_found(tmp_path, text, rule):
    assert rule in findings(tmp_path, text + '\n')[0]


@pytest.mark.parametrize('text', [
    f'L’ADC à 50{NB}Hz{NB}: «{NB}IRQ{NB}» ; voir',
    'La broche +5V et le rail +3.3V',           # silkscreen labels
    'Le SMBJ7.0A, une vis M3, un ESP32-C3',      # references
    'Voir https://example.com:8080/a?b=c',
    f'Le ``config.h``{NB}: ``x = "a";``',
    'Voir :ref:`label <cible>` et :term:`CT`',
    'Il est 12:30, ratio 1:1',
    'Un exemple ::',
])
def test_not_found(tmp_path, text):
    rules = findings(tmp_path, text.replace(' ;', f'{NB};') + '\n')[0]
    assert rules == []


def test_skipped_blocks(tmp_path):
    text = '\n'.join([
        'Titre : avec deux-points',
        '========================',
        '',
        '.. code-block:: cpp',
        '',
        '   x = "a" ? 1 : 2;',
        '',
        'Exemple::',
        '',
        '   texte "brut" : 5V',
        '',
        '.. list-table::',
        '',
        '   * - 16 A',
        '',
        '.. typo: ignore',
        'Ligne : laissée telle quelle',
        '',
    ])
    assert findings(tmp_path, text)[0] == []


def test_admonition_title_is_checked(tmp_path):
    assert findings(tmp_path, '.. admonition:: Point de contrôle : fin\n')[0] == ['nbsp-punct']


def test_fix(tmp_path):
    rules, text = findings(tmp_path, "L'ADC : « IRQ » à 50 Hz, 16A ? \"x\"\n", fix=True)
    assert rules == ['quotes', 'quotes']
    assert text == f'L’ADC{NB}: «{NB}IRQ{NB}» à 50{NB}Hz, 16{NB}A{NB}? "x"\n'


def test_fix_keeps_crlf(tmp_path):
    page = tmp_path / 'page.rst'
    page.write_bytes('Calibre : 2 A\r\nfin\r\n'.encode('utf-8'))
    check_file(page, fix=True)
    assert page.read_bytes() == f'Calibre{NB}: 2{NB}A\r\nfin\r\n'.encode('utf-8')
