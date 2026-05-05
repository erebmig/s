from flask import Flask, render_template, request, jsonify, session, send_file
from flask_cors import CORS
import yt_dlp
import os
import uuid
import threading
import time
import smtplib
import random
import string
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from functools import wraps
import re

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'tube-grab-secret-key-2024')
CORS(app)

# Yapılandırma
DOWNLOAD_FOLDER = '/tmp/downloads'
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

# Veritabanı simülasyonu (production'da gerçek DB kullanın)
users_db = {}
verification_codes = {}
download_queue = {}
download_progress = {}

# SMTP Ayarları (çevre değişkenlerinden)
SMTP_CONFIG = {
    'host': os.environ.get('SMTP_HOST', 'smtp.gmail.com'),
    'port': int(os.environ.get('SMTP_PORT', 587)),
    'username': os.environ.get('SMTP_USERNAME', ''),
    'password': os.environ.get('SMTP_PASSWORD', ''),
    'from_email': os.environ.get('SMTP_FROM_EMAIL', ''),
    'from_name': os.environ.get('SMTP_FROM_NAME', 'Tube Grab')
}

# E-posta şablonları
EMAIL_TEMPLATES = {
    'verification': {
        'tr': {
            'subject': 'Tube Grab Pro - Doğrulama Kodunuz',
            'body': '''
<html>
<body style="font-family: Arial, sans-serif; background-color: #0f0f23; color: #ffffff; padding: 20px;">
    <div style="max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 16px; padding: 40px;">
        <div style="text-align: center; margin-bottom: 30px;">
            <h1 style="color: #00d4ff; margin: 0;">🎵 Tube Grab Pro</h1>
        </div>
        <h2 style="color: #ffffff; text-align: center;">Doğrulama Kodunuz</h2>
        <p style="color: #b0b0b0; text-align: center;">Merhaba,</p>
        <p style="color: #b0b0b0; text-align: center;">Tube Grab Pro hesabınızı aktifleştirmek için aşağıdaki 6 haneli kodu kullanın:</p>
        <div style="background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%); border-radius: 12px; padding: 20px; text-align: center; margin: 30px 0;">
            <span style="font-size: 36px; font-weight: bold; letter-spacing: 8px; color: #ffffff;">{code}</span>
        </div>
        <p style="color: #b0b0b0; text-align: center; font-size: 14px;">Bu kod 10 dakika içinde geçerliliğini yitirecektir.</p>
        <p style="color: #b0b0b0; text-align: center; font-size: 14px;">E-posta: {email}</p>
        <hr style="border: none; border-top: 1px solid #333; margin: 30px 0;">
        <p style="color: #666; text-align: center; font-size: 12px;">Bu e-postayı siz talep etmediyseniz, lütfen dikkate almayın.</p>
    </div>
</body>
</html>
'''
        },
        'en': {
            'subject': 'Tube Grab Pro - Your Verification Code',
            'body': '''
<html>
<body style="font-family: Arial, sans-serif; background-color: #0f0f23; color: #ffffff; padding: 20px;">
    <div style="max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 16px; padding: 40px;">
        <div style="text-align: center; margin-bottom: 30px;">
            <h1 style="color: #00d4ff; margin: 0;">🎵 Tube Grab Pro</h1>
        </div>
        <h2 style="color: #ffffff; text-align: center;">Your Verification Code</h2>
        <p style="color: #b0b0b0; text-align: center;">Hello,</p>
        <p style="color: #b0b0b0; text-align: center;">Use the 6-digit code below to activate your Tube Grab Pro account:</p>
        <div style="background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%); border-radius: 12px; padding: 20px; text-align: center; margin: 30px 0;">
            <span style="font-size: 36px; font-weight: bold; letter-spacing: 8px; color: #ffffff;">{code}</span>
        </div>
        <p style="color: #b0b0b0; text-align: center; font-size: 14px;">This code will expire in 10 minutes.</p>
        <p style="color: #b0b0b0; text-align: center; font-size: 14px;">Email: {email}</p>
        <hr style="border: none; border-top: 1px solid #333; margin: 30px 0;">
        <p style="color: #666; text-align: center; font-size: 12px;">If you did not request this email, please ignore it.</p>
    </div>
</body>
</html>
'''
        }
    }
}

