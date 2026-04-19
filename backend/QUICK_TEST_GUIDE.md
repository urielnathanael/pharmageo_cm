# 🚀 GUIDE RAPIDE - Test de la correction Pydantic ForwardRef

## ✅ Correction appliquée

**Problème résolu** : Erreur 500 sur POST /auth/login  
**Cause** : `from __future__ import annotations` dans `backend/app/routers/auth.py`  
**Solution** : Suppression de cette ligne + utilisation de `Optional[]` pour les types optionnels

---

## 📋 ÉTAPES DE TEST

### 1️⃣ Redémarrer le backend

```bash
# Ouvrir un terminal dans le dossier backend
cd backend

# Démarrer le serveur FastAPI
uvicorn app.main:app --reload --port 8001
```

**Vérification** :
- ✅ Le serveur démarre sans erreur
- ✅ Message : `Application startup complete`
- ✅ URL : http://127.0.0.1:8001

---

### 2️⃣ Tester avec le script Python

```bash
# Dans un NOUVEAU terminal (le backend doit rester actif)
cd backend
python test_login.py
```

**Résultat attendu** :
```
======================================================================
🧪 TEST DE CONNEXION - PharmaGeo CM
======================================================================
📍 URL: http://127.0.0.1:8001/auth/login
📧 Email: admin@pharmageo.cm
🔑 Password: **********
----------------------------------------------------------------------
⏳ Envoi de la requête...
📊 Status Code: 200
----------------------------------------------------------------------
✅ SUCCÈS - Connexion réussie !
----------------------------------------------------------------------
📦 Réponse JSON:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": 1,
    "email": "admin@pharmageo.cm",
    "first_name": "Admin",
    "last_name": "PharmaGeo",
    "role": "super_admin",
    "is_verified": true
  }
}
----------------------------------------------------------------------
✅ Tokens générés avec succès
🔐 Access Token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
🔄 Refresh Token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
👤 User: admin@pharmageo.cm
🎭 Role: super_admin
----------------------------------------------------------------------
🎉 TEST RÉUSSI - L'erreur Pydantic ForwardRef est RÉSOLUE !
======================================================================
```

---

### 3️⃣ Tester avec le frontend Angular

```bash
# Ouvrir un NOUVEAU terminal
cd frontend
npm start
```

**Vérification** :
1. ✅ Ouvrir http://localhost:4200
2. ✅ Aller sur la page de connexion
3. ✅ Entrer les credentials :
   - Email : `admin@pharmageo.cm`
   - Password : `Test1234!`
4. ✅ Cliquer sur "Se connecter"
5. ✅ Vérifier que la connexion fonctionne (redirection vers le dashboard)

---

### 4️⃣ Tester avec cURL (optionnel)

```bash
curl -X POST http://127.0.0.1:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@pharmageo.cm","password":"Test1234!"}'
```

**Résultat attendu** :
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": 1,
    "email": "admin@pharmageo.cm",
    "first_name": "Admin",
    "last_name": "PharmaGeo",
    "role": "super_admin",
    "is_verified": true
  }
}
```

---

### 5️⃣ Tester avec Postman (optionnel)

1. ✅ Ouvrir Postman
2. ✅ Créer une nouvelle requête POST
3. ✅ URL : `http://127.0.0.1:8001/auth/login`
4. ✅ Headers : `Content-Type: application/json`
5. ✅ Body (raw JSON) :
   ```json
   {
     "email": "admin@pharmageo.cm",
     "password": "Test1234!"
   }
   ```
6. ✅ Cliquer sur "Send"
7. ✅ Vérifier que le status est 200 OK
8. ✅ Vérifier que les tokens sont présents dans la réponse

---

## ❌ DÉPANNAGE

### Erreur : "Connection refused"
**Cause** : Le backend n'est pas démarré  
**Solution** :
```bash
cd backend
uvicorn app.main:app --reload --port 8001
```

### Erreur : "401 Unauthorized"
**Cause** : Credentials invalides  
**Solution** : Vérifier que les credentials sont corrects :
- Email : `admin@pharmageo.cm`
- Password : `Test1234!`

### Erreur : "500 Internal Server Error"
**Cause** : L'erreur Pydantic ForwardRef persiste  
**Solution** :
1. Vérifier que `from __future__ import annotations` a bien été supprimé de `backend/app/routers/auth.py`
2. Vérifier que les imports sont corrects : `from typing import Optional`
3. Redémarrer le backend

### Erreur : "Module not found"
**Cause** : Dépendances manquantes  
**Solution** :
```bash
cd backend
pip install -r requirements.txt
```

---

## 📊 VÉRIFICATIONS FINALES

### ✅ Checklist de validation

- [ ] Backend démarre sans erreur
- [ ] Script `test_login.py` retourne 200 OK
- [ ] Tokens (access_token + refresh_token) sont générés
- [ ] User data est retourné dans la réponse
- [ ] Frontend Angular peut se connecter
- [ ] Aucune erreur dans les logs backend
- [ ] Aucune erreur dans la console frontend

### 📝 Logs à vérifier

**Backend logs** :
```bash
tail -f logs/pharmageo.log
```

**Vérifier** :
- ✅ Aucune erreur Pydantic
- ✅ Logs de connexion réussie
- ✅ Logs d'audit (action='LOGIN')

---

## 🎉 SUCCÈS !

Si tous les tests passent, l'erreur Pydantic ForwardRef est **définitivement résolue** !

**Prochaines étapes** :
1. ✅ Tester les autres endpoints d'authentification :
   - POST /auth/register
   - POST /auth/logout
   - POST /auth/refresh
   - POST /auth/forgot-password
   - POST /auth/reset-password

2. ✅ Vérifier que les autres routers n'ont pas le même problème :
   - `backend/app/routers/users.py`
   - `backend/app/routers/pharmacies.py`
   - `backend/app/routers/search.py`
   - etc.

3. ✅ Documenter la correction dans le wiki du projet

---

**Auteur** : Nathanael Ketsiam  
**Date** : 10 Avril 2026  
**Version** : 1.0
