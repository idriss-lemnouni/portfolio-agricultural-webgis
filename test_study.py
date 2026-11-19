import numpy as np
from study import load

def test_verified_geometry_and_area():
    parcels, projected, clickable, repairs = load()
    assert len(parcels)==len(projected)==len(clickable["features"])==2741
    assert parcels.id.is_unique and (parcels.area_ha > 0).all()
    np.testing.assert_allclose(parcels.area_ha, parcels.projected_ha, rtol=.005)
    assert repairs >= 0
