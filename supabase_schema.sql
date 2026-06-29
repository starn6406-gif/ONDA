-- ============================================================
--  ONDA Réclamations – Script SQL pour Supabase (PostgreSQL)
--  Exécutez ce script dans : Supabase → SQL Editor → New query
-- ============================================================

-- TABLE AGENTS
CREATE TABLE IF NOT EXISTS agents (
    id                  SERIAL PRIMARY KEY,
    nom                 VARCHAR(80)  NOT NULL,
    prenom              VARCHAR(80)  NOT NULL,
    email               VARCHAR(120) NOT NULL UNIQUE,
    code_agent          VARCHAR(50)  NOT NULL UNIQUE,
    mot_de_passe_hash   VARCHAR(256) NOT NULL,
    date_creation       TIMESTAMP DEFAULT NOW(),
    otp_code            VARCHAR(100),
    otp_expiry          TIMESTAMPTZ,
    is_admin            BOOLEAN NOT NULL DEFAULT FALSE
);

COMMENT ON TABLE agents IS 'Comptes des agents ONDA';
COMMENT ON COLUMN agents.code_agent IS 'Identifiant unique choisi par l agent (ex: AG001, MENARA2026)';
COMMENT ON COLUMN agents.is_admin IS 'true = administrateur, false = agent standard';

-- TABLE RECLAMATIONS
CREATE TABLE IF NOT EXISTS reclamations (
    id                  SERIAL PRIMARY KEY,
    numero_reclamation  VARCHAR(25)  NOT NULL UNIQUE,
    civilite            VARCHAR(10),
    nom_prenom          VARCHAR(120),
    email               VARCHAR(120),
    telephone           VARCHAR(30),
    date                VARCHAR(20),
    heure               VARCHAR(20),
    profil              VARCHAR(50),
    aeroport            VARCHAR(80),
    terminal            VARCHAR(40),
    zone                VARCHAR(80),
    type_reclamation    VARCHAR(120),
    remarques           TEXT,
    statut              VARCHAR(30) DEFAULT 'En attente'
                        CHECK (statut IN ('En attente', 'En cours', 'Résolue', 'Rejetée')),
    date_creation       TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE reclamations IS 'Réclamations des voyageurs';
COMMENT ON COLUMN reclamations.statut IS 'En attente | En cours | Résolue | Rejetée';

-- INDEX pour accélérer les recherches
CREATE INDEX IF NOT EXISTS idx_rec_statut    ON reclamations (statut);
CREATE INDEX IF NOT EXISTS idx_rec_aeroport  ON reclamations (aeroport);
CREATE INDEX IF NOT EXISTS idx_rec_date      ON reclamations (date_creation);
CREATE INDEX IF NOT EXISTS idx_agents_code   ON agents (code_agent);

-- ============================================================
--  MIGRATION (si la table agents existe déjà)
--  Exécutez ces lignes si vous avez déjà créé la table
--  pour agrandir otp_code et corriger le type de otp_expiry
-- ============================================================
ALTER TABLE agents ALTER COLUMN otp_code   TYPE VARCHAR(100);
ALTER TABLE agents ALTER COLUMN otp_expiry TYPE TIMESTAMPTZ;

-- ============================================================
--  ADMIN PAR DÉFAUT
--  Exécutez ce bloc APRÈS avoir installé l'application
--  pour créer le premier compte administrateur.
--  Modifiez le mot de passe immédiatement après la 1re connexion !
-- ============================================================
-- INSERT INTO agents (nom, prenom, email, code_agent, mot_de_passe_hash, is_admin)
-- VALUES (
--     'Admin', 'Super', 'admin@onda.ma', 'ADMIN',
--     -- Générez le hash avec Python : from werkzeug.security import generate_password_hash; print(generate_password_hash('Admin@2024'))
--     'pbkdf2:sha256:...votre_hash_ici...',
--     TRUE
-- );

-- ============================================================
--  ROW LEVEL SECURITY (optionnel mais recommandé en production)
-- ============================================================
-- ALTER TABLE agents       ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE reclamations ENABLE ROW LEVEL SECURITY;
