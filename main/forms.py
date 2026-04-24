
login_buttom = ("{{BTN_OR_AVATAR}}", '''
     function updateAuthUI() {
    const container = document.getElementById('authButtonContainer');
    
    container.innerHTML = `
        <div class="auth-button" id="loginBtn">
            <i class="fas fa-sign-in-alt"></i> Войти
        </div>
    `;
    
    const loginBtn = document.getElementById('loginBtn');
    if (loginBtn) {
        loginBtn.addEventListener('click', showAuthModal);
    }
}''')

avatar = ("{{BTN_OR_AVATAR}}", '''
function updateAuthUI () {
    const container = document.getElementById('authButtonContainer');

    container.innerHTML = `
        <a href="/profile" class="auth-button" id="profileLink">
        </a>
    `;
}''')