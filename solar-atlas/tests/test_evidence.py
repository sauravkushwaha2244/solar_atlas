import json
from collections import Counter
from pathlib import Path

import pytest

from augment import generate
from compare_pvgis import CACHE, SITES
from evaluation.review_private import interval
from server import supported

ROOT = Path(__file__).resolve().parents[1]


def test_supplement_is_training_only():
    rows = list(generate())
    stored = (ROOT/'train_data'/'supplement.jsonl').read_text(encoding='utf8').splitlines()
    assert rows == [json.loads(line) for line in stored]
    assert Counter(r['pattern'] for r in rows) == {i:20 for i in range(1,12)}
    assert Counter(r['kind'] for r in rows) == {'answer':140, 'refusal':80}
    public = {json.loads(line)['question'] for line in
              (ROOT/'evaluation'/'novel.jsonl').read_text(encoding='utf8').splitlines()}
    for row in rows:
        request = json.loads(row['messages'][1]['content'])
        assert request['question'] not in public
        target = row['messages'][2]['content']
        assert supported(target, [('', '', p) for p in request['evidence']])
        if row['kind'] == 'answer':
            assert '[1] [2]' in target
        else:
            assert 'not available' in target


def test_wilson():
    assert interval(39,50) == pytest.approx((.6476,.8725),abs=.001)


@pytest.mark.parametrize('site,lat,lon',SITES)
def test_reference_inputs(site,lat,lon):
    data = json.loads((CACHE/f'{site}.json').read_text(encoding='utf8'))
    params = data['inputs']
    assert params['location']['latitude'] == pytest.approx(lat)
    assert params['location']['longitude'] == pytest.approx(lon)
    assert params['pv_module']['peak_power'] == 1
    assert params['pv_module']['system_loss'] == 14
    assert not params['meteo_data']['use_horizon']
    assert params['meteo_data']['radiation_db'] == 'PVGIS-ERA5'
    assert (params['meteo_data']['year_min'],params['meteo_data']['year_max']) == (2005,2023)
    assert params['mounting_system']['fixed']['azimuth']['value'] == 0
    assert data['outputs']['totals']['fixed']['E_y'] > 0
