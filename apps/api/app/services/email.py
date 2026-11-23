import os
import time
import httpx
import logging
import uuid
from typing import Optional
from datetime import datetime

logger = logging.getLogger("arborai.email")

class EmailError(Exception):
    """Base exception for email service errors."""

class EmailDeliveryError(EmailError):
    """Raised when email delivery fails after retries."""

class EmailConfigurationError(EmailError):
    """Raised when email service is misconfigured."""

# Email translations for the 7 production locales
EMAIL_TRANSLATIONS = {
    "en-US": {
        "welcome_subject": "Welcome to ArborAI!",
        "welcome_title": "Welcome, {name}!",
        "welcome_body1": "Thank you for signing up for ArborAI. We're thrilled to help you run your tree service operation from one polished control plane.",
        "welcome_body2": "You can manage your jobs, coordinate dispatch schedules, run AI hazard and risk estimations, and monitor billing directly within our dashboard.",
        "welcome_body3": "Click below to jump straight into your dashboard:",
        "welcome_btn": "Get Started",
        "welcome_text": "Welcome, {name}! Thank you for signing up for ArborAI. Get started at: {link}",
        
        "verify_subject": "Verify Your Email - ArborAI",
        "verify_title": "Verify Your Email Address",
        "verify_body1": "Welcome! Please verify your email address to complete your account setup and activate your workspace.",
        "verify_body2": "Click the button below to confirm your email:",
        "verify_body3": "Or copy and paste this link in your browser:",
        "verify_btn": "Verify Email",
        "verify_text": "Please verify your email address to complete your account setup: {link}",
        
        "reset_subject": "Reset Your Password - ArborAI",
        "reset_title": "Password Reset Request",
        "reset_body1": "We received a request to reset the password for your ArborAI account.",
        "reset_body2": "Click the button below to choose a new password:",
        "reset_body3": "Or copy and paste this link in your browser:",
        "reset_ignore": "If you did not make this request, you can safely ignore this email.",
        "reset_btn": "Reset Password",
        "reset_text": "Reset your password by visiting this link: {link}",
        
        "invite_subject": "Invite to join {workspace} on ArborAI",
        "invite_title": "Join Your Team",
        "invite_body1": "{inviter_name} has invited you to join the **{workspace}** workspace on ArborAI.",
        "invite_body2": "Click the button below to accept the invitation and set up your account:",
        "invite_body3": "Or copy and paste this link in your browser:",
        "invite_btn": "Accept Invitation",
        "invite_text": "{inviter_name} has invited you to join {workspace}. Accept invitation at: {link}",
        
        "sub_subject": "Subscription Confirmed - ArborAI",
        "sub_title": "Subscription Confirmed!",
        "sub_body1": "Welcome to your active plan! Your workspace has been successfully upgraded to the **{plan_name}** subscription tier.",
        "sub_body2": "Your billing cycle limits have been expanded immediately. Thank you for partnering with ArborAI to scale your arborist fleet.",
        "sub_body3": "You can view invoices and manage your payment methods anytime in your billing portal:",
        "sub_btn": "Go to Billing",
        "sub_text": "Welcome to your active plan! Your workspace has been successfully upgraded to {plan_name}. View billing at: {link}",
        
        "invoice_subject": "New Invoice Generated - ArborAI",
        "invoice_title": "New Invoice",
        "invoice_body1": "A new invoice has been generated for your ArborAI subscription cycle.",
        "invoice_body2": "Amount due: **{amount}**",
        "invoice_body3": "You can review and download a PDF copy of your invoice details below:",
        "invoice_btn": "View Invoice",
        "invoice_text": "A new invoice of {amount} has been generated. View details at: {link}",
        
        "trial_subject": "Your ArborAI Trial is Ending Soon",
        "trial_title": "Trial Ending Soon",
        "trial_body1": "This is a friendly reminder that your free trial of ArborAI will expire in **{days_left} days**.",
        "trial_body2": "To prevent any service interruption, please select a plan in your billing dashboard before the trial ends.",
        "trial_btn": "Select Plan",
        "trial_text": "Your ArborAI trial will expire in {days_left} days. Upgrade now: {link}",
        
        "cancel_subject": "Subscription Cancelled - ArborAI",
        "cancel_title": "Subscription Cancelled",
        "cancel_body1": "Your ArborAI subscription has been cancelled.",
        "cancel_body2": "We're sorry to see you go! If there's anything we can do to win you back, please email us directly.",
        "cancel_text": "Your ArborAI subscription has been cancelled. We are sorry to see you go.",
        
        "workspace_subject": "Workspace {workspace_name} Created - ArborAI",
        "workspace_title": "Workspace Created",
        "workspace_body1": "Congratulations! Your new workspace **{workspace_name}** has been successfully created and configured.",
        "workspace_body2": "Your team is ready to connect, dispatch jobs, and run AI arborist estimations.",
        "workspace_btn": "Open Workspace",
        "workspace_text": "Workspace {workspace_name} created successfully. Open workspace at: {link}",
        
        "footer_sent": "Sent by ArborAI. All rights reserved.",
        "footer_support": "If you have any questions, contact us at"
    },
    "es-ES": {
        "welcome_subject": "¡Bienvenido a ArborAI!",
        "welcome_title": "¡Hola, {name}!",
        "welcome_body1": "Gracias por registrarte en ArborAI. Estamos encantados de ayudarte a dirigir tus operaciones de arboricultura desde un panel de control pulido.",
        "welcome_body2": "Puedes gestionar tus trabajos, coordinar despachos, realizar estimaciones de riesgo con IA y supervisar la facturación directamente en tu panel.",
        "welcome_body3": "Haz clic a continuación para ir directo a tu panel:",
        "welcome_btn": "Comenzar",
        "welcome_text": "¡Hola, {name}! Gracias por registrarte en ArborAI. Comienza en: {link}",
        
        "verify_subject": "Verifica tu correo electrónico - ArborAI",
        "verify_title": "Verifica tu dirección de correo",
        "verify_body1": "¡Bienvenido! Verifica tu dirección de correo electrónico para completar la configuración de tu cuenta y activar tu espacio de trabajo.",
        "verify_body2": "Haz clic en el botón de abajo para confirmar tu correo:",
        "verify_body3": "O copia y pega este enlace en tu navegador:",
        "verify_btn": "Verificar correo",
        "verify_text": "Verifica tu dirección de correo electrónico: {link}",
        
        "reset_subject": "Restablece tu contraseña - ArborAI",
        "reset_title": "Solicitud de restablecimiento de contraseña",
        "reset_body1": "Recibimos una solicitud para restablecer la contraseña de tu cuenta ArborAI.",
        "reset_body2": "Haz clic en el botón de abajo para elegir una nueva contraseña:",
        "reset_body3": "O copia y pega este enlace en tu navegador:",
        "reset_ignore": "Si no realizaste esta solicitud, puedes ignorar este correo de forma segura.",
        "reset_btn": "Restablecer contraseña",
        "reset_text": "Restablece tu contraseña visitando este enlace: {link}",
        
        "invite_subject": "Invitación para unirte a {workspace} en ArborAI",
        "invite_title": "Únete a tu equipo",
        "invite_body1": "{inviter_name} te ha invitado a unirte al espacio de trabajo **{workspace}** en ArborAI.",
        "invite_body2": "Haz clic en el botón de abajo para aceptar la invitación y configurar tu cuenta:",
        "invite_body3": "O copia y pega este enlace en tu navegador:",
        "invite_btn": "Aceptar invitación",
        "invite_text": "{inviter_name} te ha invitado a unirte a {workspace}. Acepta la invitación en: {link}",
        
        "sub_subject": "Suscripción confirmada - ArborAI",
        "sub_title": "¡Suscripción activa!",
        "sub_body1": "¡Bienvenido a tu plan activo! Tu espacio de trabajo ha sido actualizado con éxito a la suscripción **{plan_name}**.",
        "sub_body2": "Tus límites de ciclo de facturación se han ampliado inmediatamente. Gracias por colaborar con ArborAI.",
        "sub_body3": "Puedes ver tus facturas y métodos de pago en tu panel de facturación:",
        "sub_btn": "Ir a Facturación",
        "sub_text": "¡Tu suscripción a {plan_name} está activa! Ver facturación en: {link}",
        
        "invoice_subject": "Nueva factura generada - ArborAI",
        "invoice_title": "Nueva factura",
        "invoice_body1": "Se ha generado una nueva factura para tu ciclo de suscripción de ArborAI.",
        "invoice_body2": "Monto debido: **{amount}**",
        "invoice_body3": "Puedes revisar y descargar una copia en PDF de los detalles de tu factura a continuación:",
        "invoice_btn": "Ver factura",
        "invoice_text": "Se ha generado una nueva factura de {amount}. Ver detalles en: {link}",
        
        "trial_subject": "Tu prueba de ArborAI termina pronto",
        "trial_title": "Prueba por terminar",
        "trial_body1": "Este es un recordatorio de que tu prueba gratuita de ArborAI vencerá en **{days_left} días**.",
        "trial_body2": "Para evitar interrupciones en el servicio, selecciona un plan en tu panel de facturación.",
        "trial_btn": "Seleccionar plan",
        "trial_text": "Tu prueba de ArborAI vencerá en {days_left} días. Actualiza ahora: {link}",
        
        "cancel_subject": "Suscripción cancelada - ArborAI",
        "cancel_title": "Suscripción cancelada",
        "cancel_body1": "Tu suscripción a ArborAI ha sido cancelada.",
        "cancel_body2": "¡Lamentamos verte partir! Si hay algo que podamos hacer para recuperarte, escríbenos directamente.",
        "cancel_text": "Tu suscripción a ArborAI ha sido cancelada. Lamentamos verte partir.",
        
        "workspace_subject": "Espacio de trabajo {workspace_name} creado - ArborAI",
        "workspace_title": "Espacio de trabajo creado",
        "workspace_body1": "¡Felicitaciones! Tu nuevo espacio de trabajo **{workspace_name}** ha sido creado y configurado con éxito.",
        "workspace_body2": "Tu equipo está listo para conectarse, despachar trabajos y realizar estimaciones de arboricultura con IA.",
        "workspace_btn": "Abrir espacio de trabajo",
        "workspace_text": "Espacio de trabajo {workspace_name} creado. Ábrelo en: {link}",
        
        "footer_sent": "Enviado por ArborAI. Todos los derechos reservados.",
        "footer_support": "Si tienes preguntas, contáctanos en"
    },
    "fr-FR": {
        "welcome_subject": "Bienvenue chez ArborAI !",
        "welcome_title": "Bonjour, {name} !",
        "welcome_body1": "Merci de vous être inscrit sur ArborAI. Nous sommes ravis de vous aider à diriger vos activités d'élagage depuis un plan de contrôle moderne.",
        "welcome_body2": "Vous pouvez gérer vos chantiers, coordonner les plannings, effectuer des estimations de risques IA et suivre votre facturation depuis le tableau de bord.",
        "welcome_body3": "Cliquez ci-dessous pour accéder directement à votre console :",
        "welcome_btn": "Commencer",
        "welcome_text": "Bienvenue, {name} ! Merci de vous être inscrit sur ArborAI. Commencer à l'adresse : {link}",
        
        "verify_subject": "Vérifiez votre e-mail - ArborAI",
        "verify_title": "Vérifiez votre adresse e-mail",
        "verify_body1": "Bienvenue ! Veuillez vérifier votre adresse e-mail pour finaliser la configuration de votre compte et activer votre espace de travail.",
        "verify_body2": "Cliquez sur le bouton ci-dessous pour confirmer votre e-mail :",
        "verify_body3": "Ou copiez et collez ce lien dans votre navigateur :",
        "verify_btn": "Vérifier l'e-mail",
        "verify_text": "Veuillez vérifier votre adresse e-mail : {link}",
        
        "reset_subject": "Réinitialisez votre mot de passe - ArborAI",
        "reset_title": "Demande de réinitialisation du mot de passe",
        "reset_body1": "Nous avons reçu une demande de réinitialisation du mot de passe de votre compte ArborAI.",
        "reset_body2": "Cliquez sur le bouton ci-dessous pour choisir un nouveau mot de passe :",
        "reset_body3": "Ou copiez et collez ce lien dans votre navigateur :",
        "reset_ignore": "Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet e-mail.",
        "reset_btn": "Réinitialiser le mot de passe",
        "reset_text": "Réinitialisez votre mot de passe via ce lien : {link}",
        
        "invite_subject": "Invitation à rejoindre {workspace} sur ArborAI",
        "invite_title": "Rejoignez votre équipe",
        "invite_body1": "{inviter_name} vous a invité à rejoindre l'espace de travail **{workspace}** sur ArborAI.",
        "invite_body2": "Cliquez sur le bouton ci-dessous pour accepter l'invitation et configurer votre compte :",
        "invite_body3": "Ou copiez et collez ce lien dans votre navigateur :",
        "invite_btn": "Accepter l'invitation",
        "invite_text": "{inviter_name} vous a invité à rejoindre {workspace}. Acceptez l'invitation à l'adresse : {link}",
        
        "sub_subject": "Abonnement confirmé - ArborAI",
        "sub_title": "Abonnement actif !",
        "sub_body1": "Bienvenue dans votre plan actif ! Votre espace de travail a été mis à niveau vers l'abonnement **{plan_name}**.",
        "sub_body2": "Les limites de votre cycle de facturation ont été étendues immédiatement. Merci de faire confiance à ArborAI.",
        "sub_body3": "Vous pouvez consulter vos factures et gérer vos moyens de paiement dans votre portail de facturation :",
        "sub_btn": "Aller à la facturation",
        "sub_text": "Votre abonnement à {plan_name} est actif ! Consulter la facturation à l'adresse : {link}",
        
        "invoice_subject": "Nouvelle facture générée - ArborAI",
        "invoice_title": "Nouvelle facture",
        "invoice_body1": "Une nouvelle facture a été générée pour votre cycle d'abonnement ArborAI.",
        "invoice_body2": "Montant dû : **{amount}**",
        "invoice_body3": "Vous pouvez consulter et télécharger une version PDF de votre facture ci-dessous :",
        "invoice_btn": "Voir la facture",
        "invoice_text": "Une nouvelle facture de {amount} a été générée. Voir les détails à l'adresse : {link}",
        
        "trial_subject": "Votre essai ArborAI se termine bientôt",
        "trial_title": "Fin d'essai imminente",
        "trial_body1": "Ceci est un rappel pour vous informer que votre essai gratuit d'ArborAI expirera dans **{days_left} jours**.",
        "trial_body2": "Pour éviter toute interruption de service, veuillez choisir un forfait dans votre espace de facturation.",
        "trial_btn": "Choisir un forfait",
        "trial_text": "Votre essai ArborAI expirera dans {days_left} jours. Mettre à niveau maintenant : {link}",
        
        "cancel_subject": "Abonnement résilié - ArborAI",
        "cancel_title": "Abonnement résilié",
        "cancel_body1": "Votre abonnement à ArborAI a été résilié.",
        "cancel_body2": "Nous sommes désolés de vous voir partir. N'hésitez pas à nous contacter si nous pouvons vous aider.",
        "cancel_text": "Votre abonnement à ArborAI a été résilié. Nous sommes désolés de vous voir partir.",
        
        "workspace_subject": "Espace de travail {workspace_name} créé - ArborAI",
        "workspace_title": "Espace créé",
        "workspace_body1": "Félicitations ! Votre nouvel espace de travail **{workspace_name}** a été créé et configuré avec succès.",
        "workspace_body2": "Votre équipe est prête à se connecter, planifier les chantiers et lancer des estimations IA.",
        "workspace_btn": "Ouvrir l'espace",
        "workspace_text": "L'espace de travail {workspace_name} a été créé. Accédez-y à l'adresse : {link}",
        
        "footer_sent": "Envoyé par ArborAI. Tous droits réservés.",
        "footer_support": "Si vous avez des questions, contactez-nous à"
    },
    "de-DE": {
        "welcome_subject": "Willkommen bei ArborAI!",
        "welcome_title": "Hallo, {name}!",
        "welcome_body1": "Vielen Dank für Ihre Anmeldung bei ArborAI. Wir freuen uns, Ihnen bei der Verwaltung Ihrer Baumpflegearbeiten zu helfen.",
        "welcome_body2": "Sie können Jobs verwalten, Zeitpläne koordinieren, KI-Risikoanalysen durchführen und Abrechnungen überwachen.",
        "welcome_body3": "Klicken Sie unten, um zu Ihrem Dashboard zu gelangen:",
        "welcome_btn": "Erste Schritte",
        "welcome_text": "Willkommen, {name}! Vielen Dank für Ihre Anmeldung bei ArborAI. Erste Schritte unter: {link}",
        
        "verify_subject": "E-Mail verifizieren - ArborAI",
        "verify_title": "E-Mail-Adresse verifizieren",
        "verify_body1": "Willkommen! Bitte verifizieren Sie Ihre E-Mail-Adresse, um die Einrichtung Ihres Kontos abzuschließen.",
        "verify_body2": "Klicken Sie auf die Schaltfläche unten, um Ihre E-Mail zu bestätigen:",
        "verify_body3": "Oder kopieren Sie diesen Link in Ihren Browser:",
        "verify_btn": "E-Mail verifizieren",
        "verify_text": "Bitte verifizieren Sie Ihre E-Mail-Adresse: {link}",
        
        "reset_subject": "Passwort zurücksetzen - ArborAI",
        "reset_title": "Passwort-Zurücksetzung angefordert",
        "reset_body1": "Wir haben eine Anfrage zum Zurücksetzen Ihres Passworts erhalten.",
        "reset_body2": "Klicken Sie auf die Schaltfläche unten, um ein neues Passwort zu wählen:",
        "reset_body3": "Oder kopieren Sie diesen Link in Ihren Browser:",
        "reset_ignore": "Wenn Sie diese Anfrage nicht gestellt haben, können Sie diese E-Mail ignorieren.",
        "reset_btn": "Passwort zurücksetzen",
        "reset_text": "Passwort zurücksetzen unter diesem Link: {link}",
        
        "invite_subject": "Einladung zum Beitritt in {workspace} auf ArborAI",
        "invite_title": "Treten Sie Ihrem Team bei",
        "invite_body1": "{inviter_name} hat Sie eingeladen, dem Workspace **{workspace}** beizutreten.",
        "invite_body2": "Klicken Sie unten, um die Einladung anzunehmen:",
        "invite_body3": "Oder kopieren Sie diesen Link in Ihren Browser:",
        "invite_btn": "Einladung annehmen",
        "invite_text": "{inviter_name} hat Sie eingeladen, {workspace} beizutreten. Annehmen unter: {link}",
        
        "sub_subject": "Abonnement bestätigt - ArborAI",
        "sub_title": "Abonnement aktiv!",
        "sub_body1": "Willkommen bei Ihrem aktiven Plan! Ihr Workspace wurde auf die Stufe **{plan_name}** aktualisiert.",
        "sub_body2": "Ihre Limits wurden sofort erweitert. Vielen Dank für Ihre Partnerschaft mit ArborAI.",
        "sub_body3": "Rechnungen und Zahlungsmethoden können Sie in Ihrem Abrechnungsportal verwalten:",
        "sub_btn": "Zur Abrechnung",
        "sub_text": "Ihr Abonnement für {plan_name} ist aktiv! Abrechnung unter: {link}",
        
        "invoice_subject": "Neue Rechnung generiert - ArborAI",
        "invoice_title": "Neue Rechnung",
        "invoice_body1": "Eine neue Rechnung wurde für Ihr ArborAI-Abonnement generiert.",
        "invoice_body2": "Fälliger Betrag: **{amount}**",
        "invoice_body3": "Sie können die Rechnungsdetails unten einsehen und als PDF herunterladen:",
        "invoice_btn": "Rechnung anzeigen",
        "invoice_text": "Eine neue Rechnung über {amount} wurde generiert. Details unter: {link}",
        
        "trial_subject": "Ihre Testversion von ArborAI läuft bald ab",
        "trial_title": "Testversion läuft bald ab",
        "trial_body1": "Dies ist eine Erinnerung, dass Ihre Testversion von ArborAI in **{days_left} Tagen** abläuft.",
        "trial_body2": "Wählen Sie ein Abonnement im Abrechnungsportal, um Dienstunterbrechungen zu vermeiden.",
        "trial_btn": "Plan auswählen",
        "trial_text": "Ihre Testversion läuft in {days_left} Tagen ab. Jetzt upgraden: {link}",
        
        "cancel_subject": "Abonnement gekündigt - ArborAI",
        "cancel_title": "Abonnement gekündigt",
        "cancel_body1": "Ihr Abonnement für ArborAI wurde gekündigt.",
        "cancel_body2": "Wir bedauern, dass Sie gehen! Kontaktieren Sie uns gerne, falls wir etwas für Sie tun können.",
        "cancel_text": "Ihr Abonnement wurde gekündigt. Wir bedauern, dass Sie gehen.",
        
        "workspace_subject": "Workspace {workspace_name} erstellt - ArborAI",
        "workspace_title": "Workspace erstellt",
        "workspace_body1": "Herzlichen Glückwunsch! Ihr neuer Workspace **{workspace_name}** wurde erfolgreich konfiguriert.",
        "workspace_body2": "Ihr Team ist bereit, Jobs zu verteilen und KI-Schätzungen durchzuführen.",
        "workspace_btn": "Workspace öffnen",
        "workspace_text": "Workspace {workspace_name} wurde erstellt. Öffnen unter: {link}",
        
        "footer_sent": "Gesendet von ArborAI. Alle Rechte vorbehalten.",
        "footer_support": "Bei Fragen kontaktieren Sie uns unter"
    },
    "ja-JP": {
        "welcome_subject": "ArborAIへようこそ！",
        "welcome_title": "{name}様、こんにちは！",
        "welcome_body1": "ArborAIにご登録いただきありがとうございます。高度な操作パネルからお客様の樹木サービス業務を効率化するお手伝いができることを嬉しく思います。",
        "welcome_body2": "ダッシュボード上で直接、仕事の管理、配車スケジュールの調整、AIによる危険・リスク評価、請求の監視を行うことができます。",
        "welcome_body3": "以下のボタンをクリックして、ダッシュボードにアクセスしてください：",
        "welcome_btn": "開始する",
        "welcome_text": "{name}様、ArborAIにご登録いただきありがとうございます。ダッシュボードを開く：{link}",
        
        "verify_subject": "メールアドレスを検証 - ArborAI",
        "verify_title": "メールアドレスの確認",
        "verify_body1": "ようこそ！アカウントの設定を完了し、ワークスペースを有効にするために、メールアドレスを確認してください。",
        "verify_body2": "以下の確認ボタンをクリックしてください：",
        "verify_body3": "または、ブラウザに以下のリンクを貼り付けてください：",
        "verify_btn": "メールアドレスを確認",
        "verify_text": "メールアドレスを検証してアカウント設定を完了してください：{link}",
        
        "reset_subject": "パスワード再設定 - ArborAI",
        "reset_title": "パスワード再設定のリクエスト",
        "reset_body1": "ArborAIアカウントのパスワード再設定リクエストを受理しました。",
        "reset_body2": "以下のボタンをクリックして新しいパスワードを設定してください：",
        "reset_body3": "または、ブラウザに以下のリンクを貼り付けてください：",
        "reset_ignore": "リクエストを送信していない場合は、このメールを無視して問題ありません。",
        "reset_btn": "パスワードを再設定",
        "reset_text": "リンクを開いてパスワードを再設定してください：{link}",
        
        "invite_subject": "ArborAIで{workspace}に参加するための招待",
        "invite_title": "チームに参加",
        "invite_body1": "{inviter_name}様が、ArborAI上のワークスペース**{workspace}**への参加を招待しています。",
        "invite_body2": "以下のボタンをクリックして招待を受け入れ、アカウントを設定してください：",
        "invite_body3": "または、ブラウザに以下のリンクを貼り付けてください：",
        "invite_btn": "招待を受け入れる",
        "invite_text": "{inviter_name}様があなたを{workspace}に招待しています。受け入れ先：{link}",
        
        "sub_subject": "サブスクリプション確認 - ArborAI",
        "sub_title": "サブスクリプション有効！",
        "sub_body1": "有料プランをご利用いただきありがとうございます。ワークスペースは無事に**{plan_name}**プランへアップグレードされました。",
        "sub_body2": "利用制限は即時に拡張されました。今後ともArborAIをよろしくお願いいたします。",
        "sub_body3": "請求ポータルから、いつでも請求書の確認や決済方法の管理ができます：",
        "sub_btn": "請求管理を開く",
        "sub_text": "{plan_name}プランへのアップグレードが完了しました。請求管理：{link}",
        
        "invoice_subject": "新規請求書発行 - ArborAI",
        "invoice_title": "新しい請求書",
        "invoice_body1": "ArborAIサブスクリプションサイクルの新規請求書が作成されました。",
        "invoice_body2": "ご請求金額：**{amount}**",
        "invoice_body3": "以下のボタンから、請求書の詳細およびPDFをダウンロードできます：",
        "invoice_btn": "請求書を確認",
        "invoice_text": "{amount}の新規請求書が発行されました。詳細を確認：{link}",
        
        "trial_subject": "ArborAI体験期間の終了が近づいています",
        "trial_title": "無料体験期間の終了",
        "trial_body1": "ArborAIの無料体験期間があと**{days_left}日**で終了することをお知らせします。",
        "trial_body2": "サービス停止を防ぐため、期間が終了する前に請求ダッシュボードからプランを選択してください。",
        "trial_btn": "プランを選択",
        "trial_text": "体験期間があと{days_left}日で終了します。アップグレードはこちら：{link}",
        
        "cancel_subject": "サブスクリプション解約 - ArborAI",
        "cancel_title": "サブスクリプション解約完了",
        "cancel_body1": "ArborAIのサブスクリプションが解約されました。",
        "cancel_body2": "これまでご利用いただきありがとうございました。またのご利用をお待ちしております。",
        "cancel_text": "ArborAIの解約が完了しました。ご利用いただきありがとうございました。",
        
        "workspace_subject": "ワークスペース{workspace_name}作成完了 - ArborAI",
        "workspace_title": "ワークスペース作成完了",
        "workspace_body1": "おめでとうございます！新しいワークスペース**{workspace_name}**が正常に作成されました。",
        "workspace_body2": "これでチーム全員が配車やAI見積などのサービスを利用できます。",
        "workspace_btn": "ワークスペースを開く",
        "workspace_text": "ワークスペース {workspace_name} が作成されました。開く：{link}",
        
        "footer_sent": "送信元: ArborAI. All rights reserved.",
        "footer_support": "ご不明な点がございましたら、サポートまでお問い合わせください："
    },
    "zh-CN": {
        "welcome_subject": "欢迎来到 ArborAI！",
        "welcome_title": "您好，{name}！",
        "welcome_body1": "感谢您注册 ArborAI。我们很荣幸能帮助您通过精美的控制面板高效运营您的树木服务业务。",
        "welcome_body2": "您可以在仪表板中直接管理工作、协调调度计划、运行 AI 危险与风险评估以及查看账单。",
        "welcome_body3": "点击下方按钮立即进入您的仪表板：",
        "welcome_btn": "开始使用",
        "welcome_text": "您好，{name}！感谢您注册 ArborAI。立即开始使用：{link}",
        
        "verify_subject": "验证您的电子邮件 - ArborAI",
        "verify_title": "验证您的电子邮件地址",
        "verify_body1": "欢迎！请验证您的电子邮件地址以完成帐户设置并激活您的工作区。",
        "verify_body2": "点击下方按钮确认您的电子邮件：",
        "verify_body3": "或者将此链接复制并粘贴到您的浏览器中：",
        "verify_btn": "验证电子邮件",
        "verify_text": "请验证您的电子邮件地址以完成帐户设置：{link}",
        
        "reset_subject": "重置您的密码 - ArborAI",
        "reset_title": "重置密码请求",
        "reset_body1": "我们收到了为您的 ArborAI 帐户重置密码的请求。",
        "reset_body2": "点击下方按钮设置新密码：",
        "reset_body3": "或者将此链接复制并粘贴到您的浏览器中：",
        "reset_ignore": "如果您未提出此请求，可以安全地忽略此邮件。",
        "reset_btn": "重置密码",
        "reset_text": "通过此链接重置您的密码：{link}",
        
        "invite_subject": "邀请您在 ArborAI 上加入 {workspace}",
        "invite_title": "加入您的团队",
        "invite_body1": "{inviter_name} 邀请您加入 ArborAI 上的 **{workspace}** 工作区。",
        "invite_body2": "点击下方按钮接受邀请并设置您的帐户：",
        "invite_body3": "或者将此链接复制并粘贴到您的浏览器中：",
        "invite_btn": "接受邀请",
        "invite_text": "{inviter_name} 邀请您加入 {workspace}。接受邀请地址：{link}",
        
        "sub_subject": "订阅已确认 - ArborAI",
        "sub_title": "订阅已激活！",
        "sub_body1": "欢迎使用您的新方案！您的工作区已成功升级至 **{plan_name}** 订阅级别。",
        "sub_body2": "您的计费限制已立即扩容。感谢您与 ArborAI 合作共同扩展团队规模。",
        "sub_body3": "您可以随时在账单门户中查看发票并管理支付方式：",
        "sub_btn": "管理账单",
        "sub_text": "您的 {plan_name} 订阅已激活！账单管理：{link}",
        
        "invoice_subject": "已生成新发票 - ArborAI",
        "invoice_title": "新发票",
        "invoice_body1": "已为您的 ArborAI 订阅周期生成新发票。",
        "invoice_body2": "应付金额：**{amount}**",
        "invoice_body3": "您可以在下方查看并下载发票的 PDF 副本：",
        "invoice_btn": "查看发票",
        "invoice_text": "已生成金额为 {amount} 的新发票。查看详情：{link}",
        
        "trial_subject": "您的 ArborAI 试用即将结束",
        "trial_title": "试用即将结束",
        "trial_body1": "温馨提示，您的 ArborAI 免费试用将在 **{days_left} 天**内过期。",
        "trial_body2": "为避免服务中断，请在试用结束前在账单仪表板中选择一个方案。",
        "trial_btn": "选择方案",
        "trial_text": "您的 ArborAI 试用将在 {days_left} 天内过期。立即升级：{link}",
        
        "cancel_subject": "订阅已取消 - ArborAI",
        "cancel_title": "订阅已取消",
        "cancel_body1": "您的 ArborAI 订阅已取消。",
        "cancel_body2": "很遗憾看到您离开！如果有任何我们可以改进的地方，请直接给我们发送邮件。",
        "cancel_text": "您的 ArborAI 订阅已取消。很遗憾看到您离开。",
        
        "workspace_subject": "工作区 {workspace_name} 创建成功 - ArborAI",
        "workspace_title": "工作区创建成功",
        "workspace_body1": "恭喜！您的新工作区 **{workspace_name}** 已成功创建并配置。",
        "workspace_body2": "您的团队已准备就绪，可以开始调度任务并进行 AI 估算。",
        "workspace_btn": "打开工作区",
        "workspace_text": "工作区 {workspace_name} 已成功创建。打开工作区：{link}",
        
        "footer_sent": "发送自 ArborAI。保留所有权利。",
        "footer_support": "如有任何疑问，请联系我们："
    },
    "ar-SA": {
        "welcome_subject": "مرحبًا بك في ArborAI!",
        "welcome_title": "مرحبًا {name}!",
        "welcome_body1": "شكرًا لتسجيلك في ArborAI. نحن متحمسون لمساعدتك في إدارة عمليات خدمات رعاية الأشجار الخاصة بك من خلال لوحة تحكم واحدة مميزة.",
        "welcome_body2": "يمكنك إدارة مهام عملك، وتنسيق جداول إرسال الفرق، وتشغيل تقديرات مخاطر الأشجار المدعومة بالذكاء الاصطناعي، ومراقبة الفواتير مباشرة من لوحة التحكم الخاصة بك.",
        "welcome_body3": "انقر أدناه للانتقال مباشرة إلى لوحة التحكم الخاصة بك:",
        "welcome_btn": "البدء الآن",
        "welcome_text": "مرحبًا {name}! شكرًا لتسجيلك في ArborAI. ابدأ من خلال الرابط: {link}",
        
        "verify_subject": "تأكيد بريدك الإلكتروني - ArborAI",
        "verify_title": "تأكيد عنوان بريدك الإلكتروني",
        "verify_body1": "مرحبًا بك! يرجى تأكيد عنوان بريدك الإلكتروني لإكمال إعداد حسابك وتفعيل مساحة العمل الخاصة بك.",
        "verify_body2": "انقر فوق الزر أدناه لتأكيد بريدك الإلكتروني:",
        "verify_body3": "أو انسخ هذا الرابط والصقه في متصفحك:",
        "verify_btn": "تأكيد البريد الإلكتروني",
        "verify_text": "يرجى تأكيد عنوان بريدك الإلكتروني لإكمال إعداد حسابك: {link}",
        
        "reset_subject": "إعادة تعيين كلمة المرور الخاصة بك - ArborAI",
        "reset_title": "طلب إعادة تعيين كلمة المرور",
        "reset_body1": "تلقينا طلبًا لإعادة تعيين كلمة المرور الخاصة بحسابك في ArborAI.",
        "reset_body2": "انقر فوق الزر أدناه لاختيار كلمة مرور جديدة:",
        "reset_body3": "أو انسخ هذا الرابط والصقه في متصفحك:",
        "reset_ignore": "إذا لم تقم بتقديم هذا الطلب، يمكنك تجاهل هذا البريد الإلكتروني بأمان.",
        "reset_btn": "إعادة تعيين كلمة المرور",
        "reset_text": "أعد تعيين كلمة المرور الخاصة بك عبر هذا الرابط: {link}",
        
        "invite_subject": "دعوة للانضمام إلى مساحة العمل {workspace} على ArborAI",
        "invite_title": "الانضمام إلى فريقك",
        "invite_body1": "لقد قام {inviter_name} بدعوتك للانضمام إلى مساحة العمل **{workspace}** على ArborAI.",
        "invite_body2": "انقر فوق الزر أدناه لقبول الدعوة وإعداد حسابك:",
        "invite_body3": "أو انسخ هذا الرابط والصقه في متصفحك:",
        "invite_btn": "قبول الدعوة",
        "invite_text": "لقد قام {inviter_name} بدعوتك للانضمام إلى {workspace}. اقبل الدعوة من خلال الرابط: {link}",
        
        "sub_subject": "تأكيد الاشتراك - ArborAI",
        "sub_title": "الاشتراك نشط!",
        "sub_body1": "مرحبًا بك في خطتك النشطة! تم ترقية مساحة العمل الخاصة بك بنجاح إلى مستوى الاشتراك **{plan_name}**.",
        "sub_body2": "تم توسيع حدود دورة الفواتير الخاصة بك على الفور. شكرًا لشراكتك مع ArborAI لتوسيع أسطولك.",
        "sub_body3": "يمكنك مراجعة الفواتير وإدارة طرق الدفع الخاصة بك في أي وقت في بوابة الفواتير:",
        "sub_btn": "الذهاب إلى الفواتير",
        "sub_text": "مرحبًا بك في خطتك النشطة! تم ترقية مساحة العمل الخاصة بك إلى {plan_name}. مراجعة الفواتير: {link}",
        
        "invoice_subject": "تم إصدار فاتورة جديدة - ArborAI",
        "invoice_title": "فاتورة جديدة",
        "invoice_body1": "تم إصدار فاتورة جديدة لدورة اشتراك ArborAI الخاصة بك.",
        "invoice_body2": "المبلغ المستحق: **{amount}**",
        "invoice_body3": "يمكنك مراجعة وتنزيل نسخة PDF من تفاصيل فاتورتك أدناه:",
        "invoice_btn": "عرض الفاتورة",
        "invoice_text": "تم إصدار فاتورة جديدة بقيمة {amount}. عرض التفاصيل: {link}",
        
        "trial_subject": "فترة تجربتك لـ ArborAI تنتهي قريبًا",
        "trial_title": "انتهاء الفترة التجريبية قريبًا",
        "trial_body1": "هذا تذكير ودي بأن الفترة التجريبية المجانية لـ ArborAI ستنتهي خلال **{days_left} أيام**.",
        "trial_body2": "لمنع أي انقطاع في الخدمة، يرجى تحديد خطة في لوحة معلومات الفواتير الخاصة بك قبل انتهاء التجربة.",
        "trial_btn": "تحديد خطة",
        "trial_text": "ستنتهي فترة تجربة ArborAI الخاصة بك خلال {days_left} أيام. قم بالترقية الآن: {link}",
        
        "cancel_subject": "إلغاء الاشتراك - ArborAI",
        "cancel_title": "تم إلغاء الاشتراك",
        "cancel_body1": "تم إلغاء اشتراكك في ArborAI.",
        "cancel_body2": "نحن آسفون لرؤيتك ترحل! إذا كان هناك أي شيء يمكننا القيام به لاستعادتك، يرجى مراسلتنا مباشرة.",
        "cancel_text": "تم إلغاء اشتراكك في ArborAI. نحن آسفون لرؤيتك ترحل.",
        
        "workspace_subject": "تم إنشاء مساحة العمل {workspace_name} - ArborAI",
        "workspace_title": "تم إنشاء مساحة العمل",
        "workspace_body1": "تهانينا! تم إنشاء مساحة العمل الجديدة **{workspace_name}** وإعدادها بنجاح.",
        "workspace_body2": "فريقك جاهز الآن للاتصال وجدولة المهام وتشغيل تقديرات رعاية الأشجار بالذكاء الاصطناعي.",
        "workspace_btn": "فتح مساحة العمل",
        "workspace_text": "تم إنشاء مساحة العمل {workspace_name} بنجاح. افتح مساحة العمل عبر: {link}",
        
        "footer_sent": "أُرسل بواسطة ArborAI. جميع الحقوق محفوظة.",
        "footer_support": "إذا كان لديك أي أسئلة، اتصل بنا على"
    }
}

