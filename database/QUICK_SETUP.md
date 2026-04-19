# PharmaGeo CM — Quick Database Setup Guide

## 🚀 Method 1: Automated (Recommended)

```powershell
# In PowerShell (as Administrator)
cd C:\pharmageo_cm\database
.\init_database.ps1
```

**If you get execution policy error:**
```powershell
PowerShell -ExecutionPolicy Bypass -File init_database.ps1
```

---

## 📋 Method 2: Manual (phpMyAdmin)

### Step 1: Start XAMPP
1. Open **XAMPP Control Panel**
2. Start **MySQL** (and Apache if needed)
3. Wait for green "Running" status

### Step 2: Create Database
1. Open browser: http://localhost/phpmyadmin
2. Click **"New"** in left sidebar
3. Database name: `pharmageo_cm`
4. Collation: `utf8mb4_unicode_ci`
5. Click **"Create"**

### Step 3: Import Schema
1. Select `pharmageo_cm` database in left sidebar
2. Click **"Import"** tab
3. Click **"Choose File"**
4. Select: `C:\pharmageo_cm\database\schema.sql`
5. Click **"Go"** (bottom right)
6. Wait for success message

### Step 4: Import Seed Data
1. Stay in `pharmageo_cm` database
2. Click **"Import"** tab again
3. Click **"Choose File"**
4. Select: `C:\pharmageo_cm\database\seed_data.sql`
5. Click **"Go"**
6. Wait for success message

### Step 5: Verify Installation
1. Click **"SQL"** tab
2. Copy-paste content from: `database/verify_database.sql`
3. Click **"Go"**
4. You should see counts for tables (users, pharmacies, medications, etc.)

---

## 🧪 Test the Database

Run this query in phpMyAdmin SQL tab:

```sql
-- Check all tables exist
SHOW TABLES;

-- Count records
SELECT 
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM pharmacies) as pharmacies,
    (SELECT COUNT(*) FROM medications) as medications,
    (SELECT COUNT(*) FROM pharmacy_stocks) as stocks;
```

**Expected output:**
- users: 7
- pharmacies: 10
- medications: 30
- pharmacy_stocks: 54

---

## ✅ Next Steps

1. **Configure backend/.env**:
   ```env
   DATABASE_URL=mysql+pymysql://root:@localhost:3306/pharmageo_cm?charset=utf8mb4
   JWT_SECRET_KEY=<generate_with_openssl_rand_-hex_32>
   ```

2. **Start backend**:
   ```bash
   cd C:\pharmageo_cm\backend
   uvicorn app.main:app --reload --port 8001
   ```

3. **Verify backend**:
   - Open: http://localhost:8001/health
   - Should return: `{"status": "ok"}`

4. **Start frontend**:
   ```bash
   cd C:\pharmageo_cm\frontend
   ng serve
   ```

5. **Login with test account**:
   - Email: `superadmin@pharmageo.cm`
   - Password: `Test1234!`

---

## 🆘 Troubleshooting

### Error: "Can't connect to MySQL server"
- **Solution**: Start MySQL in XAMPP Control Panel

### Error: "Access denied for user 'root'@'localhost'"
- **Solution**: If you have a MySQL password, update `.env`:
  ```env
  DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/pharmageo_cm?charset=utf8mb4
  ```

### Error: "Unknown database 'pharmageo_cm'"
- **Solution**: Create the database manually (Step 2 above)

### Error: "Table already exists"
- **Solution**: Database already initialized. Skip to Next Steps.

### Import fails with SQL syntax error
- **Solution**: Ensure you're importing in correct order:
  1. `schema.sql` FIRST
  2. `seed_data.sql` SECOND

---

**Created**: April 9, 2026  
**Author**: QODER (Expert Developer)
