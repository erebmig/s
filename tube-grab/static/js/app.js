// ============================================
// Tube Grab - Main Application JavaScript
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    // Elements
    const videoUrlInput = document.getElementById('videoUrl');
    const pasteBtn = document.getElementById('pasteBtn');
    const mp3Btn = document.getElementById('mp3Btn');
    const mp4Btn = document.getElementById('mp4Btn');
    const videoPreview = document.getElementById('videoPreview');
    const previewThumbnail = document.getElementById('previewThumbnail');
    const previewTitle = document.getElementById('previewTitle');
    const previewChannel = document.getElementById('previewChannel');
    const progressSection = document.getElementById('progressSection');
    const progressBar = document.getElementById('progressBar');
    const progressPercent = document.getElementById('progressPercent');
    const progressMessage = document.getElementById('progressMessage');
    const statusText = document.getElementById('statusText');
    const queuePosition = document.getElementById('queuePosition');
    const userTypeBadge = document.getElementById('userTypeBadge');
    const userTypeText = document.getElementById('userTypeText');
    const downloadReadyBtn = document.getElementById('downloadReadyBtn');
    const downloadFileName = document.getElementById('downloadFileName');
    const proStatusBtn = document.getElementById('proStatusBtn');
    const proStatusText = document.getElementById('proStatusText');
    const proEmail = document.getElementById('proEmail');
    const sendCodeBtn = document.getElementById('sendCodeBtn');
    const emailStep = document.getElementById('emailStep');
    const codeStep = document.getElementById('codeStep');
    const codeInputs = document.querySelectorAll('.code-input');
    const verifyCodeBtn = document.getElementById('verifyCodeBtn');
    const formMessage = document.getElementById('formMessage');
    const langBtns = document.querySelectorAll('.lang-btn');
    
    let currentTaskId = null;
    let progressInterval = null;
    let isPro = false;
    let userEmail = '';
    
    // ============================================
    // Dil Değiştirme
    // ============================================
    
    langBtns.forEach(btn => {
        btn.addEventListener('click', async () => {
            const lang = btn.dataset.lang;
            
            try {
                await fetch('/api/set-language', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ lang })
                });
                
                window.location.href = `/?lang=${lang}`;
            } catch (error) {
                console.error('Dil değiştirme hatası:', error);
            }
        });
    });
    
    // ============================================
    // Pro Durumu Kontrolü
    // ============================================
    
    async function checkProStatus() {
        try {
            const response = await fetch('/api/check-pro');
            const data = await response.json();
            
            isPro = data.is_pro;
            userEmail = data.email || '';
            
            updateProUI();
        } catch (error) {
            console.error('Pro durumu kontrol hatası:', error);
        }
    }
    
    function updateProUI() {
        if (isPro) {
            proStatusBtn.classList.add('active');
            proStatusText.textContent = 'PRO ✓';
            userTypeBadge.classList.add('pro');
            userTypeText.textContent = window.TRANSLATIONS.pro_user;
        } else {
            proStatusBtn.classList.remove('active');
            proStatusText.textContent = window.TRANSLATIONS.get_pro;
            userTypeBadge.classList.remove('pro');
            userTypeText.textContent = window.TRANSLATIONS.normal_user;
        }
    }
    
    // ============================================
    // Yapıştır Butonu
    // ============================================
    
    pasteBtn.addEventListener('click', async () => {
        try {
            const text = await navigator.clipboard.readText();
            videoUrlInput.value = text;
            videoUrlInput.dispatchEvent(new Event('input'));
        } catch (error) {
            showToast('Pano erişimi reddedildi', 'error');
        }
    });
    
    // ============================================
    // URL Değişikliği - Video Önizleme
    // ============================================
    
    let debounceTimer;
    
    videoUrlInput.addEventListener('input', () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(async () => {
            const url = videoUrlInput.value.trim();
            
            if (isValidYouTubeUrl(url)) {
                await getVideoInfo(url);
            } else {
                videoPreview.style.display = 'none';
            }
        }, 500);
    });
    
    function isValidYouTubeUrl(url) {
        const pattern = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+/;
        return pattern.test(url);
    }
    
    async function getVideoInfo(url) {
        try {
            const response = await fetch('/api/video-info', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url })
            });
            
            const data = await response.json();
            
            if (data.success) {
                previewThumbnail.src = data.info.thumbnail;
                previewTitle.textContent = data.info.title;
                previewChannel.textContent = data.info.channel;
                videoPreview.style.display = 'flex';
            } else {
                videoPreview.style.display = 'none';
            }
        } catch (error) {
            console.error('Video bilgisi alınamadı:', error);
            videoPreview.style.display = 'none';
        }
    }
    
    // ============================================
    // İndirme Başlatma
    // ============================================
    
    mp3Btn.addEventListener('click', () => startDownload('mp3'));
    mp4Btn.addEventListener('click', () => startDownload('mp4'));
    
    async function startDownload(format) {
        const url = videoUrlInput.value.trim();
        
        if (!url) {
            showToast(window.TRANSLATIONS.invalid_url, 'error');
            return;
        }
        
        if (!isValidYouTubeUrl(url)) {
            showToast(window.TRANSLATIONS.invalid_url, 'error');
            return;
        }
        
        // Progress bölümünü göster
        progressSection.style.display = 'block';
        downloadReadyBtn.style.display = 'none';
        resetProgress();
        
        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, format })
            });
            
            const data = await response.json();
            
            if (data.success) {
                currentTaskId = data.task_id;
                queuePosition.textContent = data.queue_position;
                
                if (data.is_pro) {
                    userTypeBadge.classList.add('pro');
                    userTypeText.textContent = window.TRANSLATIONS.pro_user;
                }
                
                // İlerleme takibi başlat
                startProgressTracking();
            } else {
                showToast(data.message, 'error');
                progressSection.style.display = 'none';
            }
        } catch (error) {
            console.error('İndirme başlatma hatası:', error);
            showToast(window.TRANSLATIONS.error, 'error');
            progressSection.style.display = 'none';
        }
    }
    
    function resetProgress() {
        progressBar.style.width = '0%';
        progressPercent.textContent = '0%';
        progressMessage.textContent = window.TRANSLATIONS.waiting;
        statusText.textContent = window.TRANSLATIONS.waiting;
        queuePosition.textContent = '1';
    }
    
    function startProgressTracking() {
        if (progressInterval) {
            clearInterval(progressInterval);
        }
        
        progressInterval = setInterval(async () => {
            if (!currentTaskId) return;
            
            try {
                const response = await fetch(`/api/progress/${currentTaskId}`);
                const data = await response.json();
                
                if (data.success) {
                    updateProgressUI(data);
                    
                    if (data.status === 'completed' || data.status === 'error') {
                        clearInterval(progressInterval);
                        progressInterval = null;
                    }
                }
            } catch (error) {
                console.error('İlerleme kontrolü hatası:', error);
            }
        }, 500);
    }
    
    function updateProgressUI(data) {
        const progress = data.progress || 0;
        progressBar.style.width = `${progress}%`;
        progressPercent.textContent = `${progress}%`;
        progressMessage.textContent = data.message || '';
        
        switch (data.status) {
            case 'waiting':
                statusText.textContent = window.TRANSLATIONS.waiting;
                break;
            case 'downloading':
                statusText.textContent = window.TRANSLATIONS.downloading;
                break;
            case 'completed':
                statusText.textContent = window.TRANSLATIONS.ready;
                downloadReadyBtn.style.display = 'flex';
                downloadFileName.textContent = data.title || 'İndir';
                
                // İndirme linkini ayarla
                downloadReadyBtn.onclick = () => {
                    window.location.href = `/api/download-file/${currentTaskId}`;
                };
                
                showToast(window.TRANSLATIONS.success, 'success');
                break;
            case 'error':
                statusText.textContent = window.TRANSLATIONS.error;
                progressBar.style.background = 'var(--error)';
                showToast(data.message, 'error');
                break;
        }
    }
    
    // ============================================
    // Pro Doğrulama
    // ============================================
    
    // Pro butonuna tıklama - Pro bölümüne kaydır
    proStatusBtn.addEventListener('click', () => {
        if (!isPro) {
            document.getElementById('proSection').scrollIntoView({ behavior: 'smooth' });
        }
    });
    
    // Kod gönder
    sendCodeBtn.addEventListener('click', async () => {
        const email = proEmail.value.trim();
        
        if (!email || !email.includes('@')) {
            showFormMessage('Geçerli bir e-posta adresi girin', 'error');
            return;
        }
        
        sendCodeBtn.disabled = true;
        sendCodeBtn.innerHTML = '<svg class="spinner" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" fill="none" stroke-dasharray="60" stroke-dashoffset="20"/></svg> Gönderiliyor...';
        
        try {
            const response = await fetch('/api/send-verification', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email })
            });
            
            const data = await response.json();
            
            if (data.success) {
                emailStep.style.display = 'none';
                codeStep.style.display = 'block';
                userEmail = email;
                showFormMessage(data.message, 'success');
                
                // Demo modda kodu göster
                if (data.demo_code) {
                    showToast(`Demo Kod: ${data.demo_code}`, 'success');
                }
                
                // İlk input'a odaklan
                codeInputs[0].focus();
            } else {
                showFormMessage(data.message, 'error');
            }
        } catch (error) {
            showFormMessage('Bir hata oluştu', 'error');
        } finally {
            sendCodeBtn.disabled = false;
            sendCodeBtn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/></svg> ${window.TRANSLATIONS.send_code}`;
        }
    });
    
    // Kod inputları - otomatik geçiş
    codeInputs.forEach((input, index) => {
        input.addEventListener('input', (e) => {
            const value = e.target.value;
            
            if (value && index < codeInputs.length - 1) {
                codeInputs[index + 1].focus();
            }
            
            // Tüm inputlar dolduysa doğrula
            const code = Array.from(codeInputs).map(i => i.value).join('');
            if (code.length === 6) {
                verifyCode(code);
            }
        });
        
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Backspace' && !input.value && index > 0) {
                codeInputs[index - 1].focus();
            }
        });
        
        // Yapıştırma desteği
        input.addEventListener('paste', (e) => {
            e.preventDefault();
            const pastedData = e.clipboardData.getData('text').slice(0, 6);
            
            pastedData.split('').forEach((char, i) => {
                if (codeInputs[i]) {
                    codeInputs[i].value = char;
                }
            });
            
            const lastIndex = Math.min(pastedData.length, 6) - 1;
            if (codeInputs[lastIndex]) {
                codeInputs[lastIndex].focus();
            }
            
            if (pastedData.length === 6) {
                verifyCode(pastedData);
            }
        });
    });
    
    // Doğrula butonuna tıklama
    verifyCodeBtn.addEventListener('click', () => {
        const code = Array.from(codeInputs).map(i => i.value).join('');
        verifyCode(code);
    });
    
    async function verifyCode(code) {
        if (code.length !== 6) {
            showFormMessage('6 haneli kodu girin', 'error');
            return;
        }
        
        verifyCodeBtn.disabled = true;
        verifyCodeBtn.innerHTML = '<svg class="spinner" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" fill="none" stroke-dasharray="60" stroke-dashoffset="20"/></svg> Doğrulanıyor...';
        
        try {
            const response = await fetch('/api/verify-code', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: userEmail, code })
            });
            
            const data = await response.json();
            
            if (data.success) {
                isPro = true;
                updateProUI();
                showFormMessage(data.message, 'success');
                showToast(window.TRANSLATIONS.pro_activated, 'success');
                
                // Formu gizle
                setTimeout(() => {
                    document.getElementById('proForm').innerHTML = `
                        <div class="form-message success">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:24px;height:24px;margin-right:8px;">
                                <polyline points="20 6 9 17 4 12"/>
                            </svg>
                            Pro hesabınız aktif! (${userEmail})
                        </div>
                    `;
                }, 1500);
            } else {
                showFormMessage(data.message, 'error');
                // Inputları temizle
                codeInputs.forEach(input => input.value = '');
                codeInputs[0].focus();
            }
        } catch (error) {
            showFormMessage('Bir hata oluştu', 'error');
        } finally {
            verifyCodeBtn.disabled = false;
            verifyCodeBtn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg> ${window.TRANSLATIONS.verify_code}`;
        }
    }
    
    function showFormMessage(message, type) {
        formMessage.textContent = message;
        formMessage.className = `form-message ${type}`;
        formMessage.style.display = 'block';
        
        setTimeout(() => {
            formMessage.style.display = 'none';
        }, 5000);
    }
    
    // ============================================
    // Toast Bildirimi
    // ============================================
    
    function showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        const toastMessage = document.getElementById('toastMessage');
        const toastIcon = document.getElementById('toastIcon');
        
        toastMessage.textContent = message;
        toast.className = `toast show ${type}`;
        
        toastIcon.innerHTML = type === 'success' 
            ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>'
            : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>';
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 4000);
    }
    
    // ============================================
    // Sayfa Yüklendiğinde
    // ============================================
    
    checkProStatus();
});