# Çeviri sözlüğü
TRANSLATIONS = {
    'tr': {
        'site_title': 'Tube Grab - YouTube İndirici',
        'hero_title': 'YouTube Videolarını',
        'hero_title_highlight': 'Kolayca İndir',
        'hero_subtitle': 'MP3 ve MP4 formatında yüksek kaliteli indirme. Hızlı, güvenli ve ücretsiz.',
        'url_placeholder': 'YouTube video URL\'sini yapıştırın...',
        'download_mp3': 'MP3 İndir',
        'download_mp4': 'MP4 İndir',
        'features_title': 'Özellikler',
        'feature_fast': 'Hızlı İndirme',
        'feature_fast_desc': 'Yüksek hızlı sunucularla anında indirme',
        'feature_quality': 'Yüksek Kalite',
        'feature_quality_desc': 'En iyi ses ve video kalitesi',
        'feature_secure': 'Güvenli',
        'feature_secure_desc': 'Verileriniz korunur, reklam yok',
        'feature_free': 'Ücretsiz',
        'feature_free_desc': 'Sınırsız indirme, gizli ücret yok',
        'pro_badge': 'PRO',
        'pro_title': 'Tube Grab Pro',
        'pro_subtitle': 'Daha hızlı indirme ve öncelikli kuyruk',
        'pro_benefit_1': 'Öncelikli indirme kuyruğu',
        'pro_benefit_2': '5 saniye bekleme süresi',
        'pro_benefit_3': 'Reklamsız deneyim',
        'pro_benefit_4': 'Yüksek kalite seçenekleri',
        'get_pro': 'Pro\'yu Al',
        'email_label': 'E-posta Adresiniz',
        'email_placeholder': 'ornek@email.com',
        'send_code': 'Kod Gönder',
        'code_label': '6 Haneli Kod',
        'code_placeholder': '000000',
        'verify_code': 'Doğrula',
        'copyright_title': 'Telif Hakkı Uyarısı',
        'copyright_text': 'Bu site üzerinden indirilen içeriklerin telif hakkı sorumluluğu tamamen kullanıcıya aittir. Tube Grab, kullanıcıların eylemlerinden sorumlu değildir. Lütfen yalnızca izin verilen içerikleri indirin.',
        'footer_text': '© 2024 Tube Grab. Tüm hakları saklıdır.',
        'queue_position': 'Kuyruk Pozisyonu',
        'estimated_time': 'Tahmini Süre',
        'seconds': 'saniye',
        'downloading': 'İndiriliyor...',
        'processing': 'İşleniyor...',
        'ready': 'Hazır!',
        'error': 'Hata',
        'success': 'Başarılı',
        'code_sent': 'Doğrulama kodu gönderildi!',
        'invalid_code': 'Geçersiz kod!',
        'pro_activated': 'Pro hesabınız aktifleştirildi!',
        'invalid_url': 'Geçersiz YouTube URL\'si',
        'download_started': 'İndirme başladı',
        'admin_panel': 'Yönetici Paneli',
        'smtp_settings': 'SMTP Ayarları',
        'email_templates': 'E-posta Şablonları',
        'test_email': 'Test Maili Gönder',
        'save_settings': 'Ayarları Kaydet',
        'language': 'Dil',
        'waiting': 'Bekleniyor...',
        'pro_user': 'Pro Kullanıcı',
        'normal_user': 'Normal Kullanıcı',
        'recipient_email': 'Alıcı E-posta',
        'recipient_placeholder': 'test@example.com'
    },
    'en': {
        'site_title': 'Tube Grab - YouTube Downloader',
        'hero_title': 'Download YouTube Videos',
        'hero_title_highlight': 'Easily',
        'hero_subtitle': 'High quality download in MP3 and MP4 format. Fast, secure and free.',
        'url_placeholder': 'Paste YouTube video URL...',
        'download_mp3': 'Download MP3',
        'download_mp4': 'Download MP4',
        'features_title': 'Features',
        'feature_fast': 'Fast Download',
        'feature_fast_desc': 'Instant download with high-speed servers',
        'feature_quality': 'High Quality',
        'feature_quality_desc': 'Best audio and video quality',
        'feature_secure': 'Secure',
        'feature_secure_desc': 'Your data is protected, no ads',
        'feature_free': 'Free',
        'feature_free_desc': 'Unlimited downloads, no hidden fees',
        'pro_badge': 'PRO',
        'pro_title': 'Tube Grab Pro',
        'pro_subtitle': 'Faster downloads and priority queue',
        'pro_benefit_1': 'Priority download queue',
        'pro_benefit_2': '5 seconds wait time',
        'pro_benefit_3': 'Ad-free experience',
        'pro_benefit_4': 'High quality options',
        'get_pro': 'Get Pro',
        'email_label': 'Your Email Address',
        'email_placeholder': 'example@email.com',
        'send_code': 'Send Code',
        'code_label': '6-Digit Code',
        'code_placeholder': '000000',
        'verify_code': 'Verify',
        'copyright_title': 'Copyright Notice',
        'copyright_text': 'The copyright responsibility of content downloaded through this site belongs entirely to the user. Tube Grab is not responsible for user actions. Please only download permitted content.',
        'footer_text': '© 2024 Tube Grab. All rights reserved.',
        'queue_position': 'Queue Position',
        'estimated_time': 'Estimated Time',
        'seconds': 'seconds',
        'downloading': 'Downloading...',
        'processing': 'Processing...',
        'ready': 'Ready!',
        'error': 'Error',
        'success': 'Success',
        'code_sent': 'Verification code sent!',
        'invalid_code': 'Invalid code!',
        'pro_activated': 'Your Pro account has been activated!',
        'invalid_url': 'Invalid YouTube URL',
        'download_started': 'Download started',
        'admin_panel': 'Admin Panel',
        'smtp_settings': 'SMTP Settings',
        'email_templates': 'Email Templates',
        'test_email': 'Send Test Email',
        'save_settings': 'Save Settings',
        'language': 'Language',
        'waiting': 'Waiting...',
        'pro_user': 'Pro User',
        'normal_user': 'Normal User',
        'recipient_email': 'Recipient Email',
        'recipient_placeholder': 'test@example.com'
    }
}


