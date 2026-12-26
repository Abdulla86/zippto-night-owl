import pytest
from ask import validate
def test_ok(): assert 'LIMIT' in validate('SELECT city, AVG(cm) FROM v_ai GROUP BY city')
@pytest.mark.parametrize('bad',['DROP TABLE orders','SELECT * FROM customers','SELECT 1 FROM v_ai; DELETE FROM v_ai','SELECT SLEEP(9) FROM v_ai','SELECT * FROM v_ai UNION SELECT * FROM customers'])
def test_blocked(bad):
    with pytest.raises(ValueError): validate(bad)
