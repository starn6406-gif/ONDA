from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from supabase import create_client, Client
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from datetime import datetime, timedelta, timezone
import random
import string
import secrets
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'onda_secret_key_2024')

# ─── SUPABASE ─────────────────────────────────────────────────────────────────
SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY', '')

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "❌ Les variables SUPABASE_URL et SUPABASE_KEY sont requises. "
        "Ajoutez-les dans votre fichier .env"
    )

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ─── SERVER_NAME pour url_for(_external=True) ─────────────────────────────────
# Sans ça, Flask génère 127.0.0.1 dans les liens email → inaccessible depuis téléphone
_server_name = os.environ.get('SERVER_NAME')  # ex: 192.168.1.45:5000
if _server_name:
    app.config['SERVER_NAME']              = _server_name
    app.config['PREFERRED_URL_SCHEME']     = os.environ.get('URL_SCHEME', 'http')

# ─── FLASK-MAIL  (copié exactement du projet fonctionnel) ─────────────────────
def _env_bool(name, default=False):
    val = os.environ.get(name)
    if val is None:
        return default
    return val.strip().lower() in ('1', 'true', 'yes', 'on')

app.config['MAIL_SERVER']         = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT']           = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS']        = _env_bool('MAIL_USE_TLS', True)
app.config['MAIL_USE_SSL']        = _env_bool('MAIL_USE_SSL', False)
app.config['MAIL_USERNAME']       = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD']       = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', os.environ.get('MAIL_USERNAME'))

mail = Mail(app)


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS SUPABASE
# ══════════════════════════════════════════════════════════════════════════════

def _agent_by_code(code_agent):
    """Retourne un agent dict ou None."""
    res = supabase.table('agents').select('*').eq('code_agent', code_agent).limit(1).execute()
    return res.data[0] if res.data else None


def _agent_by_email(email):
    res = supabase.table('agents').select('*').eq('email', email).limit(1).execute()
    return res.data[0] if res.data else None


def _agent_by_id(agent_id):
    res = supabase.table('agents').select('*').eq('id', agent_id).limit(1).execute()
    return res.data[0] if res.data else None


def _reclamation_by_id(rec_id):
    res = supabase.table('reclamations').select('*').eq('id', rec_id).limit(1).execute()
    return res.data[0] if res.data else None


def gen_numero():
    prefix = datetime.utcnow().strftime('%Y%m')
    suffix = ''.join(random.choices(string.digits, k=5))
    return f"REC-{prefix}-{suffix}"


# ══════════════════════════════════════════════════════════════════════════════
# TRADUCTIONS
# ══════════════════════════════════════════════════════════════════════════════