class EmailService:
    def __init__(self):
        import sys
        self.sender_name = os.getenv("RESEND_FROM_NAME", "ArborAI")
        self.sender_email = os.getenv("RESEND_FROM_EMAIL", "no-reply@arborai.com")
        self.api_key = os.getenv("RESEND_API_KEY")
        self.environment = os.getenv("ENVIRONMENT", "production").lower()
        self.is_testing = "pytest" in sys.modules or self.environment == "testing"
        self._domain_verified = False
        self.is_development_mode = True
        
        if not self.api_key or not self.api_key.strip():
            logger.error("RESEND_API_KEY is not configured in the environment.")
        elif self.environment == "production" and "mock" in self.api_key.lower() and not self.is_testing:
            logger.warning("Mock RESEND_API_KEY detected in production configuration on startup. Deferring exception to request time.")

    def verify_domain_status(self):
        """Verifies that the sending domain is registered and verified on Resend."""
        if self._domain_verified:
            return
            
        if not self.api_key or "mock" in self.api_key.lower():
            if self.environment == "production" and not self.is_testing:
                raise EmailConfigurationError("Production environment cannot use a mock RESEND_API_KEY.")
            logger.warning("Mock Resend API key detected. Skipping DNS validation.")
            self.is_development_mode = True
            self.sender_email = "onboarding@resend.dev"
            self._domain_verified = True
            return
            
        url = "https://api.resend.com/domains"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        logger.info("Verifying Resend domain status with Resend API...")
        try:
            response = httpx.get(url, headers=headers, timeout=10.0)
            response.raise_for_status()
            domains = response.json().get("data", [])
            
            verified_domains = [d for d in domains if d.get("status") == "verified"]
            
            if verified_domains:
                # We have a verified custom domain!
                configured_domain = self.sender_email.split("@")[-1].lower() if self.sender_email else ""
                matching = next((d for d in verified_domains if d["name"].lower() == configured_domain), None)
                
                if matching:
                    logger.info(f"Using configured verified domain: {matching['name']}")
                else:
                    selected_domain = verified_domains[0]["name"]
                    self.sender_email = f"noreply@{selected_domain}"
                    logger.info(f"Automatically selected verified domain: {selected_domain}")
                
                self.is_development_mode = False
            else:
                # No verified custom domains exist!
                logger.info("No verified custom domains found. Entering Development Mode.")
                self.sender_email = "onboarding@resend.dev"
                self.is_development_mode = True
                
            self._domain_verified = True
        except Exception as e:
            logger.warning(f"Error checking Resend domains, falling back to onboarding@resend.dev: {e}")
            self.sender_email = "onboarding@resend.dev"
            self.is_development_mode = True
            self._domain_verified = True

    def _get_locale_for_email(self, to_email: str) -> str:
        # Helper to query user tenant and extract locale preference
        try:
            from app.db.session import SessionLocal
            from app.models.domain import User, Tenant
            db = SessionLocal()
            try:
                user = db.query(User).filter(User.email == to_email).first()
                if user:
                    tenant = db.query(Tenant).filter(Tenant.id == user.tenant_id).first()
                    if tenant and getattr(tenant, "locale", None):
                        return tenant.locale
            finally:
                db.close()
        except Exception:
            pass
        return "en-US"

    def _get_layout(self, title: str, inner_html: str, locale: str = "en-US") -> str:
        """Standard responsive ArborAI branded HTML layout with LTR/RTL support."""
        direction = "rtl" if locale == "ar-SA" else "ltr"
        align = "right" if locale == "ar-SA" else "left"
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        return f"""
        <!DOCTYPE html>
        <html dir="{direction}">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                    background-color: #0b1120;
                    color: #f1f5f9;
                    margin: 0;
                    padding: 0;
                    -webkit-font-smoothing: antialiased;
                }}
                .wrapper {{
                    width: 100%;
                    table-layout: fixed;
                    background-color: #0b1120;
                    padding: 40px 0;
                }}
                .container {{
                    max-width: 600px;
                    margin: 0 auto;
                    background-color: #0f172a;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    border-radius: 16px;
                    overflow: hidden;
                    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
                }}
                .header {{
                    padding: 32px;
                    text-align: center;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                    background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), transparent);
                }}
                .logo {{
                    font-size: 24px;
                    font-weight: 800;
                    color: #10b981;
                    text-decoration: none;
                    letter-spacing: -0.025em;
                }}
                .content {{
                    padding: 32px;
                    line-height: 1.6;
                    color: #cbd5e1;
                    text-align: {align};
                }}
                h1 {{
                    font-size: 22px;
                    font-weight: 700;
                    color: #ffffff;
                    margin-top: 0;
                    margin-bottom: 16px;
                }}
                p {{
                    margin: 0 0 16px;
                    font-size: 15px;
                }}
                .btn {{
                    display: inline-block;
                    background-color: #10b981;
                    color: #090d16 !important;
                    font-weight: 700;
                    font-size: 14px;
                    text-decoration: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    margin: 16px 0;
                    text-align: center;
                }}
                .footer {{
                    padding: 24px 32px;
                    text-align: center;
                    font-size: 12px;
                    color: #64748b;
                    border-top: 1px solid rgba(255, 255, 255, 0.05);
                    background-color: #090d16;
                }}
                .footer a {{
                    color: #10b981;
                    text-decoration: none;
                }}
            </style>
        </head>
        <body>
            <div class="wrapper">
                <div class="container">
                    <div class="header">
                        <a href="https://arborai.com" class="logo">ArborAI</a>
                    </div>
                    <div class="content">
                        {inner_html}
                    </div>
                    <div class="footer">
                        <p>&copy; {time.strftime('%Y')} {t['footer_sent']}</p>
                        <p>{t['footer_support']} <a href="mailto:support@arborai.com">support@arborai.com</a></p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

    def send_raw_email(self, to_email: str, subject: str, html_content: str, text_content: str, correlation_id: Optional[str] = None):
        """Sends email using Resend API with HTTPX, including domain verification and detailed logging."""
        correlation_id = correlation_id or str(uuid.uuid4())
        
        # Log Provider Request
        logger.info(
            f"[EMAIL_SEND_REQUEST] Correlation-ID: {correlation_id} | "
            f"To: {to_email} | Subject: {subject} | From: {self.sender_email}"
        )
        
        # Verify domain DNS status first
        try:
            self.verify_domain_status()
        except EmailConfigurationError as e:
            logger.error(f"[EMAIL_CONFIG_ERROR] Correlation-ID: {correlation_id} | {str(e)}")
            raise e
            
        # Re-verify allowed recipient under Sandbox/Development mode
        if getattr(self, "is_development_mode", False):
            test_recipient = os.getenv("RESEND_TEST_RECIPIENT")
            if test_recipient and "change-me" not in test_recipient:
                base_recipient = test_recipient.split("@")[0].lower()
                recipient_domain = test_recipient.split("@")[-1].lower()
                
                to_base = to_email.split("@")[0].split("+")[0].lower()
                to_domain = to_email.split("@")[-1].lower()
                
                if to_base != base_recipient or to_domain != recipient_domain:
                    err_msg = (
                        f"Recipient '{to_email}' is not authorized. In Resend Development/Sandbox Mode, "
                        f"emails can only be sent to the registered Resend account owner: '{test_recipient}'."
                    )
                    logger.error(f"[EMAIL_CONFIG_ERROR] Correlation-ID: {correlation_id} | {err_msg}")
                    raise EmailConfigurationError(err_msg)
            
        # If it is a mock key in non-production, we simulate a successful dispatch
        if "mock" in self.api_key.lower():
            logger.info(f"[EMAIL_MOCK_DELIVERY] Correlation-ID: {correlation_id} | Simulating delivery to {to_email}")
            mock_id = f"email-mock-{uuid.uuid4()}"
            logger.info(f"[EMAIL_ACCEPTED] Correlation-ID: {correlation_id} | Email Accepted (Mock ID: {mock_id})")
            return {"id": mock_id}

        url = "https://api.resend.com/emails"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "from": f"{self.sender_name} <{self.sender_email}>",
            "to": [to_email],
            "subject": subject,
            "html": html_content,
            "text": text_content
        }
        
        max_retries = 3
        backoff_factor = 2
        
        with httpx.Client() as client:
            for attempt in range(1, max_retries + 1):
                try:
                    logger.info(f"[PROVIDER_REQUEST] Correlation-ID: {correlation_id} | Attempt {attempt}/{max_retries} | URL: {url}")
                    response = client.post(url, headers=headers, json=payload, timeout=10.0)
                    
                    # Log Provider Response details
                    logger.info(
                        f"[PROVIDER_RESPONSE] Correlation-ID: {correlation_id} | Status: {response.status_code} | "
                        f"Response Content: {response.text}"
                    )
                    
                    response.raise_for_status()
                    res_json = response.json()
                    email_id = res_json.get("id")
                    
                    logger.info(f"[EMAIL_ACCEPTED] Correlation-ID: {correlation_id} | Email Accepted successfully via Resend (ID: {email_id})")
                    return res_json
                except httpx.HTTPStatusError as e:
                    logger.warning(
                        f"[PROVIDER_ERROR] Correlation-ID: {correlation_id} | Resend HTTP error on attempt {attempt}: "
                        f"{e.response.status_code} - {e.response.text}"
                    )
                    if e.response.status_code == 403 or e.response.status_code == 400:
                        try:
                            err_data = e.response.json()
                            msg = err_data.get("message", "").lower()
                            name = err_data.get("name", "").lower()
                            if "restricted_to_registered_email" in name or "sandbox" in msg or "restricted" in msg:
                                raise EmailConfigurationError(
                                    "Resend Sandbox Restriction: You can only send emails to the email address "
                                    "associated with your Resend account. Please register with that exact email address, "
                                    "or configure RESEND_TEST_RECIPIENT in your .env file."
                                )
                        except Exception as parse_err:
                            if isinstance(parse_err, EmailConfigurationError):
                                raise parse_err
                                
                    if attempt == max_retries:
                        raise EmailDeliveryError(
                            f"HTTP error delivering email to {to_email}: {e.response.status_code} - {e.response.text}"
                        )
                except httpx.RequestError as e:
                    logger.warning(f"[PROVIDER_ERROR] Correlation-ID: {correlation_id} | Network error on attempt {attempt}: {str(e)}")
                    if attempt == max_retries:
                        raise EmailDeliveryError(f"Network error delivering email to {to_email}: {str(e)}")
                
                time.sleep(backoff_factor ** attempt)

    # 1. Welcome Email
    def send_welcome(self, to_email: str, user_name: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["welcome_subject"]
        title = t["welcome_title"].format(name=user_name)
        dashboard_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard"
        
        inner_html = f"""
        <h1>{title}</h1>
        <p>{t['welcome_body1']}</p>
        <p>{t['welcome_body2']}</p>
        <p>{t['welcome_body3']}</p>
        <div style="text-align: center;">
            <a href="{dashboard_url}" class="btn">{t['welcome_btn']}</a>
        </div>
        """
        text = t["welcome_text"].format(name=user_name, link=dashboard_url)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 2. Verify Email
    def send_verification(self, to_email: str, token: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["verify_subject"]
        verify_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/verify-email?token={token}"
        
        inner_html = f"""
        <h1>{t['verify_title']}</h1>
        <p>{t['verify_body1']}</p>
        <p>{t['verify_body2']}</p>
        <div style="text-align: center;">
            <a href="{verify_link}" class="btn">{t['verify_btn']}</a>
        </div>
        <p>{t['verify_body3']}</p>
        <p><a href="{verify_link}" style="color: #10b981;">{verify_link}</a></p>
        """
        text = t["verify_text"].format(link=verify_link)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 3. Forgot Password
    def send_password_reset(self, to_email: str, reset_token: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["reset_subject"]
        reset_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/reset-password?token={reset_token}"
        
        inner_html = f"""
        <h1>{t['reset_title']}</h1>
        <p>{t['reset_body1']}</p>
        <p>{t['reset_body2']}</p>
        <div style="text-align: center;">
            <a href="{reset_link}" class="btn">{t['reset_btn']}</a>
        </div>
        <p>{t['reset_body3']}</p>
        <p><a href="{reset_link}" style="color: #10b981;">{reset_link}</a></p>
        <p>{t['reset_ignore']}</p>
        """
        text = t["reset_text"].format(link=reset_link)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 4. Invitation
    def send_invitation(self, to_email: str, invite_token: str, inviter_name: str, workspace_name: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["invite_subject"].format(workspace=workspace_name)
        invite_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/register?invite={invite_token}"
        
        body1 = t["invite_body1"].format(inviter_name=inviter_name, workspace=workspace_name)
        
        inner_html = f"""
        <h1>{t['invite_title']}</h1>
        <p>{body1}</p>
        <p>{t['invite_body2']}</p>
        <div style="text-align: center;">
            <a href="{invite_link}" class="btn">{t['invite_btn']}</a>
        </div>
        <p>{t['invite_body3']}</p>
        <p><a href="{invite_link}" style="color: #10b981;">{invite_link}</a></p>
        """
        text = t["invite_text"].format(inviter_name=inviter_name, workspace=workspace_name, link=invite_link)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 5. Subscription Confirmation
    def send_subscription_confirmation(self, to_email: str, plan_name: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["sub_subject"]
        billing_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard/billing"
        
        body1 = t["sub_body1"].format(plan_name=plan_name)
        
        inner_html = f"""
        <h1>{t['sub_title']}</h1>
        <p>{body1}</p>
        <p>{t['sub_body2']}</p>
        <p>{t['sub_body3']}</p>
        <div style="text-align: center;">
            <a href="{billing_url}" class="btn">{t['sub_btn']}</a>
        </div>
        """
        text = t["sub_text"].format(plan_name=plan_name, link=billing_url)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 6. Invoice
    def send_invoice(self, to_email: str, amount: str, invoice_url: Optional[str] = None, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["invoice_subject"]
        link = invoice_url or f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard/billing"
        
        body2 = t["invoice_body2"].format(amount=amount)
        
        inner_html = f"""
        <h1>{t['invoice_title']}</h1>
        <p>{t['invoice_body1']}</p>
        <p>{body2}</p>
        <p>{t['invoice_body3']}</p>
        <div style="text-align: center;">
            <a href="{link}" class="btn">{t['invoice_btn']}</a>
        </div>
        """
        text = t["invoice_text"].format(amount=amount, link=link)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 7. Trial Ending
    def send_trial_ending(self, to_email: str, days_left: int, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["trial_subject"]
        billing_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard/billing"
        
        body1 = t["trial_body1"].format(days_left=days_left)
        
        inner_html = f"""
        <h1>{t['trial_title']}</h1>
        <p>{body1}</p>
        <p>{t['trial_body2']}</p>
        <div style="text-align: center;">
            <a href="{billing_url}" class="btn">{t['trial_btn']}</a>
        </div>
        """
        text = t["trial_text"].format(days_left=days_left, link=billing_url)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 8. Subscription Cancelled
    def send_subscription_cancelled(self, to_email: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["cancel_subject"]
        
        inner_html = f"""
        <h1>{t['cancel_title']}</h1>
        <p>{t['cancel_body1']}</p>
        <p>{t['cancel_body2']}</p>
        """
        text = t["cancel_text"]
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

    # 9. Workspace Created
    def send_workspace_created(self, to_email: str, workspace_name: str, correlation_id: Optional[str] = None):
        locale = self._get_locale_for_email(to_email)
        t = EMAIL_TRANSLATIONS.get(locale, EMAIL_TRANSLATIONS["en-US"])
        
        subject = t["workspace_subject"].format(workspace_name=workspace_name)
        dashboard_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard"
        
        body1 = t["workspace_body1"].format(workspace_name=workspace_name)
        
        inner_html = f"""
        <h1>{t['workspace_title']}</h1>
        <p>{body1}</p>
        <p>{t['workspace_body2']}</p>
        <div style="text-align: center;">
            <a href="{dashboard_url}" class="btn">{t['workspace_btn']}</a>
        </div>
        """
        text = t["workspace_text"].format(workspace_name=workspace_name, link=dashboard_url)
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html, locale), text, correlation_id)

email_service = EmailService()
