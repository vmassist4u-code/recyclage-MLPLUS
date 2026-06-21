import streamlit as st
import sqlite3
from datetime import datetime
# On importe ton catalogue de questions depuis ton fichier questions.py
from questions import CATALOGUE_QUESTIONS

# 1. Configuration graphique de la page (Le titre de l'onglet !)
st.set_page_config(page_title="Recyclage - Certification ML multi-produits", page_icon="🎓", layout="centered")

# --- FONCTION DE SÉCURITÉ POUR COMMUNIQUER AVEC LA BASE DE DONNÉES ---
def executer_requete(requete, parametres=(), modification=False):
    conn = sqlite3.connect("plateforme_tests.db")
    cursor = conn.cursor()
    cursor.execute(requete, parametres)
    if modification:
        conn.commit()
        resultat = None
    else:
        resultat = cursor.fetchall()
    conn.close()
    return resultat

# --- SÉCURITÉ : INITIALISATION AUTOMATIQUE DES TABLES ---
executer_requete("""
    CREATE TABLE IF NOT EXISTS utilisateurs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        identifiant TEXT UNIQUE,
        mot_de_passe TEXT,
        role TEXT
    )
""", modification=True)

executer_requete("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        theme TEXT,
        enonce TEXT,
        option_a TEXT,
        option_b TEXT,
        option_c TEXT,
        option_d TEXT,
        reponse_correcte TEXT
    )
""", modification=True)

# Insertion des deux comptes de test par défaut
executer_requete("INSERT OR IGNORE INTO utilisateurs (identifiant, mot_de_passe, role) VALUES (?, ?, ?)", ("collab@mutplus.be", "collab123", "conseiller"), modification=True)
executer_requete("INSERT OR IGNORE INTO utilisateurs (identifiant, mot_de_passe, role) VALUES (?, ?, ?)", ("manager@mutplus.be", "manager123", "manager"), modification=True)


# --- INJECTION AUTOMATIQUE DEPUIS TON FICHIER QUESTIONS.PY ---
# On regarde si la base de données contient déjà des questions
nb_questions_bdd = executer_requete("SELECT COUNT(*) FROM questions")[0][0]

# Si elle est vide (comme au premier démarrage sur le web), on injecte tout le fichier questions.py
if nb_questions_bdd == 0:
    for q in CATALOGUE_QUESTIONS:
        executer_requete("""
            INSERT INTO questions (theme, enonce, option_a, option_b, option_c, option_d, reponse_correcte)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            q["theme"],
            q["enonce"],
            q["options"][0], # Option A
            q["options"][1], # Option B
            q["options"][2], # Option C
            q["options"][3], # Option D
            q["correcte"]
        ), modification=True)


# --- SIGNATURE CRÉATEUR DISCRÈTE (Dans la barre latérale gauche) ---
st.sidebar.markdown("---")
st.sidebar.caption("⚙️ **Propriété intellectuelle**")
st.sidebar.caption("Application conçue et développée par [Ton Prénom / Ton Nom]")
st.sidebar.caption("© 2026 - Tous droits réservés")

# --- EN-TÊTE DU SITE ---
st.image("Logo ML MUTPLUS.be_.png", width=250)
st.title("🎓 Recyclage - Certification ML multi-produits")
st.subheader("La plateforme d'entraînement pour réussir vos examens Hôpital Plus & Avantages")

# 2. Création des trois grands onglets fonctionnels
onglet_connexion, onglet_quiz, onglet_stats = st.tabs([
    "🏠 Espace Connexion", 
    "📝 Examens Blancs par Matière", 
    "📊 Suivi Managers"
])

# Initialisation des variables de mémoire de session (Session State)
if "user_id" not in st.session_state:
    st.session_state.user_id = None
    st.session_state.user_email = ""
    st.session_state.user_role = ""