TRANSLATIONS = {
    'fr': {
        'welcome': 'Bienvenue',
        'portal_desc': 'Portail de gestion des réclamations des passagers',
        'espace_voyageur': 'Espace Voyageur',
        'espace_agent': 'Espace Agent',
        'connexion_agent': 'Connexion Agent',
        'inscription_agent': 'Créer un compte Agent',
        'code_agent': 'Code Agent',
        'mot_de_passe': 'Mot de passe',
        'confirmation_mdp': 'Confirmation du mot de passe',
        'nom': 'Nom',
        'prenom': 'Prénom',
        'email': 'Email',
        'se_connecter': 'Se connecter',
        'sinscrire': "S'inscrire",
        'mdp_oublie': 'Mot de passe oublié ?',
        'dashboard': 'Tableau de bord',
        'reclamations': 'Réclamations',
        'deconnexion': 'Déconnexion',
        'total': 'Total',
        'en_attente': 'En attente',
        'en_cours': 'En cours',
        'resolue': 'Résolue',
        'rejetee': 'Rejetée',
        'numero': 'N°',
        'nom_label': 'Nom',
        'email_label': 'Email',
        'telephone': 'Téléphone',
        'aeroport': 'Aéroport',
        'terminal': 'Terminal',
        'zone': 'Zone',
        'type': 'Type',
        'date': 'Date',
        'statut': 'Statut',
        'actions': 'Actions',
        'voir': 'Voir',
        'recherche': 'Rechercher…',
        'filtrer_statut': 'Filtrer par statut',
        'tous': 'Tous',
        'reset_code': 'Réinitialiser le mot de passe',
        'enter_email': 'Entrez votre email',
        'enter_otp': 'Code OTP reçu par email',
        'new_password': 'Nouveau mot de passe',
        'envoyer_otp': 'Envoyer le code',
        'valider_otp': 'Valider le code',
        'changer_mdp': 'Changer le mot de passe',
        'bonjour': 'Bonjour',
        'detail_reclamation': 'Détail de la réclamation',
        'changer_statut': 'Changer le statut',
        'fermer': 'Fermer',
        'mettre_a_jour': 'Mettre à jour',
        'accueil': 'Accueil',
        'back_to_home': "Retour à l\'accueil",
        'back_to_login': 'Retour à la connexion',
        'already_account': 'Déjà un compte ? Se connecter',
        'manage_claims': 'Gérez et suivez toutes les réclamations',
        'reset': 'Réinitialiser',
        'no_claims_found': 'Aucune réclamation trouvée',
        'overview_claims': "Vue d\'ensemble des réclamations",
        'recent_claims': 'Réclamations récentes',
        'view_all': 'Voir tout',
        'return': 'Retour',
        'passenger_info': 'Informations Voyageur',
        'flight_info': 'Informations Vol',
        'claim_details': 'Détail de la Réclamation',
        'created_on': 'Créée le',
        'remarks': 'Remarques',
        'current_status': 'Statut actuel',
        'submit_complaint': 'Soumettre la réclamation',
        'drop_complaint_below': 'Déposez votre réclamation ci-dessous',
        'civilite': 'Civilité',
        'full_name': 'Nom et Prénom',
        'incident_date': "Date de l\'incident",
        'time': 'Heure',
        'you_are': 'Vous êtes',
        'traveler': 'Voyageur',
        'companion': 'Accompagnateur',
        'attendant': 'Attendant',
        'select_option': 'Choisir…',
        'select_airport': 'Sélectionner…',
        'select_terminal': 'Sélectionner…',
        'select_zone': 'Sélectionner…',
        'submit_desc': 'Décrivez votre réclamation en détail…',
        'select_type': 'Choisir le type de réclamation',
        'miss': 'Mlle',
        'mrs': 'Mme',
        'mr': 'M.',
        'category_flight': 'Types de réclamations',
        'category_baggage': 'Bagages',
        'category_staff': 'Personnel et services',
        'category_security': 'Sécurité et contrôle',
        'category_facilities': "Installations de l'aéroport",
        'category_digital': 'Services numériques',
        'category_passenger': 'Services aux passagers',
        'category_assistance': 'Assistance spéciale',
        'category_shops': 'Restaurants et commerces',
        'category_other': 'Autres réclamations',
        'claim_flight_delay': 'Retard de vol',
        'claim_flight_cancel': 'Annulation de vol',
        'claim_flight_schedule': "Modification de l'horaire du vol",
        'claim_gate_change': "Changement de porte d'embarquement",
        'claim_booking_loss': 'Perte de réservation',
        'claim_denied_boarding': "Refus d'embarquement",
        'claim_overbooking': 'Surbooking',
        'claim_lost_bag': 'Perte de bagage',
        'claim_bag_delay': 'Retard de livraison des bagages',
        'claim_bag_damage': 'Bagage endommagé',
        'claim_bag_theft': 'Vol du contenu du bagage',
        'claim_bag_delivery_error': 'Erreur de livraison des bagages',
        'claim_bag_not_found': 'Bagage non retrouvé',
        'claim_staff_behavior': 'Mauvais comportement du personnel',
        'claim_staff_professionalism': 'Manque de professionnalisme',
        'claim_staff_assistance': "Absence d'assistance",
        'claim_wait_time': "Temps d'attente excessif",
        'claim_wrong_info': 'Informations incorrectes',
        'claim_service_quality': 'Qualité de service insatisfaisante',
        'claim_security_wait': 'Longue attente au contrôle de sécurité',
        'claim_security_loss': "Perte d'objet lors du contrôle",
        'claim_security_treatment': 'Traitement inapproprié pendant le contrôle',
        'claim_doc_check': 'Problème de vérification des documents',
        'claim_cleanliness': 'Manque de propreté',
        'claim_toilets': 'Toilettes non propres',
        'claim_elevator': "Panne d'ascenseur",
        'claim_escalator': "Panne d'escalator",
        'claim_seats': 'Manque de places assises',
        'claim_ac': 'Climatisation défaillante',
        'claim_lighting': 'Éclairage insuffisant',
        'claim_login_issue': 'Problème de connexion au compte',
        'claim_website_issue': 'Dysfonctionnement du site web',
        'claim_online_booking_error': 'Erreur de réservation en ligne',
        'claim_payment_issue': 'Problème de paiement électronique',
        'claim_no_notifications': 'Non-réception des notifications',
        'claim_wifi': 'Problème de connexion Wi-Fi',
        'claim_charging_station': 'Problème de borne de recharge',
        'claim_parking_issue': 'Problème de stationnement',
        'claim_transport_access': "Difficulté d'accès au transport",
        'claim_high_prices': 'Prix excessifs des services',
        'claim_wheelchair_absence': 'Absence de fauteuil roulant',
        'claim_special_assistance_delay': "Retard de l'assistance spéciale",
        'claim_mobility_access': "Difficulté d'accès pour les personnes à mobilité réduite",
        'claim_assistance_quality': "Service d'assistance insatisfaisant",
        'claim_food_quality': 'Mauvaise qualité des produits',
        'claim_food_price': 'Prix élevés',
        'claim_food_delay': 'Retard de service',
        'claim_food_welcome': 'Mauvais accueil',
        'claim_refund': 'Demande de remboursement',
        'claim_compensation': "Demande d'indemnisation",
        'claim_document_loss': 'Perte de document',
        'claim_lost_item': 'Objet perdu',
        'claim_suggestion': "Suggestion d'amélioration",
        'claim_other': 'Autre réclamation',
        'zone_checkin': 'Enregistrement',
        'zone_boarding': 'Embarquement',
        'zone_arrival': 'Arrivée',
        'zone_baggage': 'Bagages',
        'zone_parking': 'Parking',
        'zone_commerce': 'Commerces',
        'zone_other': 'Autre',
        'agent_code_info_title': 'Code Agent',
        'agent_code_info_text': 'Choisissez librement votre identifiant unique.',
        'agent_code_examples': 'Exemples : AG001 · ESSAOUIRA01 · NADA2026 · AGENT_MENARA',
        'unique_id_placeholder': 'Votre identifiant unique',
        'no_account': 'Pas encore de compte ?',
        'placeholder_otp': '------',
        'placeholder_code_agent': 'Ex: AG001, MENARA2026…',
        'placeholder_password': '••••••••',
        'placeholder_username': 'Ex: prenom.nom',
        'user_name': "Nom d\'utilisateur",
        'password': 'Mot de passe',
        'logout': 'Déconnexion',
        'profil': 'Profil',
        'login': 'Connexion',
        'register': "S'inscrire",
        'forgot_password_label': 'Mot de passe oublié ?',
        'submit_login': 'Se connecter',
    },
    'en': {
        'welcome': 'Welcome',
        'portal_desc': 'Passenger complaint management portal',
        'espace_voyageur': 'Passenger Space',
        'espace_agent': 'Agent Space',
        'connexion_agent': 'Agent Login',
        'inscription_agent': 'Create Agent Account',
        'code_agent': 'Agent Code',
        'mot_de_passe': 'Password',
        'confirmation_mdp': 'Confirm Password',
        'nom': 'Last Name',
        'prenom': 'First Name',
        'email': 'Email',
        'se_connecter': 'Sign In',
        'sinscrire': 'Register',
        'mdp_oublie': 'Forgot password?',
        'dashboard': 'Dashboard',
        'reclamations': 'Complaints',
        'deconnexion': 'Logout',
        'total': 'Total',
        'en_attente': 'Pending',
        'en_cours': 'In Progress',
        'resolue': 'Resolved',
        'rejetee': 'Rejected',
        'numero': 'No.',
        'nom_label': 'Name',
        'email_label': 'Email',
        'telephone': 'Phone',
        'aeroport': 'Airport',
        'terminal': 'Terminal',
        'zone': 'Zone',
        'type': 'Type',
        'date': 'Date',
        'statut': 'Status',
        'actions': 'Actions',
        'voir': 'View',
        'recherche': 'Search…',
        'filtrer_statut': 'Filter by status',
        'tous': 'All',
        'reset_code': 'Reset Password',
        'enter_email': 'Enter your email',
        'enter_otp': 'OTP code received by email',
        'new_password': 'New password',
        'envoyer_otp': 'Send code',
        'valider_otp': 'Validate code',
        'changer_mdp': 'Change password',
        'bonjour': 'Hello',
        'detail_reclamation': 'Complaint Detail',
        'changer_statut': 'Change Status',
        'fermer': 'Close',
        'mettre_a_jour': 'Update',
        'accueil': 'Home',
        'back_to_home': 'Back to home',
        'back_to_login': 'Back to login',
        'already_account': 'Already have an account? Sign in',
        'manage_claims': 'Manage and track all complaints',
        'reset': 'Reset',
        'no_claims_found': 'No complaints found',
        'overview_claims': 'Overview of complaints',
        'recent_claims': 'Recent complaints',
        'view_all': 'View all',
        'return': 'Back',
        'passenger_info': 'Passenger Information',
        'flight_info': 'Flight Information',
        'claim_details': 'Complaint Details',
        'created_on': 'Created on',
        'remarks': 'Remarks',
        'current_status': 'Current status',
        'submit_complaint': 'Submit complaint',
        'drop_complaint_below': 'Submit your complaint below',
        'civilite': 'Title',
        'full_name': 'Full name',
        'incident_date': 'Incident date',
        'time': 'Time',
        'you_are': 'You are',
        'traveler': 'Traveler',
        'companion': 'Companion',
        'attendant': 'Attendant',
        'select_option': 'Choose…',
        'select_airport': 'Select…',
        'select_terminal': 'Select…',
        'select_zone': 'Select…',
        'submit_desc': 'Describe your complaint in detail…',
        'select_type': 'Choose the complaint type',
        'miss': 'Miss',
        'mrs': 'Mrs',
        'mr': 'Mr',
        'category_flight': 'Flight issues',
        'category_baggage': 'Baggage',
        'category_staff': 'Staff and services',
        'category_security': 'Security and screening',
        'category_facilities': 'Airport facilities',
        'category_digital': 'Digital services',
        'category_passenger': 'Passenger services',
        'category_assistance': 'Special assistance',
        'category_shops': 'Restaurants and shops',
        'category_other': 'Other complaints',
        'claim_flight_delay': 'Flight delay',
        'claim_flight_cancel': 'Flight cancellation',
        'claim_flight_schedule': 'Flight schedule change',
        'claim_gate_change': 'Boarding gate change',
        'claim_booking_loss': 'Booking loss',
        'claim_denied_boarding': 'Denied boarding',
        'claim_overbooking': 'Overbooking',
        'claim_lost_bag': 'Lost baggage',
        'claim_bag_delay': 'Baggage delivery delay',
        'claim_bag_damage': 'Damaged baggage',
        'claim_bag_theft': 'Missing contents from baggage',
        'claim_bag_delivery_error': 'Baggage delivery error',
        'claim_bag_not_found': 'Baggage not found',
        'claim_staff_behavior': 'Bad staff behavior',
        'claim_staff_professionalism': 'Lack of professionalism',
        'claim_staff_assistance': 'Lack of assistance',
        'claim_wait_time': 'Excessive waiting time',
        'claim_wrong_info': 'Incorrect information',
        'claim_service_quality': 'Unsatisfactory service quality',
        'claim_security_wait': 'Long wait at security control',
        'claim_security_loss': 'Lost item during screening',
        'claim_security_treatment': 'Inappropriate handling during screening',
        'claim_doc_check': 'Document verification issue',
        'claim_cleanliness': 'Lack of cleanliness',
        'claim_toilets': 'Dirty restrooms',
        'claim_elevator': 'Elevator outage',
        'claim_escalator': 'Escalator outage',
        'claim_seats': 'Lack of seating',
        'claim_ac': 'Faulty air conditioning',
        'claim_lighting': 'Insufficient lighting',
        'claim_login_issue': 'Account login issue',
        'claim_website_issue': 'Website malfunction',
        'claim_online_booking_error': 'Online booking error',
        'claim_payment_issue': 'Electronic payment issue',
        'claim_no_notifications': 'Missing notifications',
        'claim_wifi': 'Wi-Fi connection issue',
        'claim_charging_station': 'Charging station issue',
        'claim_parking_issue': 'Parking issue',
        'claim_transport_access': 'Difficulty accessing transport',
        'claim_high_prices': 'Excessive service prices',
        'claim_wheelchair_absence': 'Missing wheelchair',
        'claim_special_assistance_delay': 'Delay in special assistance',
        'claim_mobility_access': 'Difficulty accessing for people with reduced mobility',
        'claim_assistance_quality': 'Unsatisfactory assistance service',
        'claim_food_quality': 'Poor product quality',
        'claim_food_price': 'High prices',
        'claim_food_delay': 'Service delay',
        'claim_food_welcome': 'Poor reception',
        'claim_refund': 'Refund request',
        'claim_compensation': 'Compensation request',
        'claim_document_loss': 'Lost document',
        'claim_lost_item': 'Lost item',
        'claim_suggestion': 'Improvement suggestion',
        'claim_other': 'Other complaint',
        'zone_checkin': 'Check-in',
        'zone_boarding': 'Boarding',
        'zone_arrival': 'Arrival',
        'zone_baggage': 'Baggage',
        'zone_parking': 'Parking',
        'zone_commerce': 'Shops',
        'zone_other': 'Other',
        'agent_code_info_title': 'Agent Code',
        'agent_code_info_text': 'Choose your unique identifier freely.',
        'agent_code_examples': 'Examples: AG001 · ESSAOUIRA01 · NADA2026 · AGENT_MENARA',
        'unique_id_placeholder': 'Your unique identifier',
        'no_account': 'No account yet?',
        'placeholder_otp': '------',
        'placeholder_code_agent': 'Ex: AG001, MENARA2026…',
        'placeholder_password': '••••••••',
        'placeholder_username': 'Ex: first.last',
        'user_name': 'Username',
        'password': 'Password',
        'logout': 'Logout',
        'profil': 'Profile',
        'login': 'Login',
        'register': 'Register',
        'forgot_password_label': 'Forgot password?',
        'submit_login': 'Sign in',
    },
    'ar': {
        'welcome': 'مرحباً',
        'portal_desc': 'بوابة إدارة شكاوى المسافرين',
        'espace_voyageur': 'فضاء المسافر',
        'espace_agent': 'فضاء الوكيل',
        'connexion_agent': 'تسجيل دخول الوكيل',
        'inscription_agent': 'إنشاء حساب وكيل',
        'code_agent': 'رمز الوكيل',
        'mot_de_passe': 'كلمة المرور',
        'confirmation_mdp': 'تأكيد كلمة المرور',
        'nom': 'الاسم العائلي',
        'prenom': 'الاسم الشخصي',
        'email': 'البريد الإلكتروني',
        'se_connecter': 'تسجيل الدخول',
        'sinscrire': 'التسجيل',
        'mdp_oublie': 'نسيت كلمة المرور؟',
        'dashboard': 'لوحة التحكم',
        'reclamations': 'الشكاوى',
        'deconnexion': 'تسجيل الخروج',
        'total': 'الإجمالي',
        'en_attente': 'في الانتظار',
        'en_cours': 'قيد المعالجة',
        'resolue': 'محلول',
        'rejetee': 'مرفوض',
        'numero': 'رقم',
        'nom_label': 'الاسم',
        'email_label': 'البريد',
        'telephone': 'الهاتف',
        'aeroport': 'المطار',
        'terminal': 'الطرفية',
        'zone': 'المنطقة',
        'type': 'النوع',
        'date': 'التاريخ',
        'statut': 'الحالة',
        'actions': 'إجراءات',
        'voir': 'عرض',
        'recherche': 'بحث…',
        'filtrer_statut': 'تصفية حسب الحالة',
        'tous': 'الكل',
        'reset_code': 'إعادة تعيين كلمة المرور',
        'enter_email': 'أدخل بريدك الإلكتروني',
        'enter_otp': 'رمز OTP المستلم عبر البريد',
        'new_password': 'كلمة المرور الجديدة',
        'envoyer_otp': 'إرسال الرمز',
        'valider_otp': 'التحقق من الرمز',
        'changer_mdp': 'تغيير كلمة المرور',
        'bonjour': 'مرحباً',
        'detail_reclamation': 'تفاصيل الشكوى',
        'changer_statut': 'تغيير الحالة',
        'fermer': 'إغلاق',
        'mettre_a_jour': 'تحديث',
        'accueil': 'الرئيسية',
        'back_to_home': 'العودة إلى الرئيسية',
        'back_to_login': 'العودة إلى تسجيل الدخول',
        'already_account': 'هل لديك حساب بالفعل؟ تسجيل الدخول',
        'manage_claims': 'إدارة ومتابعة جميع الشكاوى',
        'reset': 'إعادة تعيين',
        'no_claims_found': 'لا توجد شكاوى',
        'overview_claims': 'نظرة عامة على الشكاوى',
        'recent_claims': 'الشكاوى الأخيرة',
        'view_all': 'عرض الكل',
        'return': 'رجوع',
        'passenger_info': 'معلومات المسافر',
        'flight_info': 'معلومات الرحلة',
        'claim_details': 'تفاصيل الشكوى',
        'created_on': 'تم إنشاؤها في',
        'remarks': 'ملاحظات',
        'current_status': 'الحالة الحالية',
        'submit_complaint': 'إرسال الشكوى',
        'drop_complaint_below': 'أرسل شكواك أدناه',
        'civilite': 'اللقب',
        'full_name': 'الاسم الكامل',
        'incident_date': 'تاريخ الحادث',
        'time': 'الوقت',
        'you_are': 'أنت',
        'traveler': 'مسافر',
        'companion': 'مرافق',
        'attendant': 'مُنتظر',
        'select_option': 'اختر…',
        'select_airport': 'اختر…',
        'select_terminal': 'اختر…',
        'select_zone': 'اختر…',
        'submit_desc': 'صف شكواك بالتفصيل…',
        'select_type': 'اختر نوع الشكوى',
        'miss': 'آنسة',
        'mrs': 'سيدة',
        'mr': 'سيدي',
        'category_flight': 'أنواع الشكاوى',
        'category_baggage': 'الأمتعة',
        'category_staff': 'الموظفون والخدمات',
        'category_security': 'الأمن والرقابة',
        'category_facilities': 'مرافق المطار',
        'category_digital': 'الخدمات الرقمية',
        'category_passenger': 'خدمات المسافرين',
        'category_assistance': 'المساعدة الخاصة',
        'category_shops': 'المطاعم والمتاجر',
        'category_other': 'شكاوى أخرى',
        'claim_flight_delay': 'تأخر الرحلة',
        'claim_flight_cancel': 'إلغاء الرحلة',
        'claim_flight_schedule': 'تعديل جدول الرحلة',
        'claim_gate_change': 'تغيير بوابة الصعود',
        'claim_booking_loss': 'فقدان الحجز',
        'claim_denied_boarding': 'رفض الصعود',
        'claim_overbooking': 'الحجز الزائد',
        'claim_lost_bag': 'فقدان الحقائب',
        'claim_bag_delay': 'تأخر تسليم الحقائب',
        'claim_bag_damage': 'أمتعة تالفة',
        'claim_bag_theft': 'سرقة محتويات الحقيبة',
        'claim_bag_delivery_error': 'خطأ في تسليم الحقائب',
        'claim_bag_not_found': 'عدم العثور على الحقيبة',
        'claim_staff_behavior': 'سوء سلوك الموظفين',
        'claim_staff_professionalism': 'نقص الاحترافية',
        'claim_staff_assistance': 'غياب المساعدة',
        'claim_wait_time': 'طول وقت الانتظار',
        'claim_wrong_info': 'معلومات غير صحيحة',
        'claim_service_quality': 'ضعف جودة الخدمة',
        'claim_security_wait': 'طوابير طويلة في مراقبة الأمن',
        'claim_security_loss': 'فقدان شيء أثناء الفحص',
        'claim_security_treatment': 'معاملة غير مناسبة أثناء الفحص',
        'claim_doc_check': 'مشكلة في التحقق من الوثائق',
        'claim_cleanliness': 'نقص النظافة',
        'claim_toilets': 'دورات مياه غير نظيفة',
        'claim_elevator': 'تعطل المصعد',
        'claim_escalator': 'تعطل السلالم المتحركة',
        'claim_seats': 'نقص المقاعد',
        'claim_ac': 'عطل التكييف',
        'claim_lighting': 'إضاءة غير كافية',
        'claim_login_issue': 'مشكلة تسجيل الدخول للحساب',
        'claim_website_issue': 'خلل في الموقع الإلكتروني',
        'claim_online_booking_error': 'خطأ في الحجز عبر الإنترنت',
        'claim_payment_issue': 'مشكلة في الدفع الإلكتروني',
        'claim_no_notifications': 'عدم استلام الإشعارات',
        'claim_wifi': 'مشكلة في الاتصال بالواي فاي',
        'claim_charging_station': 'مشكلة في محطة الشحن',
        'claim_parking_issue': 'مشكلة في مواقف السيارات',
        'claim_transport_access': 'صعوبة الوصول إلى النقل',
        'claim_high_prices': 'أسعار خدمات مرتفعة جدًا',
        'claim_wheelchair_absence': 'غياب كرسي متحرك',
        'claim_special_assistance_delay': 'تأخر المساعدة الخاصة',
        'claim_mobility_access': 'صعوبة الوصول للأشخاص ذوي الإعاقة',
        'claim_assistance_quality': 'خدمة مساعدة غير مرضية',
        'claim_food_quality': 'جودة المنتجات سيئة',
        'claim_food_price': 'أسعار مرتفعة',
        'claim_food_delay': 'تأخر الخدمة',
        'claim_food_welcome': 'استقبال سيئ',
        'claim_refund': 'طلب استرداد',
        'claim_compensation': 'طلب تعويض',
        'claim_document_loss': 'فقدان وثيقة',
        'claim_lost_item': 'عنصر مفقود',
        'claim_suggestion': 'اقتراح تحسين',
        'claim_other': 'شكوى أخرى',
        'zone_checkin': 'التسجيل',
        'zone_boarding': 'الصعود',
        'zone_arrival': 'الوصول',
        'zone_baggage': 'الأمتعة',
        'zone_parking': 'موقف السيارات',
        'zone_commerce': 'المتاجر',
        'zone_other': 'أخرى',
        'agent_code_info_title': 'رمز الوكيل',
        'agent_code_info_text': 'اختر معرفك الفريد بحرية.',
        'agent_code_examples': 'أمثلة: AG001 · ESSAOUIRA01 · NADA2026 · AGENT_MENARA',
        'unique_id_placeholder': 'معرفك الفريد',
        'no_account': 'لا يوجد حساب بعد؟',
        'placeholder_otp': '------',
        'placeholder_code_agent': 'مثال: AG001, MENARA2026…',
        'placeholder_password': '••••••••',
        'placeholder_username': 'مثال: prenom.nom',
        'user_name': 'اسم المستخدم',
        'password': 'كلمة المرور',
        'logout': 'تسجيل الخروج',
        'profil': 'الملف الشخصي',
        'login': 'تسجيل الدخول',
        'register': 'التسجيل',
        'forgot_password_label': 'نسيت كلمة المرور؟',
        'submit_login': 'تسجيل الدخول',
    }
}


