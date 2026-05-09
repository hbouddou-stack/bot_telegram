# Guide de déploiement — Albaji Quizz Bot

Ce guide explique comment héberger, modifier et migrer le bot sur n'importe quelle plateforme.

---

## Structure du projet

```
telegram-bot/           ← dossier autonome et portable
├── main.py             ← point d'entrée principal
├── bot.py              ← logique de démarrage et polling
├── database.py         ← toutes les opérations SQLite
├── keyboards.py        ← tous les claviers Telegram
├── auth.py             ← gestion des rôles admin
├── session_state.py    ← état des sessions en mémoire
├── question_pool.py    ← pool de questions fusionné
├── utils.py            ← fonctions utilitaires
├── requirements.txt    ← dépendances Python
├── Dockerfile          ← pour déploiement Docker
├── railway.toml        ← configuration Railway
├── Procfile            ← pour Railway / Heroku
├── .env.example        ← modèle de variables d'environnement
├── handlers/           ← tous les gestionnaires de commandes
│   ├── start.py
│   ├── exam.py
│   ├── stats.py
│   ├── admin.py
│   ├── feedback.py
│   ├── contributions.py
│   ├── errors_favorites.py
│   └── propose.py
└── data/
    ├── mock_data.py    ← questions et structure des cours
    └── academy.db      ← base de données SQLite (générée automatiquement)
```

---

## 1. Développement local (Windows / Mac / Linux)

### Prérequis
- Python 3.11 ou supérieur : https://python.org/downloads
- Git : https://git-scm.com

### Étapes

```bash
# Cloner le projet (ou copier le dossier telegram-bot/)
git clone <url-du-repo>
cd telegram-bot

# Installer les dépendances
pip install -r requirements.txt

# Créer le fichier .env à partir du modèle
cp .env.example .env
# Ouvrir .env et mettre votre TOKEN

# Lancer le bot
python main.py
```

Le bot tourne maintenant sur votre machine. Appuyez sur Ctrl+C pour l'arrêter.

---

## 2. Railway (recommandé pour débutants)

### Pourquoi Railway ?
- Interface simple, pas de terminal requis
- Déploiement automatique depuis GitHub
- Plan gratuit disponible (~5$/mois pour usage régulier)
- Redémarrage automatique si le bot plante
- Logs accessibles en ligne

### Étapes de déploiement sur Railway

1. Créez un compte sur https://railway.app

2. Cliquez sur **New Project → Deploy from GitHub repo**

3. Connectez votre dépôt GitHub

4. Dans les paramètres du projet :
   - **Root Directory** : `telegram-bot`
   - Variables d'environnement → ajoutez :
     - `TELEGRAM_BOT_TOKEN` = votre token
     - `ADMIN_USERNAME` = votre username Telegram

5. Railway détecte automatiquement le `Dockerfile` et démarre le bot.

6. Pour voir les logs : cliquez sur votre service → onglet **Logs**

### Mettre à jour après une modification

```bash
# Sur votre machine, après avoir modifié le code :
git add .
git commit -m "ma modification"
git push
```

Railway redéploie automatiquement. Environ 1 minute.

---

## 3. VPS (Hetzner / DigitalOcean / OVH)

### Pourquoi un VPS ?
- Le moins cher sur le long terme (5€/mois suffit)
- Contrôle total
- Pas de limite de ressources
- Idéal pour plusieurs bots ou projets

### Prérequis
- Un VPS Ubuntu 22.04 (Hetzner CX11 à 4€/mois = parfait)
- Accès SSH

### Installation sur le VPS

```bash
# Connexion au VPS
ssh root@ADRESSE_IP_DU_VPS

# Mise à jour du système
apt update && apt upgrade -y

# Installation Python
apt install python3.11 python3-pip python3.11-venv git -y

# Cloner le projet
git clone <url-du-repo> /opt/albaji-bot
cd /opt/albaji-bot/telegram-bot

# Créer un environnement virtuel
python3.11 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt

# Créer le fichier .env
cp .env.example .env
nano .env   # ← remplissez TELEGRAM_BOT_TOKEN
```

### Lancer le bot comme service système (il redémarre automatiquement)

```bash
# Créer le fichier de service
cat > /etc/systemd/system/albaji-bot.service << 'EOF'
[Unit]
Description=Albaji Quizz Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/albaji-bot/telegram-bot
Environment=PATH=/opt/albaji-bot/telegram-bot/venv/bin
ExecStart=/opt/albaji-bot/telegram-bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Activer et démarrer le service
systemctl daemon-reload
systemctl enable albaji-bot
systemctl start albaji-bot

# Vérifier le statut
systemctl status albaji-bot

# Voir les logs en temps réel
journalctl -u albaji-bot -f
```

