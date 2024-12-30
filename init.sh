python3 -m venv ~/.virtualenvs/hebi
source ~/.virtualenvs/opshin/bin/activate
pip install pip setuptools wheel --upgrade
pip install hebi
pip install urllib3==1.26.6
deactivate

python3 -m venv ~/.virtualenvs/opshin
source ~/.virtualenvs/opshin/bin/activate
pip install pip setuptools wheel --upgrade
pip install opshin
pip install urllib3==1.26.6
deactivate