def generate_code():
    """6 haneli rastgele kod üret"""
    return ''.join(random.choices(string.digits, k=6))


def send_email(to_email, subject, html_body):
    """E-posta gönder"""
    try:
        if not SMTP_CONFIG['username'] or not SMTP_CONFIG['password']:
            return False, "SMTP yapılandırması eksik"
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{SMTP_CONFIG['from_name']} <{SMTP_CONFIG['from_email']}>"
        msg['To'] = to_email
        
        html_part = MIMEText(html_body, 'html', 'utf-8')
        msg.attach(html_part)
        
        with smtplib.SMTP(SMTP_CONFIG['host'], SMTP_CONFIG['port']) as server:
            server.starttls()
            server.login(SMTP_CONFIG['username'], SMTP_CONFIG['password'])
            server.sendmail(SMTP_CONFIG['from_email'], to_email, msg.as_string())
        
        return True, "E-posta gönderildi"
    except Exception as e:
        return False, str(e)


def is_valid_youtube_url(url):
    """YouTube URL doğrulama"""
    youtube_regex = r'(https?://)?(www\.)?(youtube|youtu|youtube-nocookie)\.(com|be)/(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})'
    return bool(re.match(youtube_regex, url))


def get_video_id(url):
    """YouTube video ID'sini al"""
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def download_video(task_id, url, format_type, is_pro):
    """Video indirme işlemi (arka planda)"""
    try:
        download_progress[task_id] = {
            'status': 'waiting',
            'progress': 0,
            'message': 'Kuyrukta bekleniyor...',
            'filename': None
        }
        
        # Pro kullanıcılar için 5 saniye, normal kullanıcılar için 10 saniye bekle
        wait_time = 5 if is_pro else 10
        
        for i in range(wait_time):
            download_progress[task_id]['message'] = f'Bekleniyor... {wait_time - i} saniye'
            download_progress[task_id]['progress'] = int((i / wait_time) * 30)
            time.sleep(1)
        
        download_progress[task_id]['status'] = 'downloading'
        download_progress[task_id]['message'] = 'İndiriliyor...'
        download_progress[task_id]['progress'] = 30
        
        # Dosya adı oluştur
        filename = f"{task_id}.{'mp3' if format_type == 'mp3' else 'mp4'}"
        filepath = os.path.join(DOWNLOAD_FOLDER, filename)
        
        # yt-dlp seçenekleri - Bot algılamayı aşmak için gelişmiş ayarlar
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'format': 'bestaudio/best' if format_type == 'mp3' else 'best[height<=720]',
            'outtmpl': filepath.replace('.mp3', '.%(ext)s').replace('.mp4', '.%(ext)s'),
            # Bot algılamayı aşmak için gelişmiş ayarlar
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            },
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web'],
                    'player_skip': ['webpage', 'configs'],
                }
            },
            'socket_timeout': 30,
            'retries': 5,
            'fragment_retries': 5,
            'skip_unavailable_fragments': True,
            'ignoreerrors': False,
            'no_check_certificates': True,
        }
        
        if format_type == 'mp3':
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        
        def progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    percent = d.get('_percent_str', '0%').replace('%', '').strip()
                    progress = min(30 + int(float(percent) * 0.6), 90)
                    download_progress[task_id]['progress'] = progress
                    download_progress[task_id]['message'] = f"İndiriliyor: {d.get('_percent_str', '0%')}"
                except:
                    pass
            elif d['status'] == 'finished':
                download_progress[task_id]['progress'] = 90
                download_progress[task_id]['message'] = 'İşleniyor...'
        
        ydl_opts['progress_hooks'] = [progress_hook]
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'video')
            
            # İndirilen dosyayı bul
            ext = 'mp3' if format_type == 'mp3' else info.get('ext', 'mp4')
            actual_filepath = filepath.replace('.mp3', f'.{ext}').replace('.mp4', f'.{ext}')
            
            # Dosya adını düzelt
            safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
            final_filename = f"{safe_title}.{ext}"
            final_filepath = os.path.join(DOWNLOAD_FOLDER, final_filename)
            
            if os.path.exists(actual_filepath) and actual_filepath != final_filepath:
                os.rename(actual_filepath, final_filepath)
            elif not os.path.exists(final_filepath):
                # Dosyayı bul
                for f in os.listdir(DOWNLOAD_FOLDER):
                    if task_id in f or (info.get('id', '') in f):
                        final_filepath = os.path.join(DOWNLOAD_FOLDER, f)
                        final_filename = f
                        break
        
        download_progress[task_id]['status'] = 'completed'
        download_progress[task_id]['progress'] = 100
        download_progress[task_id]['message'] = 'Hazır!'
        download_progress[task_id]['filename'] = final_filename
        download_progress[task_id]['filepath'] = final_filepath
        download_progress[task_id]['title'] = title
        
    except Exception as e:
        error_msg = str(e)
        
        # Özel hata mesajları
        if 'Sign in to confirm' in error_msg or 'bot' in error_msg.lower():
            error_msg = 'YouTube bot koruması aktif. Lütfen birkaç dakika sonra tekrar deneyin.'
        elif 'player response' in error_msg.lower():
            error_msg = 'Video bilgisi alınamadı. URL\'yi kontrol edin veya farklı bir video deneyin.'
        elif 'unavailable' in error_msg.lower():
            error_msg = 'Bu video kullanılamıyor veya bölgenizde engellenmiş.'
        
        download_progress[task_id]['status'] = 'error'
        download_progress[task_id]['progress'] = 0
        download_progress[task_id]['message'] = f'Hata: {error_msg}'