def t(key):
    lang = session.get('lang', 'fr')
    return TRANSLATIONS.get(lang, TRANSLATIONS['fr']).get(key, key)

app.jinja_env.globals.update(t=t)


# ── Token reset mot de passe — copié exactement du projet fonctionnel ─────────
_RESET_SALT    = 'onda-password-reset-salt'
_RESET_MAX_AGE = 3600  # 1 heure


def _generate_reset_token(agent_id):
    s = URLSafeTimedSerializer(app.secret_key)
    return s.dumps({'agent_id': str(agent_id)}, salt=_RESET_SALT)


def _verify_reset_token(token):
    s = URLSafeTimedSerializer(app.secret_key)
    try:
        data = s.loads(token, salt=_RESET_SALT, max_age=_RESET_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return data.get('agent_id')


def _send_reset_email(to_email, prenom, reset_url):
    """Envoie l'email de reset — lève une exception en cas d'échec SMTP."""
    subject = 'ONDA – Réinitialisation de votre mot de passe'

    text_body = (
        f"Bonjour {prenom},\n\n"
        "Vous avez demandé la réinitialisation de votre mot de passe sur "
        "l'intranet de l'Aéroport Essaouira-Mogador.\n\n"
        f"Cliquez sur le lien suivant pour choisir un nouveau mot de passe "
        f"(valable 1 heure) :\n{reset_url}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement "
        "cet email : votre mot de passe actuel reste inchangé.\n\n"
        "— Intranet ONDA Essaouira-Mogador"
    )

    html_body = f"""
    <div style="font-family:Arial,sans-serif;background:#0a1628;padding:32px;color:#f0f4ff;">
      <div style="max-width:480px;margin:0 auto;background:#0f2040;border:1px solid #1a56a0;border-radius:12px;overflow:hidden;">
        <div style="background:#007bff;height:6px;"></div>
        <div style="padding:28px;">
          <h2 style="margin:0 0 16px;color:#ffffff;">Réinitialisation de mot de passe</h2>
          <p>Bonjour <b>{prenom}</b>,</p>
          <p>Vous avez demandé la réinitialisation de votre mot de passe sur
             l'intranet de l'Aéroport Essaouira-Mogador.</p>
          <p style="text-align:center;margin:28px 0;">
            <a href="{reset_url}" style="background:#007bff;color:white;text-decoration:none;
               padding:12px 28px;border-radius:8px;font-weight:bold;display:inline-block;">
               Choisir un nouveau mot de passe
            </a>
          </p>
          <p style="font-size:13px;color:#a0aec0;">
            Ce lien est valable <b>1 heure</b>. Si vous n'êtes pas à l'origine de cette
            demande, ignorez cet email : votre mot de passe actuel reste inchangé.
          </p>
        </div>
      </div>
    </div>"""

    msg = Message(subject=subject, recipients=[to_email], body=text_body, html=html_body)
    mail.send(msg)


# ── Filtres Jinja2 pour les dates Supabase (ISO string → DD/MM/YYYY) ──────────

def format_date(value):
    """Convertit '2024-06-15T10:30:00+00:00' → '15/06/2024'."""
    try:
        if 'T' in str(value):
            return str(value)[:10].replace('-', '/')[::-1].replace('/', '-', 2)[::-1].replace('-', '/')
        return str(value)[:10]
    except Exception:
        return str(value)


def format_datetime(value):
    """Convertit '2024-06-15T10:30:00+00:00' → '15/06/2024 à 10:30'."""
    try:
        s = str(value)
        date_part = s[:10]  # YYYY-MM-DD
        time_part = s[11:16]  # HH:MM
        y, m, d = date_part.split('-')
        return f"{d}/{m}/{y} à {time_part}"
    except Exception:
        return str(value)


app.jinja_env.filters['format_date'] = format_date
app.jinja_env.filters['format_datetime'] = format_datetime


# ══════════════════════════════════════════════════════════════════════════════
# ROUTES LANGUE
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/lang/<code>')
def set_lang(code):
    if code in ('fr', 'en', 'ar'):
        session['lang'] = code
    return redirect(request.referrer or url_for('index'))


# ══════════════════════════════════════════════════════════════════════════════
# ACCUEIL
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return render_template('index.html')


# ══════════════════════════════════════════════════════════════════════════════
# ESPACE VOYAGEUR
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/voyageur', methods=['GET', 'POST'])
def voyageur():
    if request.method == 'POST':
        data = {
            'numero_reclamation': gen_numero(),
            'civilite':           request.form.get('civilite'),
            'nom_prenom':         request.form.get('nom_prenom'),
            'email':              request.form.get('email'),
            'telephone':          request.form.get('telephone'),
            'date':               request.form.get('date'),
            'heure':              request.form.get('heure'),
            'profil':             request.form.get('profil'),
            'aeroport':           request.form.get('aeroport'),
            'terminal':           request.form.get('terminal'),
            'zone':               request.form.get('zone'),
            'type_reclamation':   request.form.get('type_reclamation'),
            'remarques':          request.form.get('remarques'),
            'statut':             'En attente',
        }
        try:
            res = supabase.table('reclamations').insert(data).execute()
            numero = res.data[0]['numero_reclamation'] if res.data else data['numero_reclamation']
            flash('success:' + numero)
        except Exception as e:
            flash('error:Erreur lors de l\'enregistrement de la réclamation.')
        return redirect(url_for('index'))
    return render_template('voyageur.html')


# ══════════════════════════════════════════════════════════════════════════════
# AJOUT AGENT (réservé aux administrateurs)
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/agent/inscription')
def inscription_agent():
    flash('error:L\'inscription publique est désactivée. Contactez un administrateur.')
    return redirect(url_for('login_agent'))


@app.route('/agent/ajouter', methods=['GET', 'POST'])
def ajouter_agent():
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))
    if not session.get('agent_admin'):
        flash('error:Accès refusé. Seul un administrateur peut ajouter des agents.')
        return redirect(url_for('dashboard'))

    try:
        agents_res = supabase.table('agents').select('*').order('date_creation', desc=True).execute()
        agents = agents_res.data or []
    except Exception:
        agents = []

    if request.method == 'POST':
        nom         = request.form.get('nom', '').strip()
        prenom      = request.form.get('prenom', '').strip()
        email       = request.form.get('email', '').strip()
        code_agent  = request.form.get('code_agent', '').strip()
        mdp         = request.form.get('mot_de_passe', '')
        mdp_confirm = request.form.get('confirmation_mdp', '')
        is_admin    = request.form.get('is_admin') == '1'

        if not all([nom, prenom, email, code_agent, mdp, mdp_confirm]):
            flash('error:Tous les champs sont obligatoires.')
            return redirect(url_for('ajouter_agent'))

        if mdp != mdp_confirm:
            flash('error:Les mots de passe ne correspondent pas.')
            return redirect(url_for('ajouter_agent'))

        if _agent_by_code(code_agent):
            flash('error:Ce Code Agent est déjà utilisé. Choisissez-en un autre.')
            return redirect(url_for('ajouter_agent'))

        if _agent_by_email(email):
            flash('error:Cet email est déjà enregistré.')
            return redirect(url_for('ajouter_agent'))

        try:
            supabase.table('agents').insert({
                'nom':               nom,
                'prenom':            prenom,
                'email':             email,
                'code_agent':        code_agent,
                'mot_de_passe_hash': generate_password_hash(mdp),
                'is_admin':          is_admin,
            }).execute()
            role = 'administrateur' if is_admin else 'agent'
            flash(f'success:Compte {role} créé avec succès pour {prenom} {nom}.')
        except Exception as e:
            flash('error:Erreur lors de la création du compte.')
        return redirect(url_for('ajouter_agent'))

    return render_template('ajouter_agent.html', agents=agents, agent_nom=session.get('agent_nom'))


