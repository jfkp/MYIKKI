Correctifs ciblés Acquisition / Content Store V2

Fichiers :
- content_store.py : version corrigée de scripts/common/content_store.py
- tests/test_content_store.py : 7 tests du stockage adressé par contenu
- tests/test_cadastre_acquire_engine.py : tests unitaires ciblés de l'adaptateur Cadastre

Intégration dans le dépôt Windows :
1. Remplacer scripts/common/content_store.py par content_store.py.
2. Copier les deux fichiers de tests dans tests/.
3. Exécuter :
   python -m pytest -q tests/test_content_store.py tests/test_cadastre_acquire_engine.py

Le verrou interprocessus est natif (fcntl sur POSIX, msvcrt sur Windows), sans
nouvelle dépendance Python. Les fichiers .locks/<sha256>.lock sont conservés
intentionnellement : leur suppression pourrait introduire une course entre
processus verrouillant des fichiers différents.

Les tests de l'adaptateur utilisent des fichiers temporaires et des réponses
HTTP simulées. Ils ne contactent pas le réseau et n'ouvrent aucune connexion
PostgreSQL. Ils vérifient les fonctions de résolution, de réutilisation, de
manifeste, de téléchargement, de retry et de persistance via mocks.
