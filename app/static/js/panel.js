import {
    $,
    $$,
    api,
    page,
    params,
    escape as esc,
    empty,
    icon,
    day,
    pretty,
    money,
    modal,
    toast,
} from './ui.js';
import { badge, details, status } from './bookings.js';

export const root = $('#workspace');
export const admin = page === 'admin';
export const hid = Number(params.get('hotel'));
export const tabs = admin
    ? { overview: 'Обзор', hotels: 'Отели', users: 'Пользователи', bookings: 'Бронирования' }
    : {
          overview: 'Обзор',
          categories: 'Категории номеров',
          availability: 'Наличие и цены',
          bookings: 'Бронирования',
      };
export const tab = Object.hasOwn(tabs, params.get('tab')) ? params.get('tab') : 'overview';

export function options(items, value = '') {
    return Object.entries(items)
        .map(
            ([id, name]) =>
                `<option value="${esc(id)}" ${String(value) === id ? 'selected' : ''}>${esc(name)}</option>`
        )
        .join('');
}
export const choose = (name, label, items) =>
    `<select name="${name}" aria-label="${label}"><option value="">${label}</option>${options(items)}</select>`;
export const search = label => `<input type="search" name="q" placeholder="${label}" aria-label="${label}">`;
export const action = (key, id, label) =>
    `<button type="button" class="link" data-task="${key}" data-id="${id}">${label}</button>`;
export const add = label => `<button class="btn" type="button" id="add">${icon('plus')}${label}</button>`;
export const range = (
    from = '',
    to = ''
) => `<label>С<input type="date" name="from" value="${from}" ${from ? 'required' : ''}></label>
          <label>По<input type="date" name="to" value="${to}" ${to ? 'required' : ''}></label>`;
export const contains = (q, ...fields) =>
    !q || fields.join(' ').toLowerCase().includes(q.trim().toLowerCase());
export const nameField = value =>
    `<label>Название<input name="name" required maxlength="100" pattern=".*\\S.*" title="Введите хотя бы один непробельный символ" value="${esc(value)}"></label>`;
export const hotelFields = (h = {}) =>
    nameField(h.name) +
    `<label>Город<input name="city" required maxlength="100" pattern=".*\\S.*" title="Введите хотя бы один непробельный символ" value="${esc(h.city)}"></label>
          <label>Звёзды<select name="stars">${options({ 1: '1 ★', 2: '2 ★', 3: '3 ★', 4: '4 ★', 5: '5 ★' }, h.stars || 3)}</select></label>`;