@app.route('/agent/<int:agent_id>/supprimer', methods=['POST'])
def supprimer_agent(agent_id):
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))
    if not session.get('agent_admin'):
        flash('error:Accès refusé. Seul un administrateur peut supprimer un agent.')
        return redirect(url_for('ajouter_agent'))
    if agent_id == session.get('agent_id'):
        flash('error:Vous ne pouvez pas supprimer votre propre compte.')
        return redirect(url_for('ajouter_agent'))
    try:
        supabase.table('agents').delete().eq('id', agent_id).execute()
        flash('success:Agent supprimé avec succès.')
    except Exception:
        flash('error:Erreur lors de la suppression de l\'agent.')
    return redirect(url_for('ajouter_agent'))


# ══════════════════════════════════════════════════════════════════════════════
# CONNEXION AGENT
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/agent/connexion', methods=['GET', 'POST'])
def login_agent():
    if request.method == 'POST':
        code_agent = request.form.get('code_agent', '').strip()
        mdp        = request.form.get('mot_de_passe', '')

        agent = _agent_by_code(code_agent)
        if agent and check_password_hash(agent['mot_de_passe_hash'], mdp):
            session['agent_id']        = agent['id']
            session['agent_nom']       = f"{agent['prenom']} {agent['nom']}"
            session['agent_code']      = agent['code_agent']
            session['agent_admin']     = agent.get('is_admin', False)
            # Point de référence pour les notifications : timestamp de connexion
            session['notif_last_seen'] = datetime.utcnow().isoformat()
            return redirect(url_for('dashboard'))

        flash('error:Code Agent ou mot de passe incorrect.')
    return render_template('login_agent.html')