@app.route('/')
def index():
    lang = request.args.get('lang', session.get('lang', 'tr'))
    session['lang'] = lang
    return render_template('index.html', t=TRANSLATIONS.get(lang, TRANSLATIONS['tr']), lang=lang)


@app.route('/api/set-language', methods=['POST'])
def set_language():
    data = request.json
    lang = data.get('lang', 'tr')
    session['lang'] = lang
    return jsonify({'success': True, 'lang': lang})


@app.route('/api/send-verification', methods=['POST'])
def send_verification():
    data = request.json
    email = data.get('email', '').strip().lower()
    lang = session.get('lang', 'tr')
    
    if not email or '@' not in email:
        return jsonify({'success': False, 'message': 'Geçersiz e-posta adresi'})
    
    code = generate_code()
    verification_codes[email] = {
        'code': code,
        'created_at': datetime.now(),
        'expires_at': datetime.now() + timedelta(minutes=10)
    }
    
    # E-posta şablonunu al ve gönder
    template = EMAIL_TEMPLATES['verification'].get(lang, EMAIL_TEMPLATES['verification']['tr'])
    subject = template['subject']
    body = template['body'].replace('{code}', code).replace('{email}', email)
    
    success, message = send_email(email, subject, body)
    
    if success:
        return jsonify({
            'success': True, 
            'message': TRANSLATIONS[lang]['code_sent']
        })
    else:
        # SMTP yoksa bile demo modda çalış
        return jsonify({
            'success': True, 
            'message': f"{TRANSLATIONS[lang]['code_sent']} (Demo: {code})",
            'demo_code': code
        })


