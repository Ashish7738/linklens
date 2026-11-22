if (getToken()) {
  window.location.href = 'dashboard.html';
}

const form = document.getElementById('auth-form');
const errorEl = document.getElementById('auth-error');
const submitBtn = document.getElementById('auth-submit');
const tabLogin = document.getElementById('tab-login');
const tabRegister = document.getElementById('tab-register');
let mode = 'login';

function setMode(next) {
  mode = next;
  const active = ['bg-indigo-600', 'text-white'];
  const inactive = ['bg-slate-100', 'text-slate-600'];
  tabLogin.classList.remove(...active, ...inactive);
  tabRegister.classList.remove(...active, ...inactive);
  tabLogin.classList.add(...(mode === 'login' ? active : inactive));
  tabRegister.classList.add(...(mode === 'register' ? active : inactive));
  submitBtn.textContent = mode === 'login' ? 'Log in' : 'Create account';
  errorEl.textContent = '';
}

tabLogin.addEventListener('click', () => setMode('login'));
tabRegister.addEventListener('click', () => setMode('register'));

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  errorEl.textContent = '';
  submitBtn.disabled = true;

  const email = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;

  try {
    if (mode === 'register') {
      await api('/auth/register', { method: 'POST', body: { email, password } });
    }
    const result = await api('/auth/login', { method: 'POST', body: { email, password } });
    setToken(result.access_token);
    window.location.href = 'dashboard.html';
  } catch (err) {
    errorEl.textContent = err.message;
  } finally {
    submitBtn.disabled = false;
  }
});

setMode('login');