@app.route('/agent/deconnexion')
def logout_agent():
    session.pop('agent_id',    None)
    session.pop('agent_nom',   None)
    session.pop('agent_code',  None)
    session.pop('agent_admin', None)
    return redirect(url_for('login_agent'))


# ══════════════════════════════════════════════════════════════════════════════
# MOT DE PASSE OUBLIÉ (OTP)
# ══════════════════════════════════════════════════════════════════════════════
# MOT DE PASSE OUBLIÉ — copié exactement du projet fonctionnel (itsdangerous)
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/agent/mot-de-passe-oublie', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip()
        agent = _agent_by_email(email)

        # Même logique que le projet fonctionnel :
        # on tente d'envoyer, si ça échoue on affiche une erreur explicite
        if agent and agent.get('email'):
            token     = _generate_reset_token(agent['id'])
            reset_url = url_for('reset_password_link', token=token, _external=True)
            try:
                _send_reset_email(agent['email'], agent['prenom'], reset_url)
            except Exception as e:
                app.logger.error(f"[reset] Échec envoi email : {e}")
                flash(
                    'error:Une erreur est survenue lors de l\'envoi de l\'email. '
                    'Vérifiez la configuration MAIL dans le fichier .env.',
                )
                return render_template('forgot_password.html')

        flash('info:Si un compte correspondant existe, un lien de réinitialisation vient d\'être envoyé.')
        return redirect(url_for('login_agent'))

    return render_template('forgot_password.html')