@app.route('/api/verify-code', methods=['POST'])
def verify_code():
    data = request.json
    email = data.get('email', '').strip().lower()
    code = data.get('code', '').strip()
    lang = session.get('lang', 'tr')
    
    if email in verification_codes:
        stored = verification_codes[email]
        if stored['code'] == code and datetime.now() < stored['expires_at']:
            # Pro kullanıcı olarak kaydet
            users_db[email] = {
                'is_pro': True,
                'activated_at': datetime.now().isoformat()
            }
            session['user_email'] = email
            session['is_pro'] = True
            del verification_codes[email]
            
            return jsonify({
                'success': True,
                'message': TRANSLATIONS[lang]['pro_activated']
            })
    
    return jsonify({
        'success': False,
        'message': TRANSLATIONS[lang]['invalid_code']
    })


@app.route('/api/check-pro', methods=['GET'])
def check_pro():
    email = session.get('user_email')
    is_pro = session.get('is_pro', False)
    
    if email and email in users_db:
        is_pro = users_db[email].get('is_pro', False)
    
    return jsonify({
        'is_pro': is_pro,
        'email': email
    })


@app.route('/api/video-info', methods=['POST'])
def get_video_info():
    data = request.json
    url = data.get('url', '')
    
    if not is_valid_youtube_url(url):
        return jsonify({'success': False, 'message': 'Geçersiz YouTube URL\'si'})
    
    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            }
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            return jsonify({
                'success': True,
                'info': {
                    'title': info.get('title', 'Bilinmeyen'),
                    'thumbnail': info.get('thumbnail', ''),
                    'duration': info.get('duration', 0),
                    'channel': info.get('channel', info.get('uploader', 'Bilinmeyen')),
                    'view_count': info.get('view_count', 0)
                }
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        })


@app.route('/api/download', methods=['POST'])
def start_download():
    data = request.json
    url = data.get('url', '')
    format_type = data.get('format', 'mp3')
    lang = session.get('lang', 'tr')
    
    if not is_valid_youtube_url(url):
        return jsonify({
            'success': False,
            'message': TRANSLATIONS[lang]['invalid_url']
        })
    
    is_pro = session.get('is_pro', False)
    task_id = str(uuid.uuid4())[:8]
    
    # Kuyruk pozisyonu hesapla
    active_downloads = len([d for d in download_progress.values() if d.get('status') in ['waiting', 'downloading']])
    queue_position = active_downloads + 1
    
    # Pro kullanıcılar öncelikli
    if is_pro:
        queue_position = max(1, queue_position - 2)
    
    download_queue[task_id] = {
        'url': url,
        'format': format_type,
        'is_pro': is_pro,
        'queue_position': queue_position,
        'created_at': datetime.now().isoformat()
    }
    
    # Arka planda indirme başlat
    thread = threading.Thread(target=download_video, args=(task_id, url, format_type, is_pro))
    thread.daemon = True
    thread.start()
    
    wait_time = 5 if is_pro else 10
    
    return jsonify({
        'success': True,
        'task_id': task_id,
        'queue_position': queue_position,
        'estimated_time': wait_time + 30,  # Bekleme + tahmini indirme
        'is_pro': is_pro,
        'message': TRANSLATIONS[lang]['download_started']
    })


