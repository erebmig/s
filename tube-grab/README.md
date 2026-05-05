# 🎵 Tube Grab - YouTube MP3/MP4 İndirici

Modern, hızlı ve güvenli YouTube video indirme uygulaması.

![Tube Grab](https://img.shields.io/badge/Tube%20Grab-YouTube%20Downloader-00d4ff?style=for-the-badge)

## ✨ Özellikler

- 🎵 **MP3 İndirme** - Yüksek kaliteli ses dosyaları
- 🎬 **MP4 İndirme** - Video indirme desteği
- ⚡ **Kuyruk Sistemi** - İndirme kuyruğu ve ilerleme takibi
- 👑 **Pro Üyelik** - E-posta doğrulaması ile öncelikli indirme
- 🌍 **Çoklu Dil** - Türkçe ve İngilizce dil desteği
- 📧 **SMTP Ayarları** - Özelleştirilebilir e-posta şablonları
- 🎨 **Modern Tasarım** - Responsive ve göz alıcı arayüz

## 🚀 Kurulum

### Yerel Geliştirme

```bash
# Repoyu klonla
git clone https://github.com/kullaniciadi/tube-grab.git
cd tube-grab

# Sanal ortam oluştur
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt

# Uygulamayı çalıştır
python app.py
```

### Render.com'a Deploy

1. GitHub'a push edin
2. [Render Dashboard](https://dashboard.render.com)'a gidin
3. "New Web Service" seçin
4. GitHub reponuzu bağlayın
5. Environment: Docker seçin
6. Deploy!

## ⚙️ Ortam Değişkenleri

| Değişken | Açıklama | Varsayılan |
|----------|----------|------------|
| `SECRET_KEY` | Flask gizli anahtar | Auto-generated |
| `SMTP_HOST` | SMTP sunucu adresi | smtp.gmail.com |
| `SMTP_PORT` | SMTP port | 587 |
| `SMTP_USERNAME` | SMTP kullanıcı adı | - |
| `SMTP_PASSWORD` | SMTP şifresi (uygulama şifresi) | - |
| `SMTP_FROM_EMAIL` | Gönderen e-posta | - |
| `SMTP_FROM_NAME` | Gönderen adı | Tube Grab |

### Gmail SMTP Ayarları

1. Google Hesabı > Güvenlik > 2 Adımlı Doğrulama'yı etkinleştirin
2. Uygulama Şifreleri > Yeni şifre oluşturun
3. Bu şifreyi `SMTP_PASSWORD` olarak kullanın

## 📁 Proje Yapısı

```
tube-grab/
├── app.py                 # Ana Flask uygulaması
├── requirements.txt       # Python bağımlılıkları
├── Dockerfile            # Docker yapılandırması
├── render.yaml           # Render.com blueprint
├── static/
│   ├── css/
│   │   └── style.css     # Ana stil dosyası
│   └── js/
│       └── app.js        # Frontend JavaScript
└── templates/
    ├── index.html        # Ana sayfa şablonu
    └── admin.html        # Yönetici paneli
```

## 🔧 API Endpoints

| Endpoint | Metod | Açıklama |
|----------|-------|----------|
| `/` | GET | Ana sayfa |
| `/admin` | GET | Yönetici paneli |
| `/api/video-info` | POST | Video bilgisi al |
| `/api/download` | POST | İndirme başlat |
| `/api/progress/<task_id>` | GET | İndirme durumu |
| `/api/download-file/<task_id>` | GET | Dosyayı indir |
| `/api/send-verification` | POST | Doğrulama kodu gönder |
| `/api/verify-code` | POST | Kodu doğrula |
| `/api/check-pro` | GET | Pro durumu kontrol |

## 👑 Pro Üyelik

Pro üyeler şu avantajlara sahiptir:

- ⏱️ **5 saniye** bekleme süresi (normal: 10 saniye)
- 🥇 Öncelikli indirme kuyruğu
- 🚫 Reklamsız deneyim

## ⚠️ Telif Hakkı Uyarısı

Bu uygulama üzerinden indirilen içeriklerin telif hakkı sorumluluğu tamamen kullanıcıya aittir. Tube Grab, kullanıcıların eylemlerinden sorumlu değildir. Lütfen yalnızca izin verilen içerikleri indirin.

## 📄 Lisans

MIT License - Detaylar için [LICENSE](LICENSE) dosyasına bakın.

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing`)
3. Commit edin (`git commit -m 'Add amazing feature'`)
4. Push edin (`git push origin feature/amazing`)
5. Pull Request açın

---

<p align="center">
  Made with ❤️ by Tube Grab Team
</p>