# ========================================================
# --- ONGLET 1 : CONNEXION & INSCRIPTION AUTONOME ---
# ========================================================
with onglet_connexion:
    if st.session_state.user_id is None:
        # Sous-onglets pour séparer proprement la connexion et l'inscription autonome
        mode_connexion, mode_inscription = st.tabs(["🔐 Se connecter", "✨ Créer un compte"])
        
        with mode_connexion:
            st.markdown("### Connexion à votre espace")
            email_saisi = st.text_input("Adresse email professionnelle", placeholder="collab@mutplus.be", key="login_email")
            password_saisi = st.text_input("Mot de passe", type="password", placeholder="••••••••", key="login_pass")
            
            if st.button("Se connecter", type="primary", key="btn_login"):
                user = executer_requete("SELECT id, identifiant, role FROM utilisateurs WHERE identifiant = ? AND mot_de_passe = ?", (email_saisi, password_saisi))
                if user:
                    st.session_state.user_id = user[0][0]
                    st.session_state.user_email = user[0][1]
                    st.session_state.user_role = user[0][2]
                    st.success(f"👋 Connexion réussie ! Rôle : {st.session_state.user_role}")
                    st.rerun()
                else:
                    st.error("❌ Identifiant ou mot de passe incorrect.")
                    
        with mode_inscription:
            st.markdown("### Inscription des collaborateurs")
            st.write("Créez vos accès en quelques secondes pour participer aux simulations.")
            
            nouvel_email = st.text_input("Votre adresse email professionnelle", placeholder="prenom.nom@mutplus.be", key="sign_email")
            nouveau_pass = st.text_input("Choisissez un mot de passe", type="password", placeholder="••••••••", key="sign_pass")
            confirmation_pass = st.text_input("Confirmez votre mot de passe", type="password", placeholder="••••••••", key="sign_confirm")
            
            if st.button("Valider mon inscription 🚀", key="btn_signin", use_container_width=True):
                if nouvel_email.strip() == "" or nouveau_pass.strip() == "":
                    st.error("⚠️ Veuillez remplir tous les champs du formulaire.")
                elif nouveau_pass != confirmation_pass:
                    st.error("❌ Les deux mots de passe saisis ne correspondent pas.")
                elif not nouvel_email.strip().lower().endswith("@mutplus.be"):
                    st.warning("⚠️ Sécurité : Seules les adresses emails se terminant par **@mutplus.be** sont autorisées.")
                else:
                    try:
                        # Inscription par défaut en tant que "conseiller"
                        executer_requete(
                            "INSERT INTO utilisateurs (identifiant, mot_de_passe, role) VALUES (?, ?, ?)",
                            (nouvel_email.strip().lower(), nouveau_pass, "conseiller"),
                            modification=True
                        )
                        st.success("🎉 Inscription validée ! Vous pouvez maintenant cliquer sur l'onglet '🔐 Se connecter' juste au-dessus.")
                    except sqlite3.IntegrityError:
                        st.error("❌ Cette adresse email possède déjà un compte sur la plateforme.")
    else:
        st.markdown(f"### 🎉 Session active : **{st.session_state.user_email}**")
        st.info(f"Statut actuel : **{st.session_state.user_role}**")
        if st.button("Se déconnecter"):
            st.session_state.user_id = None
            st.session_state.user_role = ""
            st.rerun()

