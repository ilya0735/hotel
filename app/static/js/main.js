import { $, page, params, session, header, submit, api, icon, loginLink, retry, empty } from './ui.js';

function auth(user) {
    const form = $('#auth');
    const target = params.get('next') || '/';
    const next =
        /^\/(?![\/\\])/.test(target) && new URL(target, location.origin).origin === location.origin
            ? target
            : '/';
    if (user) return location.replace(next);
    $('a', form).search = new URLSearchParams({ next });
    const toggle = $('.password button');
    toggle.onclick = () => {
        const field = form.elements.password;
        const visible = field.type === 'text';
        field.type = visible ? 'password' : 'text';
        toggle.innerHTML = icon(visible ? 'eye' : 'eye-off');
        toggle.setAttribute('aria-label', visible ? 'Показать пароль' : 'Скрыть пароль');
    };
    submit(form, async values => {
        if (page === 'register') await api('/auth/register', 'POST', values);
        await api('/auth/login', 'POST', values);
        location.replace(next);
    });
}
async function init() {
    const user = await session();
    header(user);
    if (['login', 'register'].includes(page)) return auth(user);
    if (['manager', 'admin', 'bookings'].includes(page) && !user) return location.replace(loginLink());
    if (page === 'admin' || page === 'manager') {
        if (user.role !== 'admin' && !(page === 'manager' && user.role === 'manager')) {
            $('main').innerHTML = empty(
                'У вас нет доступа к разделу',
                '<a class="btn" href="/">На главную</a>'
            );
            return;
        }
        return (await import('./dashboard.js')).start(user);
    }
    if (page === 'bookings') return (await import('./bookings.js')).bookings();
    return (await import('./hotels.js')).start(user);
}
window.addEventListener('pageshow', e => {
    if (e.persisted) location.reload();
});
init().catch(error => {
    $('main').innerHTML = retry(error);
});
