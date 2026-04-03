(function () {
  window.__loginScriptLoaded = true;
  const loginForm = document.getElementById('loginForm');
  const errorAlert = document.getElementById('errorAlert');
  const errorMessage = document.getElementById('errorMessage');
  const loading = document.querySelector('.loading');
  const loginText = document.getElementById('loginText');
  const loginSubmitBtn = document.getElementById('loginSubmitBtn');

  let securityCaptchaId = null;
  let emailSecurityCaptchaId = null;
  let loginCaptchaEnabled = true;

  let captchaVerified = false;
  let countdownTimer = null;
  let countdownSeconds = 0;
  let sessionId = buildSessionId();

  function buildSessionId() {
    return `session_${Math.random().toString(36).slice(2)}_${Date.now()}`;
  }

  function showError(message) {
    errorMessage.textContent = message || '操作失败';
    errorAlert.classList.remove('d-none');
  }

  function hideError() {
    errorAlert.classList.add('d-none');
  }

  function setLoading(isLoading) {
    if (isLoading) {
      loading.classList.add('show');
      loginText.textContent = '登录中...';
      if (loginSubmitBtn) loginSubmitBtn.disabled = true;
    } else {
      loading.classList.remove('show');
      loginText.textContent = '登录';
      if (loginSubmitBtn) loginSubmitBtn.disabled = false;
    }
  }

  function getSelectedLoginType() {
    return document.querySelector('input[name="loginType"]:checked')?.value || 'username';
  }

  function validateEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email || '');
  }

  async function getJsonSafe(response) {
    try {
      return await response.json();
    } catch (_) {
      const text = await response.text();
      throw new Error(`服务响应解析失败（HTTP ${response.status}）${text ? `: ${text.slice(0, 120)}` : ''}`);
    }
  }

  async function checkLoginCaptchaEnabled() {
    try {
      const resp = await fetch('/api/login-captcha-enabled');
      const data = await getJsonSafe(resp);
      loginCaptchaEnabled = !!data.enabled;
    } catch (e) {
      console.error('读取登录验证码开关失败:', e);
      loginCaptchaEnabled = true;
    }
    applyCaptchaVisibility();
  }

  function applyCaptchaVisibility() {
    const loginType = getSelectedLoginType();
    const usernameCaptcha = document.getElementById('securityCaptchaSection');
    const emailCaptcha = document.getElementById('emailSecurityCaptchaSection');

    if (!loginCaptchaEnabled) {
      usernameCaptcha.style.display = 'none';
      emailCaptcha.style.display = 'none';
      return;
    }

    usernameCaptcha.style.display = loginType === 'username' ? 'block' : 'none';
    emailCaptcha.style.display = loginType === 'email-password' ? 'block' : 'none';
  }

  async function loadBinaryCaptcha(imageId, loadingId, setCaptchaId) {
    const img = document.getElementById(imageId);
    const spin = document.getElementById(loadingId);
    spin.style.display = 'block';
    img.style.opacity = '0.5';

    try {
      const resp = await fetch('/captcha/generate');
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      setCaptchaId(resp.headers.get('X-Captcha-Id') || null);
      const blob = await resp.blob();
      img.src = URL.createObjectURL(blob);
    } catch (e) {
      console.error('加载安全验证码失败:', e);
      showError('验证码加载失败，请点击验证码图片刷新后重试');
    } finally {
      spin.style.display = 'none';
      img.style.opacity = '1';
    }
  }

  async function loadSecurityCaptcha() {
    await loadBinaryCaptcha('securityCaptchaImage', 'securityCaptchaLoading', (v) => {
      securityCaptchaId = v;
    });
    document.getElementById('securityCaptchaCode').value = '';
  }

  async function loadEmailSecurityCaptcha() {
    await loadBinaryCaptcha('emailSecurityCaptchaImage', 'emailSecurityCaptchaLoading', (v) => {
      emailSecurityCaptchaId = v;
    });
    document.getElementById('emailSecurityCaptchaCode').value = '';
  }

  async function loadGraphicCaptcha() {
    const captchaImage = document.getElementById('captchaImage');
    const captchaLoading = document.getElementById('captchaLoading');
    const captchaStatus = document.getElementById('captchaStatus');

    captchaLoading.style.display = 'block';
    captchaImage.style.display = 'none';

    try {
      const resp = await fetch('/generate-captcha', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      });
      const result = await getJsonSafe(resp);
      if (!result.success || !result.captcha_image) {
        throw new Error(result.message || '图形验证码返回异常');
      }

      captchaImage.src = result.captcha_image;
      captchaStatus.textContent = '请输入图形验证码，点击图片可刷新';
      captchaVerified = false;
      updateSendCodeButton();
    } catch (e) {
      console.error('加载图形验证码失败:', e);
      captchaStatus.textContent = '图形验证码加载失败，请刷新页面重试';
      captchaVerified = false;
      updateSendCodeButton();
    } finally {
      captchaLoading.style.display = 'none';
      captchaImage.style.display = 'block';
    }
  }

  async function verifyGraphicCaptcha() {
    const code = document.getElementById('captchaCode').value.trim();
    const statusEl = document.getElementById('captchaStatus');
    if (!code || code.length < 4) {
      captchaVerified = false;
      statusEl.textContent = '请输入4位图形验证码';
      updateSendCodeButton();
      return;
    }

    try {
      const resp = await fetch('/verify-captcha', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, captcha_code: code }),
      });
      const result = await getJsonSafe(resp);
      if (result.success) {
        captchaVerified = true;
        statusEl.innerHTML = '<span style="color:#198754;">✓ 图形验证码验证成功</span>';
      } else {
        captchaVerified = false;
        statusEl.innerHTML = '<span style="color:#dc3545;">✗ 图形验证码错误，请重试</span>';
        await loadGraphicCaptcha();
      }
    } catch (e) {
      console.error('验证图形验证码失败:', e);
      captchaVerified = false;
      statusEl.innerHTML = '<span style="color:#dc3545;">验证失败，请检查网络</span>';
    }
    updateSendCodeButton();
  }

  function updateSendCodeButton() {
    const email = document.getElementById('emailForCode').value.trim();
    const sendBtn = document.getElementById('sendCodeBtn');
    const codeStatus = document.getElementById('codeStatus');

    if (countdownSeconds > 0) return;

    if (captchaVerified && email && validateEmail(email)) {
      sendBtn.disabled = false;
      codeStatus.textContent = '可以发送邮箱验证码';
    } else {
      sendBtn.disabled = true;
      if (!captchaVerified) codeStatus.textContent = '请先验证图形验证码';
      else if (!email) codeStatus.textContent = '请先输入邮箱地址';
      else codeStatus.textContent = '请输入正确的邮箱地址';
    }
  }

  function startCountdown() {
    const sendBtn = document.getElementById('sendCodeBtn');
    const codeStatus = document.getElementById('codeStatus');

    countdownSeconds = 60;
    sendBtn.disabled = true;
    sendBtn.textContent = `重新发送(${countdownSeconds}s)`;
    codeStatus.textContent = `验证码已发送，请在${countdownSeconds}秒后重试`;

    if (countdownTimer) clearInterval(countdownTimer);
    countdownTimer = setInterval(() => {
      countdownSeconds -= 1;
      if (countdownSeconds <= 0) {
        clearInterval(countdownTimer);
        countdownTimer = null;
        countdownSeconds = 0;
        sendBtn.textContent = '发送验证码';
        updateSendCodeButton();
        return;
      }
      sendBtn.textContent = `重新发送(${countdownSeconds}s)`;
      codeStatus.textContent = `验证码已发送，请在${countdownSeconds}秒后重试`;
    }, 1000);
  }

  async function sendVerificationCode() {
    hideError();
    const email = document.getElementById('emailForCode').value.trim();
    if (!captchaVerified) {
      showError('请先通过图形验证码验证');
      return;
    }
    if (!validateEmail(email)) {
      showError('请输入正确的邮箱地址');
      return;
    }

    try {
      const resp = await fetch('/send-verification-code', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });
      const result = await getJsonSafe(resp);
      if (!result.success) {
        showError(result.message || '发送验证码失败');
        return;
      }
      startCountdown();
    } catch (e) {
      console.error('发送邮箱验证码失败:', e);
      showError('发送验证码失败，请稍后重试');
    }
  }

  async function checkRegistrationStatus() {
    try {
      const resp = await fetch('/registration-status');
      if (!resp.ok) return;
      const data = await getJsonSafe(resp);
      const registerSection = document.getElementById('registerSection');
      registerSection.style.display = data.enabled ? 'block' : 'none';
    } catch (e) {
      console.warn('读取注册开关失败:', e);
    }
  }

  async function checkLoginInfoStatus() {
    try {
      const resp = await fetch('/login-info-status');
      if (!resp.ok) return;
      const data = await getJsonSafe(resp);
      const defaultInfo = document.getElementById('defaultLoginInfo');
      defaultInfo.style.display = data.enabled ? 'block' : 'none';
    } catch (e) {
      console.warn('读取默认账号显示开关失败:', e);
    }
  }

  function switchLoginType() {
    const loginType = getSelectedLoginType();
    document.querySelectorAll('.login-form-section').forEach((section) => {
      section.style.display = 'none';
    });

    if (loginType === 'username') {
      document.getElementById('usernameLoginForm').style.display = 'block';
      if (loginCaptchaEnabled) loadSecurityCaptcha();
    } else if (loginType === 'email-password') {
      document.getElementById('emailPasswordLoginForm').style.display = 'block';
      if (loginCaptchaEnabled) loadEmailSecurityCaptcha();
    } else {
      document.getElementById('emailCodeLoginForm').style.display = 'block';
      loadGraphicCaptcha();
    }

    applyCaptchaVisibility();
    hideError();
  }

  async function submitLogin(event) {
    event.preventDefault();
    hideError();
    setLoading(true);

    try {
      const loginType = getSelectedLoginType();
      let loginData = {};

      if (loginType === 'username') {
        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;
        if (!username || !password) {
          showError('请输入用户名和密码');
          return;
        }
        loginData = { username, password };

        if (loginCaptchaEnabled) {
          const captchaCode = document.getElementById('securityCaptchaCode').value.trim();
          if (!captchaCode) {
            showError('请输入验证码');
            return;
          }
          if (!securityCaptchaId) {
            showError('验证码尚未加载完成，请点击验证码图片刷新后重试');
            await loadSecurityCaptcha();
            return;
          }
          loginData.captcha_id = securityCaptchaId;
          loginData.captcha_code = captchaCode;
        }
      } else if (loginType === 'email-password') {
        const email = document.getElementById('emailForPassword').value.trim();
        const password = document.getElementById('emailPassword').value;
        if (!email || !password) {
          showError('请输入邮箱和密码');
          return;
        }
        if (!validateEmail(email)) {
          showError('请输入正确的邮箱地址');
          return;
        }
        loginData = { email, password };

        if (loginCaptchaEnabled) {
          const captchaCode = document.getElementById('emailSecurityCaptchaCode').value.trim();
          if (!captchaCode) {
            showError('请输入验证码');
            return;
          }
          if (!emailSecurityCaptchaId) {
            showError('验证码尚未加载完成，请点击验证码图片刷新后重试');
            await loadEmailSecurityCaptcha();
            return;
          }
          loginData.captcha_id = emailSecurityCaptchaId;
          loginData.captcha_code = captchaCode;
        }
      } else {
        const email = document.getElementById('emailForCode').value.trim();
        const verificationCode = document.getElementById('verificationCode').value.trim();
        if (!captchaVerified) {
          showError('请先通过图形验证码验证');
          return;
        }
        if (!validateEmail(email)) {
          showError('请输入正确的邮箱地址');
          return;
        }
        if (verificationCode.length !== 6) {
          showError('请输入6位邮箱验证码');
          return;
        }
        loginData = { email, verification_code: verificationCode };
      }

      const resp = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(loginData),
      });
      const result = await getJsonSafe(resp);

      if (!result.success) {
        showError(result.message || `登录失败（HTTP ${resp.status}）`);
        if (loginCaptchaEnabled) {
          if (loginType === 'username') await loadSecurityCaptcha();
          if (loginType === 'email-password') await loadEmailSecurityCaptcha();
        }
        return;
      }

      localStorage.setItem('auth_token', result.token);
      localStorage.setItem(
        'user_info',
        JSON.stringify({
          user_id: result.user_id,
          username: result.username,
          is_admin: result.is_admin,
        }),
      );

      const redirectUrl = localStorage.getItem('redirectAfterLogin');
      if (redirectUrl) {
        localStorage.removeItem('redirectAfterLogin');
        window.location.replace(redirectUrl);
      } else {
        window.location.replace('/admin');
      }
    } catch (e) {
      console.error('登录请求异常:', e);
      showError(e.message || '登录失败，请检查网络连接');
    } finally {
      setLoading(false);
    }
  }

  async function verifyExistingToken() {
    const token = localStorage.getItem('auth_token');
    if (!token) return;
    try {
      const resp = await fetch('/verify', {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await getJsonSafe(resp);
      if (data.authenticated) {
        window.location.replace('/admin');
      } else {
        localStorage.removeItem('auth_token');
      }
    } catch (_) {
      localStorage.removeItem('auth_token');
    }
  }

  function fillDefaultCredentials() {
    document.getElementById('username').value = 'admin';
    document.getElementById('password').value = 'admin123';
    hideError();
  }

  // expose to inline onclick handlers
  window.refreshSecurityCaptcha = () => loadSecurityCaptcha();
  window.refreshEmailSecurityCaptcha = () => loadEmailSecurityCaptcha();
  window.refreshCaptcha = () => loadGraphicCaptcha();
  window.sendVerificationCode = () => sendVerificationCode();
  window.fillDefaultCredentials = () => fillDefaultCredentials();

  document.addEventListener('DOMContentLoaded', async () => {
    loginForm.addEventListener('submit', submitLogin);

    document.querySelectorAll('input[name="loginType"]').forEach((radio) => {
      radio.addEventListener('change', switchLoginType);
    });

    const captchaCodeInput = document.getElementById('captchaCode');
    captchaCodeInput.addEventListener('input', async () => {
      if (captchaCodeInput.value.trim().length === 4) {
        await verifyGraphicCaptcha();
      } else {
        captchaVerified = false;
        document.getElementById('captchaStatus').textContent = '请输入4位图形验证码';
        updateSendCodeButton();
      }
    });

    document.getElementById('emailForCode').addEventListener('input', updateSendCodeButton);

    await checkRegistrationStatus();
    await checkLoginInfoStatus();
    await checkLoginCaptchaEnabled();

    // default tab is username
    switchLoginType();
    await verifyExistingToken();
  });
})();
