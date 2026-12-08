import unittest
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from benchmark import design

class ForecastOrigin(unittest.TestCase):
    def test_train_and_predict_ignores_unavailable_prices_and_realizations(self):
        rng=np.random.default_rng(923)
        values=rng.normal(size=(90,24,3))
        dates=pd.date_range("2014-01-01",periods=90)
        for track in ("prices","both"):
            def forecast(data):
                x=design(data,dates,track,True)[0]
                model=make_pipeline(StandardScaler(),Ridge(alpha=10))
                model.fit(x[7:70],data[7:70,:,0])
                return model.predict(x[70:71])
            expected=forecast(values)
            alternate=values.copy()
            alternate[70:,:,0]=rng.normal(500,200,size=(20,24))
            alternate[71:,:,1:]=0
            if track=="prices":
                alternate[:,:,1:]=999
            np.testing.assert_allclose(forecast(alternate),expected,atol=1e-12,rtol=0)