# ========================================================
# --- ONGLET 2 : QUIZ PAR MATIÈRE DYNAMIQUE ---
# ========================================================
with onglet_quiz:
    st.markdown("### 📝 Simulateur d'Examen Interne")
    
    if st.session_state.user_id is None:
        st.warning("⚠️ Veuillez vous connecter dans le premier onglet pour débloquer les examens.")
    else:
        choix_matiere = st.selectbox(
            "Quelle matière souhaitez-vous évaluer aujourd'hui ?",
            ["Brochure 2026 - Avantages", "Denta+ (Dentaire)", "Hospitalisation & Transport"]
        )
        
        st.divider()
        
        # On extrait les questions depuis la base de données selon le thème choisi
        questions_chargees = executer_requete(
            "SELECT id, enonce, option_a, option_b, option_c, option_d, reponse_correcte FROM questions WHERE theme = ?", 
            (choix_matiere,)
        )
        
        if not questions_chargees:
            st.info("Aucune question n'est configurée dans la base de données pour cette matière.")
        else:
            st.write(f"✍️ **Votre examen contient {len(questions_chargees)} questions de niveau expert.**")
            
            reponses_conseiller = {}
            
            for idx, q in enumerate(questions_chargees):
                q_id, q_enonce, opt_a, opt_b, opt_c, opt_d, q_vraie = q
                
                st.markdown(f"**Question {idx + 1} :** {q_enonce}")
                liste_choix = [opt_a, opt_b, opt_c, opt_d]
                
                reponses_conseiller[q_id] = st.radio("Sélectionnez la bonne réponse :", liste_choix, index=None, key=f"mat_{q_id}")
                st.write("")
            
            st.divider()
            
            if st.button("Valider et soumettre mes réponses", type="primary"):
                justes = 0
                total_q = len(questions_chargees)
                
                for q in questions_chargees:
                    q_id, _, _, _, _, _, q_vraie = q
                    choix_user = reponses_conseiller[q_id]
                    
                    # On vérifie si la réponse commence par la bonne lettre (A, B, C ou D)
                    if choix_user and choix_user.startswith(q_vraie):
                        justes += 1
                
                score_pourcentage = int((justes / total_q) * 100)
                
                # Sauvegarde immédiate du score de l'employé
                executer_requete(
                    "INSERT INTO resultats (utilisateur_id, theme, score, date_test) VALUES (?, ?, ?, ?)",
                    (st.session_state.user_id, choix_matiere, score_pourcentage, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    modification=True
                )
                
                if score_pourcentage >= 60:
                    st.success(f"🎉 Examen réussi ! Score final : **{score_pourcentage}%** ({justes}/{total_q}). Le niveau requis est atteint.")
                else:
                    st.error(f"❌ Examen non validé. Score final : **{score_pourcentage}%** ({justes}/{total_q}). Le seuil de réussite est fixé à 60%. Réessayez !")

# ========================================================
# --- ONGLET 3 : STATISTIQUES MANAGEMENT ---
# ========================================================
with onglet_stats:
    st.markdown("### 📊 Tableau de bord de l'agence")
    
    if st.session_state.user_id is None or st.session_state.user_role != "manager":
        st.warning("🔒 Accès restreint aux seuls profils de direction et managers d'équipe.")
    else:
        # On essaie de récupérer l'historique global
        try:
            scores_data = executer_requete("SELECT score FROM resultats")
        except sqlite3.OperationalError:
            # Si aucun test n'a encore été soumis, la table 'resultats' n'existe pas encore
            scores_data = []
        
        if scores_data:
            liste_notes = [n[0] for n in scores_data]
            moyenne_generale = int(sum(liste_notes) / len(liste_notes))
            reussites = sum(1 for n in liste_notes if n >= 60)
            taux = int((reussites / len(liste_notes)) * 100)
            simulations = len(liste_notes)
        else:
            moyenne_generale, taux, simulations = 0, 0, 0

        c1, c2, c3 = st.columns(3)
        c1.metric("Moyenne générale", f"{moyenne_generale} %")
        c2.metric("Taux d'obtention", f"{taux} %")
        c3.metric("Simulations passées", f"{simulations}")
        
        st.markdown("#### 📜 Historique détaillé des certifications")
        
        logs = []
        try:
            logs = executer_requete("""
                SELECT u.identifiant, r.theme, r.score, r.date_test 
                FROM resultats r 
                JOIN utilisateurs u ON r.utilisateur_id = u.id
                ORDER BY r.date_test DESC LIMIT 10
            """)
        except sqlite3.OperationalError:
            pass
            
        if logs:
            for log in logs:
                pastille = "🟢" if log[2] >= 60 else "🔴"
                st.write(f"{pastille} **{log[0]}** — Note : {log[2]}% sur *{log[1]}* (le {log[3]})")
        else:
            st.info("Aucun résultat enregistré dans la base de données pour le moment.")