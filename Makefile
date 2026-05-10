include .env.local

ROOT_DIR = ./swapi
PYTHON_VERSION = 3.11
VENV = virtualenv
PIP = $(VENV)/bin/pip
PYTHON = $(VENV)/bin/python
MANAGE = $(PYTHON) manage.py

# Creates virtualenv for python 3.11
venv:
	pyenv local $(PYTHON_VERSION)
	$(shell which python3) -m venv $(VENV)
	$(PIP) install --upgrade pip

# Installs requirements.tx
requirements:
	$(PIP) install -r requirements.txt

# Shortcuts for django commands
mmig:
	$(MANAGE) makemigrations

mig:
	$(MANAGE) migrate

static:
	$(MANAGE) collectstatic --noinput --clear

run:
	$(MANAGE) runserver

shell:
	$(MANAGE) shell_plus

super:
	$(MANAGE) createsuperuser

# Creates file 'settings_local.py', which is called in 'settings.py', for local use. This file 
# should not exist before symlink and works as an intermediary file to create the local copy. 
sync_local:
	cd $(ROOT_DIR) && \
	if [ ! -e settings_local.py ]; then \
		ln -s settings_local_fallback.py settings_local.py; \
	fi


# Creates an empty database
setupdb:
	-sudo -u postgres psql -c "CREATE ROLE $(DB_USER) WITH LOGIN PASSWORD '$(DB_PASSWORD)';"
	-sudo -u postgres psql -c "ALTER ROLE $(DB_USER) SET CLIENT_ENCODING='UTF-8';"
	-sudo -u postgres psql -c "ALTER USER $(DB_USER) CREATEDB;"
	-sudo -u postgres psql -c "CREATE DATABASE $(DB_NAME) OWNER $(DB_USER);"
 
# Creates a backup 
backupdb:
	mkdir -p $(DB_BACKUP_DIR)
	PGPASSWORD=$(DB_PASSWORD) pg_dump -U $(DB_USER) -d $(DB_NAME) -h $(DB_HOST) -p $(DB_PORT) -f $(DB_BACKUP_DIR)/$(DB_BACKUP_FILE)

# Drops database
dropdb:
	-sudo -u postgres psql -c "DROP DATABASE IF EXISTS $(DB_NAME);"

# Refreshes database using the latest backup
refreshdb: 	
	make dropdb
	make setupdb
	sudo -u postgres psql -d $(DB_NAME) -f $(DB_BACKUP_DIR)/$(DB_BACKUP_FILE)
	make mmig
	make mig

# Builds application from scratch
build_app: 
	make venv
	@echo 'Virtual environment OK'
	make requirements 
	@echo 'Requirements OK'
	make setupdb 
	@echo 'Setup db OK'
	make allow_test
	make mmig
	make mig
	@echo 'Migrations OK'
	make sync_local
	@echo 'Created local settings'
	make run
