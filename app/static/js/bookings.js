import {
    $,
    $$,
    api,
    day,
    pretty,
    money,
    guests,
    stay,
    photo,
    params,
    escape as esc,
    empty,
    modal,
    toast,
} from './ui.js';

const labels = { future: 'Предстоящие', current: 'Сейчас', past: 'Завершённые', cancelled: 'Отменённые' };
export function status(b) {
    if (b.status === 'cancelled') return 'cancelled';
    if (b.check_in > day()) return 'future';
    return b.check_out > day() ? 'current' : 'past';
}
export function badge(b) {
    const type = status(b);
    const label = { future: 'Подтверждена', current: 'Проживание', past: 'Завершена', cancelled: 'Отменена' }[
        type
    ];
    return `<span class="badge ${type}">${label}</span>`;
}
export function details(b) {
    return `<div>${badge(b)}</div><h3>${esc(b.hotel_name || b.category_name)}</h3>
        ${b.user_email ? `<p>${esc(b.user_email)}</p>` : ''}
        <p>${b.city ? esc(b.city) + ' · ' : ''}${esc(b.category_name)} · ${guests(b.guests)}</p>
        <div class="pair"><div><small>Заезд</small><p>${pretty(b.check_in)}</p></div>
        <div><small>Выезд</small><p>${pretty(b.check_out)}</p></div></div>
        <div class="summary row"><span>Стоимость</span><strong>${money(b.total_price)}</strong></div>
        <small>Создана ${pretty(b.created_at)}${b.cancelled_at ? ' · Отменена ' + pretty(b.cancelled_at) : ''}</small>`;
}

export async function bookings(main, initial) {
    const root = $('#bookings', main);
    const items = await api('/bookings');
    if (!items.length) {
        root.innerHTML = empty('У вас пока нет бронирований', '<a class="btn" href="/">Найти отель</a>');
        return;
    }
    const created = initial && items.find(b => b.id === Number(params.get('created')));
    root.innerHTML = `${created ? `<p class="success">Бронирование №${created.id} подтверждено</p>` : ''}
    <nav class="tabs">${Object.entries({ all: 'Все', ...labels })
        .map(([key, title]) => `<button data-tab="${key}">${title}</button>`)
        .join('')}</nav>
    <div class="tools"><input type="search" placeholder="Город или отель" aria-label="Город или отель">
    <select aria-label="Сортировка"><option value="recent">Сначала новые</option><option value="date">По дате заезда</option><option value="price">По цене</option></select></div>
    <div class="stack" id="trips"></div>`;
    const trips = $('#trips', root);
    const cards = new Map();
    function card(b) {
        if (cards.has(b.id)) return cards.get(b.id);
        const article = document.createElement('article');
        article.className = 'card hotel-card trip';
        article.innerHTML = `<div class="picture"><img src="${photo(b.hotel_id)}" alt=""></div>
          <div class="description">
            ${badge(b)} <small>№${b.id}</small>
            <h3>${esc(b.hotel_name)}</h3>
            <p>${esc(b.city)} · ${esc(b.category_name)} · ${guests(b.guests)}</p>
            <p class="muted">${stay(b)}</p>
          </div>
          <div class="price"><b>${money(b.total_price)}</b>
          <button class="btn quiet" data-booking="${b.id}">Подробнее</button></div>`;
        cards.set(b.id, article);
        return article;
    }
    let active = 'all';
    function render() {
        const q = $('input', root).value.trim().toLowerCase();
        const order = $('select', root).value;
        for (const button of $$('[data-tab]', root))
            button.setAttribute('aria-pressed', active === button.dataset.tab);
        const rows = items
            .filter(
                b =>
                    (active === 'all' || active === status(b)) &&
                    (b.city + ' ' + b.hotel_name).toLowerCase().includes(q)
            )
            .sort((a, b) =>
                order === 'recent'
                    ? b.id - a.id
                    : order === 'price'
                      ? a.total_price - b.total_price
                      : a.check_in.localeCompare(b.check_in)
            );
        if (rows.length) trips.replaceChildren(...rows.map(card));
        else trips.innerHTML = empty('Нет бронирований по выбранным условиям');
    }
    async function open(id) {
        const b = await api('/bookings/' + id);
        if (!root.isConnected) return;
        const cancellable = status(b) === 'future';
        const box = modal(
            'Бронь №' + id,
            details(b) +
                (cancellable ? '<button type="button" class="link cancel">Отменить бронь</button>' : '')
        );
        if (cancellable)
            $('.cancel', box).onclick = () =>
                modal(
                    'Отменить бронь №' + id + '?',
                    `<p>${esc(b.hotel_name)} · ${stay(b)}</p><p>Номер снова станет доступен для бронирования.</p>`,
                    'Подтвердить отмену',
                    async () => {
                        const result = await api('/bookings/' + id, 'PATCH');
                        Object.assign(
                            items.find(item => item.id === id),
                            result
                        );
                        cards.delete(id);
                        $('.success', root)?.remove();
                        render();
                        toast('Бронь отменена');
                    },
                    true
                );
    }
    root.onclick = e => {
        const { tab, booking } = e.target.dataset;
        if (tab) {
            active = tab;
            render();
        }
        if (booking) open(Number(booking)).catch(e => toast(e.message));
    };
    root.oninput = render;
    if (created) history.replaceState(null, '', '/my-bookings');
    render();
}