### Mettre à jour le bot sur le VPS

```bash
cd /opt/albaji-bot
git pull
systemctl restart albaji-bot
```

---

## 4. Docker (n'importe où : VPS, Railway, Fly.io...)

```bash
# Construire l'image
cd telegram-bot
docker build -t albaji-bot .

# Lancer le conteneur
docker run -d \
  --name albaji-bot \
  --restart always \
  -e TELEGRAM_BOT_TOKEN=votre_token \
  -e ADMIN_USERNAME=votre_username \
  -v $(pwd)/data:/app/data \
  albaji-bot
```

Le volume `-v $(pwd)/data:/app/data` préserve la base de données entre les redémarrages.

---

## 5. Modifier le bot

### Depuis Replit

1. Ouvrez le projet sur Replit
2. Modifiez les fichiers dans `telegram-bot/`
3. Le bot redémarre automatiquement (workflow "Telegram Bot")

### Depuis votre machine locale

1. Modifiez les fichiers dans `telegram-bot/`
2. Testez localement avec `python main.py`
3. Poussez sur GitHub : `git add . && git commit -m "..." && git push`
4. Railway redéploie automatiquement (ou faites `git pull` + `systemctl restart albaji-bot` sur le VPS)

### Fichiers à modifier selon ce que vous voulez changer

| Ce que vous voulez changer | Fichier à modifier |
|---|---|
| Questions / cours | `data/mock_data.py` |
| Claviers et boutons | `keyboards.py` |
| Commandes du bot | `handlers/` (le bon fichier) |
| Base de données | `database.py` |
| Logique d'examen | `handlers/exam.py` |
| Statistiques | `handlers/stats.py` |
| Admin | `handlers/admin.py` |
| Config générale | `.env` |

---

## 6. Migrer la base de données

La base de données est un fichier SQLite : `data/academy.db`

### Sauvegarder

```bash
cp data/academy.db data/academy_backup_$(date +%Y%m%d).db
```

### Migrer vers un autre serveur

```bash
# Copier le fichier via SCP
scp data/academy.db root@NOUVEAU_VPS:/opt/albaji-bot/telegram-bot/data/academy.db
```

---

## 7. Couche de données flexible (pour le futur)

Le fichier `database.py` centralise toutes les opérations sur les données. Pour changer de système de données, il suffit de réécrire uniquement ce fichier en gardant les mêmes noms de fonctions.

### Interface actuelle (SQLite)

Fonctions disponibles : `init_db()`, `get_user()`, `save_user()`, `save_exam_result()`, `get_user_errors()`, etc.

### Migrer vers Supabase / PostgreSQL plus tard

Installez `asyncpg` et réécrivez `database.py` avec les mêmes noms de fonctions — tout le reste du bot continue de fonctionner sans modification.

### Migrer vers Google Sheets (questions uniquement)

Modifiez `data/mock_data.py` pour qu'il lise depuis l'API Sheets au démarrage. `question_pool.py` continuera de fonctionner sans modification.

---

## 8. Comparatif des solutions d'hébergement

| | Replit | Railway | VPS (Hetzner) |
|---|---|---|---|
| **Coût mensuel** | ~10$ (plan requis) | ~5$ | ~4-6€ |
| **Facilité** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Fiabilité** | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Contrôle** | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Scalabilité** | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Déploiement** | Automatique | Automatique | Manuel (git pull) |
| **Logs** | Interface web | Interface web | Terminal |

### Ma recommandation selon votre profil

- **Débutant complet, veut du simple** → Railway
- **Veut le moins cher sur le long terme** → VPS Hetzner CX11
- **Veut rester sur Replit** → Replit (déjà configuré)
- **Veut le plus fiable et scalable** → VPS avec Docker

### Providers VPS recommandés (prix bas)

- **Hetzner** (Allemagne) : 4€/mois pour CX11 — le meilleur rapport qualité/prix
- **OVH** (France) : 5€/mois — option française
- **DigitalOcean** : 6$/mois — bonne documentation pour débutants

---

## 9. Checklist de migration depuis Replit

1. Exportez la base de données : `cp data/academy.db /tmp/academy_export.db`
2. Téléchargez le fichier via le gestionnaire de fichiers Replit
3. Configurez le nouveau serveur (Railway ou VPS)
4. Ajoutez les variables d'environnement (`TELEGRAM_BOT_TOKEN`, `ADMIN_USERNAME`)
5. Déposez `academy.db` dans le dossier `data/` du nouveau serveur
6. Lancez le bot avec `python main.py`
7. Vérifiez que le bot répond dans Telegram
8. Arrêtez le bot sur Replit (pour éviter deux instances en même temps)