export function table(container, headers, rows, emptyText = 'Нет данных по выбранным условиям') {
    let current = 0;
    const size = 20;
    function draw() {
        const total = rows.length;
        if (!total) {
            container.innerHTML = empty(emptyText);
            return;
        }
        const start = current * size;
        container.innerHTML = `<div class="table" tabindex="0"><table><thead><tr>${headers.map(h => `<th>${h}</th>`).join('')}</tr></thead>
           <tbody>${rows
               .slice(start, start + size)
               .map(
                   cells =>
                       `<tr>${cells.map((c, i) => `<td data-label="${headers[i]}"><div>${c}</div></td>`).join('')}</tr>`
               )
               .join('')}</tbody></table></div>
           <div class="row pagination"><small>${start + 1}–${Math.min(start + size, total)} из ${total}</small>
           ${
               total > size
                   ? `<button type="button" class="round" aria-label="Назад" ${current === 0 ? 'disabled' : ''}>${icon('chevron-left')}</button>
           <button type="button" class="round" aria-label="Далее" ${start + size >= total ? 'disabled' : ''}>${icon('chevron-right')}</button>`
                   : ''
           }</div>`;
        $$('.pagination button', container).forEach(
            (b, i) =>
                (b.onclick = () => {
                    current += i ? 1 : -1;
                    draw();
                    container.scrollIntoView({ block: 'start' });
                })
        );
    }
    draw();
}
export function listing({ filters = '', controls = '', headers, items, match, row, onTask }) {
    root.innerHTML = `<form class="tools">${filters}
        ${filters ? '<button class="link" type="reset">Сбросить</button>' : ''}${controls}</form><div id="rows"></div>`;
    const form = $('form', root);
    const results = $('#rows');
    function render() {
        const values = Object.fromEntries(new FormData(form));
        if (values.from && values.to && values.from > values.to) {
            results.innerHTML = empty('Начало периода не может быть позже его окончания');
            return;
        }
        table(results, headers, items.filter(item => !match || match(item, values)).map(row));
    }
    form.oninput = render;
    form.onreset = () => setTimeout(render);
    form.onsubmit = e => e.preventDefault();
    results.onclick = async e => {
        const target = e.target.closest('[data-task]');
        if (!target) return;
        const { id, task } = target.dataset;
        try {
            await onTask(
                task,
                items.find(item => item.id === Number(id)),
                render
            );
        } catch (error) {
            toast(error.message);
        }
    };
    render();
    return render;
}
export async function statistics(base, heading = '') {
    const stats = await api(base + '/statistics');
    const metrics = [
        ['Все бронирования', stats.total_bookings],
        ['Подтверждённые', stats.confirmed_bookings],
        ['Отменённые', stats.cancelled_bookings],
        ['Сумма подтверждённых броней', money(stats.confirmed_amount)],
    ];
    if (admin)
        metrics.unshift(
            ['Пользователи', stats.total_users],
            ['Отели', stats.total_hotels],
            ['Активные отели', stats.active_hotels]
        );
    else
        metrics.unshift([
            'Загрузка сегодня',
            stats.occupancy_today_percent == null
                ? 'Нет данных'
                : stats.occupancy_today_percent.toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + '%',
        ]);
    root.innerHTML =
        heading +
        `<div class="metrics">${metrics
            .map(([label, value]) => `<div class="card"><small>${label}</small><b>${value}</b></div>`)
            .join('')}</div>
        <p class="note">Бронирования и суммы показаны за всё время.</p>`;
}
export async function reservations(base) {
    const items = await api(base + '/bookings');
    const categories = Object.fromEntries(items.map(b => [b.category_id, b.category_name]));
    listing({
        filters:
            search(admin ? 'Номер брони, отель, город, email' : 'Номер брони или email') +
            choose('state', 'Все статусы', {
                confirmed: 'Подтверждены',
                cancelled: 'Отменены',
                arrive: 'Заезды сегодня',
                depart: 'Выезды сегодня',
                current: 'Сейчас в отеле',
            }) +
            (admin ? '' : choose('category', 'Все категории', categories)) +
            range(),
        headers: [
            'Бронь',
            'Гость',
            ...(admin ? ['Отель'] : []),
            'Категория',
            'Заезд',
            'Выезд',
            'Сумма',
            'Статус',
        ],
        items,
        match: (b, f) =>
            contains(f.q, b.id, b.user_email, b.hotel_name, b.city) &&
            (!f.category || b.category_id === +f.category) &&
            (!f.from || b.check_out > f.from) &&
            (!f.to || b.check_in <= f.to) &&
            (!f.state ||
                b.status === f.state ||
                status(b) === f.state ||
                (b.status === 'confirmed' &&
                    ((f.state === 'arrive' && b.check_in === day()) ||
                        (f.state === 'depart' && b.check_out === day())))),
        row: b => [
            action('details', b.id, '№' + b.id),
            esc(b.user_email),
            ...(admin ? [esc(b.hotel_name) + '<small>' + esc(b.city) + '</small>'] : []),
            esc(b.category_name),
            pretty(b.check_in),
            pretty(b.check_out),
            money(b.total_price),
            badge(b),
        ],
        onTask: (_, b) => modal('Бронь №' + b.id, details(b)),
    });
}