@app.route('/api/progress/<task_id>', methods=['GET'])
def get_progress(task_id):
    if task_id in download_progress:
        return jsonify({
            'success': True,
            **download_progress[task_id]
        })
    return jsonify({
        'success': False,
        'message': 'İndirme bulunamadı'
    })


@app.route('/api/download-file/<task_id>', methods=['GET'])
def download_file(task_id):
    if task_id in download_progress:
        progress = download_progress[task_id]
        if progress.get('status') == 'completed' and progress.get('filepath'):
            filepath = progress['filepath']
            filename = progress.get('filename', 'download')
            
            if os.path.exists(filepath):
                return send_file(
                    filepath,
                    as_attachment=True,
                    download_name=filename
                )
    
    return jsonify({'success': False, 'message': 'Dosya bulunamadı'}), 404


@app.route('/api/send-test-email', methods=['POST'])
def send_test_email():
    data = request.json
    recipient = data.get('recipient', '').strip()
    lang = session.get('lang', 'tr')
    
    if not recipient or '@' not in recipient:
        return jsonify({'success': False, 'message': 'Geçersiz alıcı e-posta adresi'})
    
    test_code = '123456'
    template = EMAIL_TEMPLATES['verification'].get(lang, EMAIL_TEMPLATES['verification']['tr'])
    subject = f"[TEST] {template['subject']}"
    body = template['body'].replace('{code}', test_code).replace('{email}', recipient)
    
    success, message = send_email(recipient, subject, body)
    
    return jsonify({
        'success': success,
        'message': message if not success else f'Test e-postası {recipient} adresine gönderildi!'
    })


@app.route('/api/save-smtp-settings', methods=['POST'])
def save_smtp_settings():
    data = request.json
    
    # Gerçek uygulamada bu veritabanına kaydedilmeli
    SMTP_CONFIG['host'] = data.get('host', SMTP_CONFIG['host'])
    SMTP_CONFIG['port'] = int(data.get('port', SMTP_CONFIG['port']))
    SMTP_CONFIG['username'] = data.get('username', SMTP_CONFIG['username'])
    SMTP_CONFIG['password'] = data.get('password', SMTP_CONFIG['password'])
    SMTP_CONFIG['from_email'] = data.get('from_email', SMTP_CONFIG['from_email'])
    SMTP_CONFIG['from_name'] = data.get('from_name', SMTP_CONFIG['from_name'])
    
    return jsonify({'success': True, 'message': 'SMTP ayarları kaydedildi'})


@app.route('/api/save-email-template', methods=['POST'])
def save_email_template():
    data = request.json
    lang = data.get('lang', 'tr')
    template_type = data.get('type', 'verification')
    subject = data.get('subject', '')
    body = data.get('body', '')
    
    if template_type in EMAIL_TEMPLATES and lang in EMAIL_TEMPLATES[template_type]:
        EMAIL_TEMPLATES[template_type][lang]['subject'] = subject
        EMAIL_TEMPLATES[template_type][lang]['body'] = body
    
    return jsonify({'success': True, 'message': 'E-posta şablonu kaydedildi'})


@app.route('/api/get-email-template', methods=['GET'])
def get_email_template():
    lang = request.args.get('lang', 'tr')
    template_type = request.args.get('type', 'verification')
    
    if template_type in EMAIL_TEMPLATES and lang in EMAIL_TEMPLATES[template_type]:
        return jsonify({
            'success': True,
            'template': EMAIL_TEMPLATES[template_type][lang]
        })
    
    return jsonify({'success': False, 'message': 'Şablon bulunamadı'})


@app.route('/admin')
def admin_panel():
    lang = session.get('lang', 'tr')
    return render_template('admin.html', t=TRANSLATIONS.get(lang, TRANSLATIONS['tr']), lang=lang)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
