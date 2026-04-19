#!/usr/bin/env python3
import pymysql
import sys

conn = pymysql.connect(
    host='localhost',
    user='root',
    password='',
    database='pharmageo_cm',
    charset='utf8mb4'
)
cursor = conn.cursor()

# Lire le fichier seed_data.sql
with open('database/seed_data.sql', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Construire les requêtes correctement
current_query = ""
queries = []

for line in lines:
    line = line.rstrip('\n')
    
    # Ignorer les commentaires
    if line.strip().startswith('--'):
        continue
    if line.strip().startswith('/*'):
        continue
    
    current_query += line + " "
    
    # Fin de requête
    if line.strip().endswith(';'):
        query = current_query.strip()
        if query:
            queries.append(query)
        current_query = ""

print(f"Total queries: {len(queries)}")

# Exécuter les requêtes
for i, query in enumerate(queries, 1):
    try:
        cursor.execute(query)
        conn.commit()
        print(f"[{i:2d}] OK")
    except Exception as e:
        print(f"[{i:2d}] ERROR: {str(e)[:60]}")

# Vérifier les résultats
cursor.execute("SELECT COUNT(*) FROM medications")
med_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM pharmacy_stocks")
stock_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM audit_logs")
audit_count = cursor.fetchone()[0]

print(f"\nRésultats:")
print(f"  Médicaments: {med_count}")
print(f"  Stocks: {stock_count}")
print(f"  Audit logs: {audit_count}")

conn.close()
