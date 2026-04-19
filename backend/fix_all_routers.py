#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Script de correction automatique
# Fichier    : backend/fix_all_routers.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Supprime 'from __future__ import annotations'
#              de tous les routers et remplace '|' par 'Optional[]'
# ============================================================

import os
import re
from pathlib import Path

# Liste des fichiers routers à corriger
ROUTERS_TO_FIX = [
    "app/routers/logs.py",
    "app/routers/pharmacies.py",
    "app/routers/profile.py",
    "app/routers/pharmacy_api.py",
    "app/routers/search.py",
    "app/routers/traffic.py",
    "app/routers/users.py",
    "app/routers/ws.py",
]

def fix_router_file(filepath: str) -> bool:
    """
    Corrige un fichier router :
    1. Supprime 'from __future__ import annotations'
    2. Ajoute 'from typing import Optional' si nécessaire
    3. Remplace 'Type | None' par 'Optional[Type]'
    
    Retourne True si des modifications ont été faites.
    """
    print(f"\n{'='*70}")
    print(f"📄 Traitement de : {filepath}")
    print(f"{'='*70}")
    
    if not os.path.exists(filepath):
        print(f"⚠️  Fichier introuvable : {filepath}")
        return False
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    modified = False
    
    # 1. Supprimer 'from __future__ import annotations'
    if 'from __future__ import annotations' in content:
        print("✅ Suppression de 'from __future__ import annotations'")
        content = re.sub(
            r'^from __future__ import annotations\n',
            '',
            content,
            flags=re.MULTILINE
        )
        modified = True
    
    # 2. Vérifier si 'Optional' est déjà importé
    has_optional_import = re.search(r'from typing import.*Optional', content)
    
    # 3. Remplacer 'Type | None' par 'Optional[Type]'
    # Patterns à remplacer :
    # - str | None → Optional[str]
    # - int | None → Optional[int]
    # - User | None → Optional[User]
    # - datetime | None → Optional[datetime]
    # etc.
    
    # Pattern pour détecter 'Type | None'
    union_pattern = r'\b(\w+)\s*\|\s*None\b'
    
    if re.search(union_pattern, content):
        print("✅ Remplacement de 'Type | None' par 'Optional[Type]'")
        
        # Remplacer toutes les occurrences
        content = re.sub(union_pattern, r'Optional[\1]', content)
        modified = True
        
        # Ajouter l'import Optional si nécessaire
        if not has_optional_import:
            print("✅ Ajout de 'from typing import Optional'")
            
            # Trouver la ligne 'from typing import ...'
            typing_import_match = re.search(r'^from typing import (.+)$', content, re.MULTILINE)
            
            if typing_import_match:
                # Ajouter Optional à l'import existant
                existing_imports = typing_import_match.group(1)
                new_imports = f"Optional, {existing_imports}"
                content = content.replace(
                    f"from typing import {existing_imports}",
                    f"from typing import {new_imports}"
                )
            else:
                # Ajouter une nouvelle ligne d'import après les imports standards
                # Trouver la dernière ligne 'from ...'
                import_lines = re.findall(r'^from .+ import .+$', content, re.MULTILINE)
                if import_lines:
                    last_import = import_lines[-1]
                    content = content.replace(
                        last_import,
                        f"{last_import}\nfrom typing import Optional"
                    )
    
    # 4. Sauvegarder si modifié
    if modified:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fichier corrigé et sauvegardé")
        return True
    else:
        print(f"ℹ️  Aucune modification nécessaire")
        return False

def main():
    """Corrige tous les routers."""
    print("=" * 70)
    print("🔧 CORRECTION AUTOMATIQUE DES ROUTERS")
    print("=" * 70)
    print(f"📋 Fichiers à traiter : {len(ROUTERS_TO_FIX)}")
    
    fixed_count = 0
    skipped_count = 0
    
    for router_file in ROUTERS_TO_FIX:
        if fix_router_file(router_file):
            fixed_count += 1
        else:
            skipped_count += 1
    
    print("\n" + "=" * 70)
    print("📊 RÉSUMÉ")
    print("=" * 70)
    print(f"✅ Fichiers corrigés : {fixed_count}")
    print(f"ℹ️  Fichiers ignorés : {skipped_count}")
    print(f"📁 Total traité : {fixed_count + skipped_count}")
    print("=" * 70)
    
    if fixed_count > 0:
        print("\n🎉 Correction terminée avec succès !")
        print("\n📝 Prochaines étapes :")
        print("1. Redémarrer le backend : uvicorn app.main:app --reload --port 8001")
        print("2. Tester les endpoints corrigés")
        print("3. Vérifier les logs pour détecter d'éventuelles erreurs")
    else:
        print("\nℹ️  Aucune correction nécessaire.")

if __name__ == "__main__":
    main()
