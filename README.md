# 📸 InstaContactSync

Une interface web locale développée en Python (Flask) permettant de synchroniser facilement tes contacts Google avec leurs profils Instagram : mise à jour automatique des **photos de profil en haute définition** et ajout des **identifiants/liens Instagram** directement dans les fiches Google Contacts (et sur iOS via la synchronisation Google).

---

## ✨ Fonctionnalités

- **Interface web locale & intuitive** : Association rapide entre tes contacts Google et tes abonnements Instagram avec recherche en temps réel et suggestions automatiques.
- **Import sans blocage** : Support de l'archive officielle Instagram (`following.html`) et enrichissement progressif des noms complets et biographies.
- **Sauvegarde persistante** : Les correspondances sont stockées localement dans `mappings.json` pour les synchronisations futures.
- **Mise à jour complète sur Google Contacts** :
  - Téléchargement et application de la photo de profil Instagram HD.
  - Ajout du champ réseau social / messagerie `Instagram` (`imClients`) et de l'URL du profil sans écraser les données existantes.
- **Mode hybride anti-blocage** : Utilisation des cookies de session navigateur (`X-CSRFToken`) avec repli automatique sur les métadonnées publiques (`og:image`).

---

## 🛠️ Prérequis

- **Python 3.10+**
- Un projet **Google Cloud** avec l'**API Google People** activée et un fichier d'identifiants OAuth 2.0 (`credentials.json`).
- Un navigateur web (Firefox/Chrome) connecté à Instagram.

---

## 🚀 Installation

1. **Cloner le dépôt**
   ```bash
   git clone [https://github.com/TON_PSEUDO/InstaContactSync.git](https://github.com/TON_PSEUDO/InstaContactSync.git)
   cd InstaContactSync
   ```

2. **Installer les dépendances**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurer l'accès Google Contacts**
   - Place ton fichier `credentials.json` (téléchargé depuis la Google Cloud Console) à la racine du projet.
   - Au premier lancement, une fenêtre de navigateur s'ouvrira pour autoriser l'accès à tes contacts et générera automatiquement `token.json`.

4. **Configurer la session Instagram**
   - Crée un fichier `insta_cookies.json` à la racine du projet avec tes cookies de session récupérés depuis les outils de développement de ton navigateur (`F12` > Stockage / Application > Cookies > `https://www.instagram.com`) :
   ```json
   {
     "sessionid": "VOTRE_SESSIONID",
     "csrftoken": "VOTRE_CSRFTOKEN",
     "ds_user_id": "VOTRE_DS_USER_ID"
   }
   ```
   *(Astuce : remplace les éventuels `%3A` par `:` dans la valeur du `sessionid`).*

5. **(Optionnel) Importer sa liste d'abonnements**
   - Télécharge tes données depuis Instagram (*Paramètres > Espace Comptes > Vos informations et autorisations > Télécharger vos informations > Abonnés et suivis* au format **HTML**).
   - Place le fichier `following.html` à la racine du dossier : il sera automatiquement importé au démarrage.

---

## 💻 Utilisation

1. Lance le serveur local :
   ```bash
   python app.py
   ```
2. Ouvre ton navigateur à l'adresse : **`http://127.0.0.1:5000`**
3. Associe tes contacts à leurs pseudos Instagram, clique sur **Sauvegarder**, puis sur **Synchroniser**.

---

## 🔒 Sécurité & Confidentialité

Ce projet fonctionne **100 % en local** sur ta machine. Le fichier `.gitignore` exclut automatiquement tous les fichiers sensibles et personnels (`credentials.json`, `token.json`, `insta_cookies.json`, `mappings.json`, `following_cache.json`, `following.html`).

---

## ⚠️ Avertissement

Ce projet est destiné à un usage personnel. L'automatisation de requêtes sur Instagram est soumise aux limites de débit de la plateforme : espace tes synchronisations et évite d'enchaîner trop de requêtes d'enrichissement simultanées.