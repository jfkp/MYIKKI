# Correctif intégré — générateur DDL V2

Cette archive remplace les fichiers listés ci-dessous. Elle corrige l'import circulaire de `models.py`, aligne le normaliseur et le générateur SQL sur la politique de sécurité confirmée, et remplace le test qui validait à tort les droits Gold.

## Fichiers inclus
- `scripts/ddl/models.py` — modèle intermédiaire V2 autonome (plus d'import de lui-même).
- `scripts/ddl/normalizer.py` — politique de sécurité `ban_app` Silver + Meta uniquement.
- `scripts/ddl/database_generator.py` — génération des GRANT conformes.
- `scripts/ddl/generate.py` — CLI V2, import `database_generator`.
- `tests/test_ddl_database_generator.py` — tests corrigés.

## Politique de sécurité encodée
- Silver : USAGE sur le schéma ; SELECT, INSERT, UPDATE, DELETE sur les tables ; USAGE, SELECT sur les séquences.
- Meta : mêmes droits que Silver.
- Gold : aucun GRANT applicatif.
- Aucun CREATE ROLE / ALTER ROLE.
- Aucun droit TRUNCATE.
- OWNER TO ban_owner et ALTER DEFAULT PRIVILEGES restent commentés.
- Les trois schémas peuvent être créés ; création du schéma Gold ne signifie pas attribution de droits.

## Installation depuis la racine `C:\ban-geolocalisation`
Télécharger cette archive dans le dossier du projet puis exécuter :

```powershell
$zip = ".\ddl_generator_v2_correctif_operationnel.zip"
$dest = Join-Path $env:TEMP "ddl_v2_correctif"
Remove-Item $dest -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive $zip -DestinationPath $dest -Force
Copy-Item "$dest\scripts\ddl\models.py" .\scripts\ddl\models.py -Force
Copy-Item "$dest\scripts\ddl\normalizer.py" .\scripts\ddl\normalizer.py -Force
Copy-Item "$dest\scripts\ddl\database_generator.py" .\scripts\ddl\database_generator.py -Force
Copy-Item "$dest\scripts\ddl\generate.py" .\scripts\ddl\generate.py -Force
Copy-Item "$dest\tests\test_ddl_database_generator.py" .\tests\test_ddl_database_generator.py -Force
Remove-Item $dest -Recurse -Force
```

## Vérification
```powershell
python -m compileall -q scripts/ddl
python -m pytest -q tests/test_ddl_database_generator.py
python -m pytest -q tests/test_ddl_normalizer.py tests/test_ddl_merger.py tests/test_ddl_validator.py tests/test_ddl_dependency_resolver.py
```

La génération produit des fichiers SQL mais ne se connecte pas à PostgreSQL et n'exécute aucune commande. Le modèle `models.py` est fourni explicitement pour éviter de conserver le fichier circulaire.
