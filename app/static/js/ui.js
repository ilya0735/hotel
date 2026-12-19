export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
export const page = document.body.dataset.page;
export const params = new URLSearchParams(location.search);
export const escape = value =>
    String(value ?? '').replace(
        /[&<>"']/g,
        ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]
    );
export const icon = name =>
    `<svg class="icon" aria-hidden="true"><use href="/static/icons.svg#${name}"></use></svg>`;
export const money = n => Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 2 }) + ' ₽';
export const plural = (n, forms) =>
    n + ' ' + forms[{ one: 0, few: 1 }[new Intl.PluralRules('ru').select(n)] ?? 2];
export const guests = n => plural(n, ['гость', 'гостя', 'гостей']);
export const nights = (a, b) => plural((Date.parse(b) - Date.parse(a)) / 86400000, ['ночь', 'ночи', 'ночей']);
export const iso = date =>
    [date.getFullYear(), date.getMonth() + 1, date.getDate()].map(n => String(n).padStart(2, '0')).join('-');
export function day(offset = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offset);
    return iso(d);
}
export const pretty = (date, year = true) =>
    new Date(date.length === 10 ? date + 'T12:00' : date)
        .toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: year ? 'numeric' : undefined })
        .replace(/\.? г\.$|\.$/, '');
export const stay = b =>
    pretty(b.check_in, b.check_in.slice(0, 4) !== b.check_out.slice(0, 4)) +
    ' — ' +
    pretty(b.check_out) +
    ' · ' +
    nights(b.check_in, b.check_out);
export const stars = n => `<span class="stars" aria-label="Звёзд: ${n}">${'★'.repeat(n)}</span>`;
export const photo = id => '/static/images/room' + (id % 6) + '.jpg';
export const empty = (msg, action = '') => `<div class="empty"><p>${escape(msg)}</p>${action}</div>`;
export const retry = error => empty(error.message, '<a class="btn quiet" href="">Попробовать снова</a>');
export const loginLink = () => '/login?next=' + encodeURIComponent(location.pathname + location.search);
export const roleNames = { user: 'Пользователь', manager: 'Менеджер', admin: 'Администратор' };

function errorText(detail) {
    if (!Array.isArray(detail)) return typeof detail === 'string' ? detail : 'Не удалось выполнить запрос';
    return detail
        .map(({ msg, loc }) => {
            if (/[а-я]/i.test(msg)) return msg.replace('Value error, ', '');
            const field = loc.at(-1);
            return (
                {
                    email: 'Проверьте адрес электронной почты',
                    password: 'Проверьте длину пароля',
                    guests: 'Укажите от 1 до 100 гостей',
                    city: 'Укажите город',
                    name: 'Проверьте название',
                    capacity: 'Вместимость должна быть от 1 до 100',
                }[field] || 'Проверьте введённые данные'
            );
        })
        .join('. ');
}
export async function api(url, method = 'GET', data) {
    const options = { method, credentials: 'same-origin', cache: 'no-store' };
    if (data instanceof FormData) options.body = data;
    else if (data !== undefined) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(data);
    }
    let response;
    try {
        response = await fetch(url, options);
    } catch {
        throw new Error('Нет связи с сервером. Проверьте подключение.');
    }
    if (response.ok && method !== 'GET') document.dispatchEvent(new Event('datachange'));
    if (response.status === 204) return;
    const result = await response.json().catch(() => null);
    if (!response.ok || result === null) {
        const error = new Error(errorText(result?.detail));
        error.status = response.status;
        if (error.status === 401 && !url.startsWith('/auth/')) location.assign(loginLink());
        throw error;
    }
    return result;
}
let timer;
export function toast(message) {
    const box = $('#toast');
    box.textContent = message;
    box.hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => (box.hidden = true), 4000);
}
export function submit(form, handler) {
    form.onsubmit = async event => {
        event.preventDefault();
        const button = event.submitter || $('button:not([type=button])', form);
        if (!button || button.disabled) return;
        button.disabled = true;
        const feedback = $('.error', form);
        feedback.textContent = '';
        try {
            await handler(Object.fromEntries(new FormData(form)), form);
        } catch (error) {
            feedback.textContent = error.message;
        } finally {
            button.disabled = false;
        }
    };
}
export function modal(title, body, action, handler, danger = false) {
    const box = $('#dialog');
    box.innerHTML = `<form class="stack">
        <div class="row heading"><h2 id="modal-title">${escape(title)}</h2>
        <button type="button" class="round" data-close aria-label="Закрыть">${icon('x')}</button></div>
        ${body}<div class="error" role="alert"></div>
        ${action ? `<button class="btn ${danger ? 'danger' : ''}">${escape(action)}</button>` : ''}
    </form>`;
    const busy = () => Boolean($('.btn:disabled', box));
    $('[data-close]', box).onclick = () => {
        if (!busy()) box.close();
    };
    box.oncancel = e => {
        if (busy()) e.preventDefault();
    };
    box.onclick = e => {
        if (e.target === box && !busy()) box.close();
    };
    submit($('form', box), async (values, form) => {
        if (!action) return;
        await handler(values, form);
        if (box.contains(form)) box.close();
    });
    if (!box.open) box.showModal();
    const field = $('input:not([type="file"]),select', box);
    if (field) field.focus({ preventScroll: true });
    box.scrollTop = 0;
    return box;
}
export async function session() {
    if (document.body.dataset.session === '0') return null;
    try {
        return await api('/auth/me');
    } catch (error) {
        if ([401, 403].includes(error.status)) return null;
        throw error;
    }
}
export function header(user) {
    const menu = $('.mobile-menu');
    const nav = $('#navigation');
    const account = $('#account');
    menu.onclick = () => {
        $('details', account)?.removeAttribute('open');
        menu.setAttribute('aria-expanded', nav.classList.toggle('open'));
    };
    const close = () => {
        nav.classList.remove('open');
        menu.setAttribute('aria-expanded', 'false');
        $('details', account)?.removeAttribute('open');
    };
    document.addEventListener('click', e => {
        if (!e.target.closest('.top')) close();
    });
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') close();
    });
    if (!user) {
        const login = $('a', account);
        login.innerHTML = icon('user-round') + 'Войти';
        if (!['login', 'register'].includes(page)) login.href = loginLink();
        return;
    }
    const manage = ['manager', 'admin'].includes(user.role);
    account.innerHTML = `<details><summary class="btn dark">${icon('user-round')}Профиль ${icon('chevron-down')}</summary>
      <div class="popup profile">
        <strong>${escape(user.email)}</strong><small>${roleNames[user.role]}</small>
        <a href="/my-bookings">Мои бронирования</a>
        ${manage ? '<a href="/manager">Управление отелем</a>' : ''}
        ${user.role === 'admin' ? '<a href="/admin">Администрирование</a>' : ''}
        <button>${icon('log-out')} Выйти</button>
      </div></details>`;
    $('summary', account).onclick = () => {
        nav.classList.remove('open');
        menu.setAttribute('aria-expanded', 'false');
    };
    $('button', account).onclick = async () => {
        try {
            await api('/auth/logout', 'POST');
            location.replace('/');
        } catch (error) {
            toast(error.message);
        }
    };
}