@app.route('/agent/reset-password/<token>', methods=['GET', 'POST'])
def reset_password_link(token):
    agent_id = _verify_reset_token(token)
    if not agent_id:
        flash('error:Ce lien de réinitialisation est invalide ou a expiré. Veuillez en redemander un.')
        return redirect(url_for('forgot_password'))

    try:
        res   = supabase.table('agents').select('*').eq('id', agent_id).execute()
        agent = res.data[0] if res.data else None
    except Exception:
        agent = None

    if not agent:
        flash('error:Ce compte n\'existe plus.')
        return redirect(url_for('forgot_password'))

    error = None
    if request.method == 'POST':
        new_mdp = request.form.get('new_password', '')
        confirm = request.form.get('confirm_password', '')
        if len(new_mdp) < 6:
            error = 'Le mot de passe doit contenir au moins 6 caractères.'
        elif new_mdp != confirm:
            error = 'Les mots de passe ne correspondent pas.'
        else:
            try:
                supabase.table('agents').update({
                    'mot_de_passe_hash': generate_password_hash(new_mdp),
                }).eq('id', agent_id).execute()
                flash('success:Votre mot de passe a été réinitialisé avec succès. Vous pouvez maintenant vous connecter.')
                return redirect(url_for('login_agent'))
            except Exception:
                error = 'Erreur lors de la mise à jour. Veuillez réessayer.'

    return render_template('reset_password_link.html', token=token, error=error, agent=agent)


# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD AGENT
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/agent/dashboard')
def dashboard():
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))

    try:
        res  = supabase.table('reclamations').select('*').order('date_creation', desc=True).execute()
        recs = res.data or []
    except Exception:
        recs = []

    stats = {
        'total':      len(recs),
        'en_attente': sum(1 for r in recs if r.get('statut') == 'En attente'),
        'en_cours':   sum(1 for r in recs if r.get('statut') == 'En cours'),
        'resolue':    sum(1 for r in recs if r.get('statut') == 'Résolue'),
        'rejetee':    sum(1 for r in recs if r.get('statut') == 'Rejetée'),
    }
    return render_template('dashboard_agent.html',
                           reclamations=recs,
                           stats=stats,
                           agent_nom=session.get('agent_nom'))


@app.route('/agent/reclamations')
def liste_reclamations():
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))

    search = request.args.get('q', '').strip()
    filtre = request.args.get('statut', '').strip()

    try:
        query = supabase.table('reclamations').select('*')
        if filtre:
            query = query.eq('statut', filtre)
        res  = query.order('date_creation', desc=True).execute()
        recs = res.data or []
    except Exception:
        recs = []

    # Filtrage texte côté Python (Supabase free ne supporte pas ilike multi-colonnes facilement)
    if search:
        sl = search.lower()
        recs = [
            r for r in recs
            if sl in (r.get('nom_prenom') or '').lower()
            or sl in (r.get('email') or '').lower()
            or sl in (r.get('numero_reclamation') or '').lower()
            or sl in (r.get('aeroport') or '').lower()
        ]

    return render_template('reclamations.html',
                           reclamations=recs,
                           search=search,
                           filtre=filtre,
                           agent_nom=session.get('agent_nom'))


