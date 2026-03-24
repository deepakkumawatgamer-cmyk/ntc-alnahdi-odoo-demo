#!/bin/bash
# ============================================================
# NTC Alnahdi Transportation — Odoo 17 Setup Script
# Complete ERP Demo: TMS, HR, Finance, SCM, Fleet, Procurement
# ============================================================
set -e

NTC_DIR="/home/$(whoami)/ntc-odoo"
VENV="$NTC_DIR/venv"
CONFIG="$NTC_DIR/config/odoo.conf"
DB_NAME="ntc_demo"
DB_USER="ntc_odoo"
DB_PASS="NTC@2026demo"
PORT=8071

echo "============================================================"
echo "  NTC Alnahdi Transportation — Odoo 17 Installation"
echo "============================================================"

echo -e "\n[1/7] Installing dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq postgresql postgresql-client libpq-dev libxml2-dev \
    libxslt1-dev libjpeg-dev libfreetype6-dev zlib1g-dev libsasl2-dev \
    libldap2-dev build-essential python3-dev python3-venv libffi-dev libssl-dev

echo -e "\n[2/7] Configuring PostgreSQL..."
sudo systemctl start postgresql && sudo systemctl enable postgresql
sudo -u postgres psql -c "CREATE USER $DB_USER WITH CREATEDB PASSWORD '$DB_PASS';" 2>/dev/null || \
    sudo -u postgres psql -c "ALTER USER $DB_USER WITH CREATEDB PASSWORD '$DB_PASS';"

echo -e "\n[3/7] Setting up directories..."
mkdir -p "$NTC_DIR"/{custom-addons,config,logs,data,scripts}

if [ ! -d "$NTC_DIR/odoo-server" ]; then
    echo -e "\n[4/7] Cloning Odoo 17..."
    git clone --depth 1 --branch 17.0 https://github.com/odoo/odoo.git "$NTC_DIR/odoo-server"
else
    echo -e "\n[4/7] Odoo 17 already present."
fi

echo -e "\n[5/7] Setting up Python environment..."
python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install --upgrade pip wheel 'setuptools<81'
pip install -r "$NTC_DIR/odoo-server/requirements.txt"

echo -e "\n[6/7] Configuring and creating database..."
cp odoo.conf "$CONFIG"
sed -i "s|/home/deepak|/home/$(whoami)|g" "$CONFIG"
cp setup_ntc.py add_demo_transactions.py "$NTC_DIR/scripts/"

sudo -u postgres psql -c "DROP DATABASE IF EXISTS $DB_NAME;" 2>/dev/null
"$VENV/bin/python" "$NTC_DIR/odoo-server/odoo-bin" \
    -c "$CONFIG" -d "$DB_NAME" \
    --init sale_management,purchase,stock,mrp,fleet,hr,hr_holidays,hr_expense,hr_contract,account \
    --without-demo=all --stop-after-init

python3 -c "
from passlib.context import CryptContext; import psycopg2
h = CryptContext(schemes=['pbkdf2_sha512']).hash('admin')
c = psycopg2.connect(dbname='$DB_NAME', user='$DB_USER', password='$DB_PASS', host='localhost')
cur = c.cursor(); cur.execute(\"UPDATE res_users SET password=%s WHERE login='admin'\", (h,))
c.commit(); cur.close(); c.close()
"

echo -e "\n[7/7] Starting Odoo and loading demo data..."
nohup "$VENV/bin/python" "$NTC_DIR/odoo-server/odoo-bin" -c "$CONFIG" -d "$DB_NAME" > /dev/null 2>&1 &
sleep 15
python3 "$NTC_DIR/scripts/setup_ntc.py"
python3 "$NTC_DIR/scripts/add_demo_transactions.py"

echo ""
echo "============================================================"
echo "  SETUP COMPLETE!"
echo "  URL:      http://localhost:$PORT"
echo "  Login:    admin / admin"
echo "  Database: $DB_NAME"
echo "============================================================"
