# 📋 Guide d'Importation de la Base de Données - XAMPP phpMyAdmin

## 🎯 Résumé des Tables

La base de données **pharmageo_cm** contient **13 tables** complètes :

### ✅ Tables Principales (8)
1. **users** - Comptes utilisateurs (super_admin, admin, pharmacien, patient)
2. **pharmacies** - Pharmacies géolocalisées au Cameroun
3. **medications** - Catalogue de médicaments avec FULLTEXT search
4. **pharmacy_stocks** - Stocks de médicaments par pharmacie
5. **audit_logs** - Journal d'audit immuable (traçabilité complète)
6. **connection_logs** - Journal de connexions (login, logout, échecs)
7. **stock_alerts** - Alertes de stock (bas, rupture, réapprovisionnement)
8. **search_logs** - Historique des recherches (purge auto 90 jours)

### ✅ Tables Authentification (2)
9. **refresh_tokens** - Tokens JWT refresh
10. **password_reset_tokens** - Tokens de réinitialisation mot de passe

### ✅ Tables Nouvelles Fonctionnalités (2)
11. **pharmacy_api_keys** - Clés API pour intégration pharmacies partenaires ⭐ NOUVEAU
12. **traffic_logs** - Historique des calculs d'itinéraire avec trafic ⭐ NOUVEAU

### ✅ Tables Secondaires (1)
13. **prescriptions** - Ordonnances uploadées par les patients

---

## 🚀 Méthode 1 : Importation Complète (RECOMMANDÉ - Base Neuve)

### Étape 1 : Ouvrir phpMyAdmin
1. Démarrer XAMPP Control Panel
2. Cliquer sur **Start** pour **Apache** et **MySQL**
3. Ouvrir le navigateur : http://localhost/phpmyadmin

### Étape 2 : Supprimer l'ancienne base (si existe)
1. Dans phpMyAdmin, cliquer sur **"pharmageo_cm"** dans la colonne gauche
2. Cliquer sur l'onglet **"Opérations"** en haut
3. Descendre et cliquer sur **"Supprimer la base de données (DROP)"**
4. Confirmer la suppression

### Étape 3 : Importer le schéma complet
1. Cliquer sur l'onglet **"Importer"** en haut
2. Cliquer sur **"Choisir un fichier"**
3. Sélectionner : `C:\pharmageo_cm\database\schema.sql`
4. Cliquer sur **"Exécuter"** en bas
5. ✅ Attendre le message "Importation réussie"

### Étape 4 : Importer les données de test
1. Cliquer sur **"pharmageo_cm"** dans la colonne gauche
2. Cliquer sur l'onglet **"Importer"**
3. Cliquer sur **"Choisir un fichier"**
4. Sélectionner : `C:\pharmageo_cm\database\seed_data.sql`
5. Cliquer sur **"Exécuter"**
6. ✅ Attendre le message "Importation réussie"

---

## 🔄 Méthode 2 : Mise à Jour (Base Existante)

Si vous avez déjà une base **pharmageo_cm** et voulez juste ajouter les nouvelles tables :

### Étape 1 : Ouvrir phpMyAdmin
1. http://localhost/phpmyadmin
2. Cliquer sur **"pharmageo_cm"**

### Étape 2 : Exécuter la migration
1. Cliquer sur l'onglet **"SQL"** en haut
2. Ouvrir le fichier : `C:\pharmageo_cm\database\migration_update.sql`
3. Copier **TOUT** le contenu du fichier
4. Coller dans la zone de texte SQL
5. Cliquer sur **"Exécuter"**
6. ✅ Vérifier le résumé affiché

---

## ✅ Vérification de l'Importation

### Vérifier les Tables (13 tables attendues)
Dans phpMyAdmin, cliquer sur **pharmageo_cm**, vous devez voir :

```
✅ audit_logs
✅ connection_logs
✅ data_error_reports
✅ medications
✅ password_reset_tokens
✅ pharmacy_api_keys          ← NOUVEAU
✅ pharmacies
✅ pharmacy_stocks
✅ prescriptions
✅ refresh_tokens
✅ search_logs
✅ stock_alerts
✅ traffic_logs               ← NOUVEAU
✅ users
```

### Vérifier les Données

Exécuter cette requête SQL (onglet SQL) :

```sql
USE pharmageo_cm;

SELECT 
  'users' AS table_name, COUNT(*) AS records FROM users
UNION ALL
SELECT 'pharmacies', COUNT(*) FROM pharmacies
UNION ALL
SELECT 'medications', COUNT(*) FROM medications
UNION ALL
SELECT 'pharmacy_stocks', COUNT(*) FROM pharmacy_stocks
UNION ALL
SELECT 'audit_logs', COUNT(*) FROM audit_logs
UNION ALL
SELECT 'connection_logs', COUNT(*) FROM connection_logs
UNION ALL
SELECT 'pharmacy_api_keys', COUNT(*) FROM pharmacy_api_keys
UNION ALL
SELECT 'traffic_logs', COUNT(*) FROM traffic_logs;
```