@app.route('/agent/reclamation/<int:rec_id>/statut', methods=['POST'])
def update_statut(rec_id):
    if 'agent_id' not in session:
        return jsonify({'error': 'unauthorized'}), 401

    nouveau_statut = request.form.get('statut')
    if nouveau_statut in ('En attente', 'En cours', 'Résolue', 'Rejetée'):
        try:
            supabase.table('reclamations').update({'statut': nouveau_statut}).eq('id', rec_id).execute()
        except Exception:
            flash('error:Erreur lors de la mise à jour du statut.')

    return redirect(request.referrer or url_for('liste_reclamations'))


@app.route('/agent/reclamation/<int:rec_id>/supprimer', methods=['POST'])
def supprimer_reclamation(rec_id):
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))
    # Seuls les admins peuvent supprimer
    if not session.get('agent_admin'):
        flash('error:Accès refusé. Seul un administrateur peut supprimer une réclamation.')
        return redirect(url_for('liste_reclamations'))
    try:
        supabase.table('reclamations').delete().eq('id', rec_id).execute()
        flash('success:Réclamation supprimée avec succès.')
    except Exception:
        flash('error:Erreur lors de la suppression.')
    return redirect(url_for('liste_reclamations'))


@app.route('/agent/reclamation/<int:rec_id>')
def detail_reclamation(rec_id):
    if 'agent_id' not in session:
        return redirect(url_for('login_agent'))

    rec = _reclamation_by_id(rec_id)
    if rec is None:
        flash('error:Réclamation introuvable.')
        return redirect(url_for('liste_reclamations'))

    return render_template('detail_reclamation.html',
                           rec=rec,
                           agent_nom=session.get('agent_nom'))


# ══════════════════════════════════════════════════════════════════════════════
# NOTIFICATIONS – nouvelles réclamations depuis la dernière visite du dashboard
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/agent/notifications/count')
def notifications_count():
    """Renvoie le nombre de nouvelles réclamations depuis la dernière visite."""
    if 'agent_id' not in session:
        return jsonify({'count': 0})
    last_seen = session.get('notif_last_seen')
    try:
        # On récupère toutes les réclamations après last_seen
        query = supabase.table('reclamations').select('id')
        if last_seen:
            query = query.gt('date_creation', last_seen)
        res = query.execute()
        count = len(res.data) if res.data else 0
    except Exception:
        count = 0
    return jsonify({'count': count})


@app.route('/agent/notifications/mark-seen', methods=['POST'])
def notifications_mark_seen():
    """Marque toutes les notifs comme vues — appelé par JS quand l'agent clique sur Réclamations."""
    if 'agent_id' not in session:
        return jsonify({'ok': False})
    session['notif_last_seen'] = datetime.utcnow().isoformat()
    session.modified = True
    return jsonify({'ok': True})


# ──────────────── compatibilité ancienne route /login ──────────────────────────
@app.route('/login')
def login():
    return redirect(url_for('login_agent'))

@app.route('/dashboard')
def old_dashboard():
    return redirect(url_for('dashboard'))

@app.route('/init-admin')
def init_admin():
    res = supabase.table('agents').select('id').eq('is_admin', True).limit(1).execute()
    if res.data:
        return 'Admin existe déjà.', 200
    supabase.table('agents').insert({
        'nom':               'Admin',
        'prenom':            'Super',
        'email':             'admin@onda.ma',
        'code_agent':        'ADMIN',
        'mot_de_passe_hash': generate_password_hash('Admin@2024'),
        'is_admin':          True,
    }).execute()
    return 'Admin créé ! Code: ADMIN / Mot de passe: Admin@2024', 200
# ══════════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    # Lance sur 0.0.0.0 pour être accessible depuis le réseau local (téléphone, etc.)
    app.run(host='0.0.0.0', port=5000, debug=False)
