import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import listing, haversine_km, bbox, typology_from_text
from run import similar, keep

CFG = {'center': [38.6446, -9.2356], 'radius_km': 3, 'max_price': 400000, 'typologies': [2, 3, 4]}


def L(**kw):
    base = dict(source='A', source_id='1', url='u', price=300000, typology=2, area=80, lat=38.645, lon=-9.236)
    base.update(kw)
    return listing(**base)


def test_haversine():
    assert abs(haversine_km(38.6446, -9.2356, 38.6716, -9.2356) - 3.0) < 0.05


def test_bbox_contains_radius():
    n, w, s, e = bbox(38.6446, -9.2356, 3)
    assert n > 38.67 and s < 38.618 and w < -9.27 and e > -9.202


def test_typology_text():
    assert typology_from_text('Apartamento T3 remodelado') == 3
    assert typology_from_text('Moradia sem tipologia') is None


def test_keep_filters():
    assert keep(L(), CFG)
    assert not keep(L(price=400001), CFG)
    assert not keep(L(typology=1), CFG)
    assert not keep(L(typology=5), CFG)
    assert not keep(L(lat=38.70), CFG)                      # ~6 km away
    assert keep(L(lat=None, lon=None, approx_location=True), CFG)
    assert not keep(L(lat=None, lon=None), CFG)


def test_same_flat_on_two_sites():
    assert similar(L(source='A'), L(source='B', price=305000, area=82, lat=38.6452, lon=-9.2365))


def test_not_same_flat():
    assert not similar(L(source='A'), L(source='A'))                 # same site: never merge
    assert not similar(L(source='A'), L(source='B', typology=3))
    assert not similar(L(source='A'), L(source='B', price=350000))
    assert not similar(L(source='A'), L(source='B', area=95))
    assert not similar(L(source='A'), L(source='B', lat=38.66))        # ~1.7 km apart


def test_match_without_coordinates_is_strict():
    assert similar(L(source='A'), L(source='B', lat=None, lon=None, price=301000, area=81))
    assert not similar(L(source='A'), L(source='B', lat=None, lon=None, price=310000, area=81))


def test_grouping_does_not_chain():
    import run
    a = L(source='A', source_id='1', price=300000, area=80)
    b = L(source='B', source_id='2', price=313000, area=80)
    c = L(source='C', source_id='3', price=326000, area=80)   # matches b but not a
    for x in (a, b, c):
        x['key'] = x['source'] + ':' + x['source_id']
    groups = run.group([a, b, c], {})
    assert sorted(len(m) for m in groups.values()) == [1, 2]
