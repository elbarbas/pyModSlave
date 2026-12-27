# Tests

```
python -m pip install -r requirements-test.txt
python -m pytest
python -m pytest -m "not integration"
python -m pytest tests/rtu
python -m pytest tests/tcp
python -m pytest -k "fc16"
```

Integration tests use in-memory fakes.
