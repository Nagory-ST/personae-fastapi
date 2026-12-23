"""Console d'administration : un service séparé de l'API publique (lot AD1).

Même code source, autre processus, autres secrets, autre rôle de base. Rien de
ce paquet n'est importé par ``app.main`` (prouvé par ``tests/test_admin.py``).
"""
