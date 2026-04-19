# ============================================================
# PharmaGeo CM — Database Initialization Script (Windows)
# Fichier    : database/init_database.ps1
# Auteur     : Nathanael Ketsiam (QODER)
# Version    : 1.0 | Avril 2026
# Usage      : PowerShell -ExecutionPolicy Bypass -File init_database.ps1
# ============================================================

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  PharmaGeo CM — Database Initialization" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$MYSQL_HOST = "localhost"
$MYSQL_PORT = "3306"
$MYSQL_USER = "root"
$MYSQL_PASS = ""  # Modify if you have a password
$DB_NAME = "pharmageo_cm"
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path

# Paths to SQL files
$SCHEMA_FILE = Join-Path $SCRIPT_DIR "schema.sql"
$SEED_FILE = Join-Path $SCRIPT_DIR "seed_data.sql"
$VERIFY_FILE = Join-Path $SCRIPT_DIR "verify_database.sql"

# Check if SQL files exist
Write-Host "[1/5] Checking SQL files..." -ForegroundColor Yellow
if (-not (Test-Path $SCHEMA_FILE)) {
    Write-Host "  [ERROR] schema.sql not found at: $SCHEMA_FILE" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $SEED_FILE)) {
    Write-Host "  [ERROR] seed_data.sql not found at: $SEED_FILE" -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] SQL files found" -ForegroundColor Green
Write-Host ""

# Check if MySQL is running
Write-Host "[2/5] Checking MySQL connection..." -ForegroundColor Yellow
$mysqlCheck = mysql -h $MYSQL_HOST -P $MYSQL_PORT -u $MYSQL_USER $(if ($MYSQL_PASS) { "-p$MYSQL_PASS" }) -e "SELECT 1" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] Cannot connect to MySQL!" -ForegroundColor Red
    Write-Host "  - Verify XAMPP MySQL is running" -ForegroundColor Yellow
    Write-Host "  - Check http://localhost/phpmyadmin" -ForegroundColor Yellow
    exit 1
}
Write-Host "  [OK] MySQL is running" -ForegroundColor Green
Write-Host ""

# Create database
Write-Host "[3/5] Creating database '$DB_NAME'..." -ForegroundColor Yellow
$createDB = mysql -h $MYSQL_HOST -P $MYSQL_PORT -u $MYSQL_USER $(if ($MYSQL_PASS) { "-p$MYSQL_PASS" }) -e "CREATE DATABASE IF NOT EXISTS `$DB_NAME` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] Failed to create database!" -ForegroundColor Red
    Write-Host "  $createDB" -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] Database created (or already exists)" -ForegroundColor Green
Write-Host ""

# Import schema
Write-Host "[4/5] Importing schema.sql..." -ForegroundColor Yellow
$schemaImport = Get-Content $SCHEMA_FILE | mysql -h $MYSQL_HOST -P $MYSQL_PORT -u $MYSQL_USER $(if ($MYSQL_PASS) { "-p$MYSQL_PASS" }) $DB_NAME 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] Failed to import schema.sql!" -ForegroundColor Red
    Write-Host "  $schemaImport" -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] Schema imported successfully" -ForegroundColor Green
Write-Host ""

# Import seed data
Write-Host "[5/5] Importing seed_data.sql (test data)..." -ForegroundColor Yellow
$seedImport = Get-Content $SEED_FILE | mysql -h $MYSQL_HOST -P $MYSQL_PORT -u $MYSQL_USER $(if ($MYSQL_PASS) { "-p$MYSQL_PASS" }) $DB_NAME 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] Failed to import seed_data.sql!" -ForegroundColor Red
    Write-Host "  $seedImport" -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] Seed data imported successfully" -ForegroundColor Green
Write-Host ""

# Verification
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Database Initialization Complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Running verification query..." -ForegroundColor Yellow
Write-Host ""

# Run verification
mysql -h $MYSQL_HOST -P $MYSQL_PORT -u $MYSQL_USER $(if ($MYSQL_PASS) { "-p$MYSQL_PASS" }) $DB_NAME < $VERIFY_FILE 2>&1

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Test Accounts" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Role          | Email                          | Password" -ForegroundColor White
Write-Host "  --------------|--------------------------------|----------" -ForegroundColor White
Write-Host "  Super Admin   | superadmin@pharmageo.cm        | Test1234!" -ForegroundColor White
Write-Host "  Admin         | admin@pharmageo.cm             | Test1234!" -ForegroundColor White
Write-Host "  Pharmacien    | pharm.yaounde@pharmageo.cm     | Test1234!" -ForegroundColor White
Write-Host "  Pharmacien    | pharm.douala@pharmageo.cm      | Test1234!" -ForegroundColor White
Write-Host "  Patient       | patient1@gmail.com             | Test1234!" -ForegroundColor White
Write-Host "  Patient       | patient2@yahoo.fr              | Test1234!" -ForegroundColor White
Write-Host "  Patient       | patient3@outlook.com           | Test1234!" -ForegroundColor White
Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Next Steps" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  1. Configure backend/.env (DATABASE_URL, JWT_SECRET_KEY)" -ForegroundColor Yellow
Write-Host "  2. Start backend: uvicorn app.main:app --reload --port 8001" -ForegroundColor Yellow
Write-Host "  3. Start frontend: cd frontend && ng serve" -ForegroundColor Yellow
Write-Host "  4. Access app: http://localhost:4200" -ForegroundColor Yellow
Write-Host ""