**Résultat attendu :**
- users: **7** (1 super_admin, 1 admin, 2 pharmacien, 3 patient)
- pharmacies: **10** (5 Yaoundé + 5 Douala)
- medications: **30** (médicaments courants au Cameroun)
- pharmacy_stocks: **50** (stocks répartis dans les pharmacies)
- audit_logs: **5** (exemples)
- connection_logs: **5** (exemples)
- pharmacy_api_keys: **0** (sera créé quand pharmacien génère des clés)
- traffic_logs: **0** (sera créé quand utilisateurs font des recherches)

---

## 🔑 Comptes de Test

Après importation, vous pouvez vous connecter avec :

| Rôle | Email | Mot de passe |
|------|-------|--------------|
| **Super Admin** | superadmin@pharmageo.cm | Test1234! |
| **Admin** | admin@pharmageo.cm | Test1234! |
| **Pharmacien (Yaoundé)** | pharm.yaounde@pharmageo.cm | Test1234! |
| **Pharmacien (Douala)** | pharm.douala@pharmageo.cm | Test1234! |
| **Patient 1** | patient1@gmail.com | Test1234! |
| **Patient 2** | patient2@yahoo.fr | Test1234! |
| **Patient 3** | patient3@outlook.com | Test1234! |

---

## 🗺️ Données Géographiques

### Pharmacies Yaoundé (5)
- Pharmacie du Centre (Avenue Kennedy)
- Pharmacie Bastos (Quartier Bastos)
- Pharmacie Mokolo (Marché Mokolo)
- Pharmacie Nlongkak (Carrefour Nlongkak)
- Pharmacie Essos (Quartier Essos)

### Pharmacies Douala (5)
- Pharmacie Bonamoussadi
- Pharmacie Akwa (Boulevard de la Liberté)
- Pharmacie Deido (Marché de Deido)
- Pharmacie Bonapriso (Rue Joss)
- Pharmacie Bépanda (Carrefour Bépanda)

---

## 💊 Exemples de Médicaments (30)

**Médicaments en stock :**
- Paracétamol 500mg (Doliprane) - 300-800 FCFA
- Artémether/Luméfantrine (Coartem) - 3500-3800 FCFA
- Amoxicilline 500mg - 750-800 FCFA
- Ibuprofène 400mg - 460-500 FCFA
- Oméprazole 20mg - 1100-1200 FCFA
- Amlodipine 5mg - 2500-2600 FCFA
- Metformine 500mg - 1900-2000 FCFA
- Et 23 autres médicaments courants au Cameroun

---

## 🔍 Fonctionnalités Vérifiées

### ✅ Search Endpoint
- FULLTEXT search sur medications (name, dci, aliases)
- Haversine distance calculation
- Out-of-stock redirects
- Freshness badges

### ✅ Pharmacy Registration
- Multi-step form
- License document upload
- Verification workflow (pending → verified/rejected)
- Auto-create pharmacist account

### ✅ API Integration
- Pharmacy API key generation
- Webhook endpoints for stock sync
- HMAC signature verification
- Bulk sync support

### ✅ Traffic Information
- Google Maps Directions API integration
- Time-based traffic estimation (fallback)
- Cameroon traffic patterns (rush hours)
- Direct Google Maps links

### ✅ Security
- JWT authentication (access + refresh tokens)
- RBAC (4 rôles avec permissions)
- Audit logging (immutable)
- Connection logging
- Rate limiting
- Brute-force protection
- Blacklist system

---

## 🛠️ Dépannage

### Erreur : "#1049 - Unknown database 'pharmageo_cm'"
✅ **Solution :** Le fichier `schema.sql` crée automatiquement la base. Importez-le en premier.

### Erreur : "#1050 - Table already exists"
✅ **Solution :** Supprimez l'ancienne base (Méthode 1, Étape 2) ou utilisez la migration (Méthode 2).

### Erreur : "#1452 - Cannot add foreign key"
✅ **Solution :** Importez dans l'ordre : `schema.sql` PUIS `seed_data.sql`

### Les mots de passe ne fonctionnent pas
✅ **Solution :** Vérifiez que le hash bcrypt est correct. Le mot de passe est `Test1234!`

---

## 📊 Vues Créées (Automatiquement)

Après migration, 2 vues sont créées :

1. **v_verified_pharmacies** - Pharmacies vérifiées avec statistiques de stock
2. **v_medication_search** - Recherche rapide de médicaments en stock

Pour les voir :
```sql
SELECT * FROM v_verified_pharmacies LIMIT 5;
SELECT * FROM v_medication_search WHERE medication_name LIKE '%Parac%' LIMIT 10;
```

---

## 🎉 Terminé !

Votre base de données est maintenant **complète et à jour** avec toutes les nouvelles fonctionnalités !

Vous pouvez maintenant :
- ✅ Tester la recherche de médicaments
- ✅ Inscrire de nouvelles pharmacies partenaires
- ✅ Générer des clés API pour les pharmacies
- ✅ Voir les informations de trafic
- ✅ Consulter les logs d'audit et de connexion

**Prochaine étape :** Lancer le backend et le frontend, puis tester l'application !

---

**Auteur :** Nathanael Ketsiam (avec assistance IA)  
**Version :** 2.0 | Avril 2026  
**Dernière mise à jour :** 8 Avril 2026
